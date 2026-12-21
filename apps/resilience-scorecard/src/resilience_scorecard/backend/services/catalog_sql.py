"""Unity Catalog SQL service for live resilience scorecard data.

Queries gold tables via Databricks SDK Statement Execution API:
  - resilience_score_snapshot (8K scores)
  - service_inventory (service metadata)
  - customer (enterprise customer info)
  - geographic_site (A/Z endpoint cities for service names)
  - proactive_action (10.8K actions)

Falls back gracefully if the warehouse is unavailable or tables are missing.
Branding: Lakelink Fiber only (branding mandate).
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import (
    ColumnInfoTypeName,
    StatementParameterListItem,
    StatementState,
)

from ..provisional_objects import PROVISIONAL_OBJECTS_SQL
from ..risk_levels import GOVERNED_RISK_CUTS

if TYPE_CHECKING:
    from ..core import AppConfig

logger = logging.getLogger("resilience_scorecard.catalog_sql")


class CatalogQueryError(RuntimeError):
    """A live Statement Execution query failed (FAILED/CANCELED state or SDK exception).

    BUG-QA-086: raised where the caller must tell "query failed" (503, data source
    'unavailable') apart from "query succeeded with zero rows" (404 not found).
    """


# ---------------------------------------------------------------------------
# Rating helpers (match mock_data.py exactly)
# ---------------------------------------------------------------------------

_RATING_MAP = [
    (85, 100, "A"),
    (70, 85, "B"),
    (55, 70, "C"),
    (40, 55, "D"),
    (0, 40, "F"),
]


def _score_to_rating(score: float) -> str:
    for lo, hi, rating in _RATING_MAP:
        if lo <= score < hi:
            return rating
    return "A" if score >= 85 else "F"


# ---------------------------------------------------------------------------
# SQL Queries
# ---------------------------------------------------------------------------

_SCORES_SQL = """
SELECT
  r.service_id,
  CASE
    WHEN ga.city IS NOT NULL AND gz.city IS NOT NULL
    THEN CONCAT(ga.city, '\u2013', gz.city, ' ', UPPER(REPLACE(s.service_type, '_', ' ')), ' ', s.bandwidth)
    ELSE CONCAT(r.service_id, ' ', UPPER(REPLACE(s.service_type, '_', ' ')), ' ', s.bandwidth)
  END AS service_name,
  s.customer_id,
  c.customer_name,
  ROUND(r.overall_score, 1)            AS resilience_score,
  ROUND(r.path_diversity_score, 1)     AS physical_redundancy_score,
  ROUND(r.telemetry_health_score, 1)   AS network_health_score,
  ROUND(r.hazard_exposure_score, 1)    AS environmental_risk_score,
  r.srlg_count,
  r.active_alarms                      AS single_point_failures,
  r.score_time                         AS snapshot_timestamp,
  ROUND(r.revenue_at_risk_usd, 2)      AS revenue_at_risk_usd
FROM resilience_score_snapshot r
JOIN service_inventory s        ON r.service_id = s.service_id
JOIN customer c                 ON s.customer_id = c.customer_id
LEFT JOIN geographic_site ga    ON s.site_a_id   = ga.site_id
LEFT JOIN geographic_site gz    ON s.site_z_id   = gz.site_id
ORDER BY r.overall_score ASC
"""

# P363 / V4-KPI-COPY-SPEC §8.4: governed risk levels. Cuts are read from risk_band_vocabulary
# (GOVERNED_RISK_LEVEL, is_governed) so the app matches the resilience_score MV, Genie and the
# dashboards (40/60/80). Live 2026-11-27: 848 / 2,932 / 3,172 / 1,048 = 8,000.
# One literal per statement (tests/test_provisional.py, section test_provisional_dw124, parses _SUMMARY_SQL's FROM/JOIN tables).
_SUMMARY_SQL = """
WITH governed AS (
  SELECT governed_risk_level AS level, score_min_inclusive, score_max_exclusive
  FROM risk_band_vocabulary
  WHERE is_governed = TRUE AND vocabulary = 'GOVERNED_RISK_LEVEL'
)
SELECT
  COUNT(*)                                           AS total_services,
  ROUND(AVG(r.overall_score), 1)                     AS avg_resilience_score,
  SUM(CASE WHEN g.level = 'critical' THEN 1 ELSE 0 END) AS critical_count,
  SUM(CASE WHEN g.level = 'at_risk'  THEN 1 ELSE 0 END) AS at_risk_count,
  SUM(CASE WHEN g.level = 'moderate' THEN 1 ELSE 0 END) AS moderate_count,
  SUM(CASE WHEN g.level = 'healthy'  THEN 1 ELSE 0 END) AS healthy_count,
  CAST(SUM(r.active_alarms) AS BIGINT)               AS total_single_point_failures,
  (SELECT CAST(COUNT(DISTINCT srlg_id) AS INT) FROM shared_risk_group) AS total_srlg_groups,
  ROUND(SUM(r.revenue_at_risk_usd), 2)               AS total_revenue_at_risk_usd
FROM resilience_score_snapshot r
LEFT JOIN governed g
  ON r.overall_score >= g.score_min_inclusive AND r.overall_score < g.score_max_exclusive
"""

_RISK_LEVEL_CUTS_SQL = """
SELECT governed_risk_level AS level, score_min_inclusive, score_max_exclusive
FROM risk_band_vocabulary
WHERE is_governed = TRUE AND vocabulary = 'GOVERNED_RISK_LEVEL'
ORDER BY governed_sort_order
"""

_RISK_DISTRIBUTION_SQL = """
SELECT
  'Physical Redundancy' AS category,
  SUM(CASE WHEN r.path_diversity_score < 60 THEN 1 ELSE 0 END)   AS at_risk_count,
  COUNT(*)                                                         AS total
FROM resilience_score_snapshot r
UNION ALL
SELECT
  'Network Health',
  SUM(CASE WHEN r.telemetry_health_score < 60 THEN 1 ELSE 0 END),
  COUNT(*)
FROM resilience_score_snapshot r
UNION ALL
SELECT
  'Environmental Risk',
  SUM(CASE WHEN r.hazard_exposure_score < 60 THEN 1 ELSE 0 END),
  COUNT(*)
FROM resilience_score_snapshot r
"""

_HAZARD_LIST_SQL = """
SELECT
  h.hazard_id,
  h.hazard_type,
  COALESCE(h.description, CONCAT(UPPER(REPLACE(h.hazard_type, '_', ' ')), ' near ', ROUND(h.latitude, 2), ', ', ROUND(h.longitude, 2))) AS name,
  COALESCE(h.severity, 'medium') AS severity,
  CONCAT(ROUND(h.latitude, 2), '\u00b0N, ', ROUND(ABS(h.longitude), 2), '\u00b0W') AS location,
  COALESCE(hz_cnt.spans_affected, 0) AS spans_affected,
  CASE WHEN h.event_end IS NULL THEN TRUE ELSE FALSE END AS is_active,
  COALESCE(h.created_at, h.event_start) AS last_update
FROM geographic_hazard_event h
LEFT JOIN (
  SELECT hazard_id, CAST(COUNT(DISTINCT span_id) AS INT) AS spans_affected
  FROM hazard_span_proximity
  WHERE distance_km < 25
  GROUP BY hazard_id
) hz_cnt ON hz_cnt.hazard_id = h.hazard_id
WHERE h.event_end IS NULL
ORDER BY
  CASE COALESCE(h.severity, 'medium')
    WHEN 'critical' THEN 1 WHEN 'high' THEN 2 WHEN 'medium' THEN 3 ELSE 4 END,
  COALESCE(h.created_at, h.event_start) DESC
LIMIT 200
"""

_HAZARD_SUMMARY_SQL = """
SELECT
  (SELECT COUNT(*) FROM geographic_hazard_event WHERE event_end IS NULL) AS active_hazards,
  (SELECT COUNT(DISTINCT p.span_id)
   FROM hazard_span_proximity p
   JOIN geographic_hazard_event h ON p.hazard_id = h.hazard_id
   WHERE h.event_end IS NULL AND p.distance_km < 5) AS spans_at_risk,
  (SELECT COUNT(DISTINCT sp.service_id)
   FROM hazard_span_proximity p
   JOIN geographic_hazard_event h ON p.hazard_id = h.hazard_id
   JOIN service_path sp ON p.span_id = sp.span_id
   WHERE h.event_end IS NULL AND p.distance_km < 5) AS services_impacted,
  (SELECT COALESCE(ROUND(SUM(si.mrc_usd * 12), 2), 0)
   FROM service_inventory si
   WHERE si.service_id IN (
     SELECT DISTINCT sp.service_id
     FROM hazard_span_proximity p
     JOIN geographic_hazard_event h ON p.hazard_id = h.hazard_id
     JOIN service_path sp ON p.span_id = sp.span_id
     WHERE h.event_end IS NULL AND p.distance_km < 5
   )) AS revenue_exposed_usd
"""

_PRODUCT_OFFERINGS_SQL = """
SELECT
  product_offering_id,
  service_type,
  product_name,
  product_category,
  network_technology,
  technology_domain,
  sla_tier_default,
  bandwidth_options,
  is_diverse_eligible,
  mrc_range_usd
FROM product_offering
ORDER BY product_category, service_type
"""

_PRODUCT_OFFERINGS_SQL = """
SELECT
  product_offering_id,
  service_type,
  product_name,
  product_category,
  network_technology,
  technology_domain,
  sla_tier_default,
  bandwidth_options,
  is_diverse_eligible,
  mrc_range_usd
FROM product_offering
ORDER BY product_category, service_type
"""

# P108-APP-HSI-CROSSWALK-IN-RADIUS (BUG-QA-129 ruling): proximity_band is a
# distance band orthogonal to the hazard radius. Impact/exposure semantics come
# ONLY from is_within_radius = TRUE, so every crosswalk count filters on it
# before grouping by band. Unfiltered, the view overstated direct_impact 2.5x
# (1,502 vs 600) and totals 173,323 vs 83,029.
_CROSSWALK_SQL = """
SELECT
  hazard_type,
  proximity_band,
  CAST(COUNT(*) AS INT) AS intersection_count,
  CAST(COUNT(DISTINCT span_id) AS INT) AS distinct_spans,
  ROUND(AVG(affected_service_cnt), 1) AS avg_services_per_span,
  ROUND(AVG(distance_km), 2) AS avg_distance_km
FROM hazard_span_intersection
WHERE is_within_radius = TRUE
GROUP BY hazard_type, proximity_band
ORDER BY hazard_type,
  CASE proximity_band
    WHEN 'direct_impact' THEN 1
    WHEN 'near_field' THEN 2
    WHEN 'buffer_zone' THEN 3
  END
"""

# BUG-DW-164: true distinct total for the crosswalk tfoot. Optional
# 'AND hazard_type = :hazard_type' is appended (bound parameter, no interpolation).
_CROSSWALK_TOTALS_SQL = """
SELECT
  CAST(COUNT(*) AS INT) AS intersection_count,
  CAST(COUNT(DISTINCT span_id) AS INT) AS distinct_spans
FROM hazard_span_intersection
WHERE is_within_radius = TRUE
"""

_CROSSWALK_SUMMARY_SQL = """
SELECT
  CAST(COUNT(*) AS INT) AS total_intersections,
  CAST(COUNT(DISTINCT span_id) AS INT) AS distinct_spans_exposed,
  (SELECT CAST(COUNT(*) AS INT) FROM physical_resource_span) AS total_spans,
  CAST(SUM(CASE WHEN proximity_band = 'direct_impact' THEN 1 ELSE 0 END) AS INT) AS direct_impact_count,
  CAST(SUM(CASE WHEN proximity_band = 'near_field' THEN 1 ELSE 0 END) AS INT) AS near_field_count,
  CAST(SUM(CASE WHEN proximity_band = 'buffer_zone' THEN 1 ELSE 0 END) AS INT) AS buffer_zone_count,
  CAST(COUNT(DISTINCT hazard_type) AS INT) AS hazard_types
FROM hazard_span_intersection
WHERE is_within_radius = TRUE
"""

# ---------------------------------------------------------------------------
# Topology SQL (TOPOLOGY-VIS-SPEC §10, §13)
# ---------------------------------------------------------------------------

_TOPOLOGY_REGIONS_SQL = """
SELECT
  s.region,
  CAST(COUNT(*) AS INT) AS site_count,
  CAST(SUM(CASE WHEN s.tier = 'tier_1' THEN 1 ELSE 0 END) AS INT) AS tier_1_count,
  CAST(SUM(CASE WHEN s.tier = 'tier_2' THEN 1 ELSE 0 END) AS INT) AS tier_2_count,
  CAST(SUM(CASE WHEN s.tier = 'tier_3' THEN 1 ELSE 0 END) AS INT) AS tier_3_count,
  CAST(SUM(CASE WHEN s.site_type = 'central_office' THEN 1 ELSE 0 END) AS INT) AS co_count,
  CAST(SUM(CASE WHEN s.site_type = 'data_center' THEN 1 ELSE 0 END) AS INT) AS dc_count,
  COALESCE(rc.conduit_count, 0) AS conduit_count,
  COALESCE(rs.span_count, 0) AS span_count
FROM geographic_site s
LEFT JOIN (
  SELECT sa.region, CAST(COUNT(DISTINCT c.conduit_id) AS INT) AS conduit_count
  FROM physical_resource_conduit c
  JOIN geographic_site sa ON c.site_a_id = sa.site_id
  WHERE c.is_active = TRUE
  GROUP BY sa.region
) rc ON rc.region = s.region
LEFT JOIN (
  SELECT sa.region, CAST(COUNT(DISTINCT sp.span_id) AS INT) AS span_count
  FROM physical_resource_span sp
  JOIN geographic_site sa ON sp.site_a_id = sa.site_id
  WHERE sp.is_active = TRUE
  GROUP BY sa.region
) rs ON rs.region = s.region
WHERE s.is_active = TRUE
GROUP BY s.region, rc.conduit_count, rs.span_count
ORDER BY s.region
"""

_TOPOLOGY_SITES_SQL = """
SELECT
  s.site_id,
  s.site_name,
  s.site_type,
  s.clli_code,
  s.latitude,
  s.longitude,
  s.city,
  s.state,
  s.region,
  s.tier,
  CAST(COALESCE(ca.cnt, 0) + COALESCE(cz.cnt, 0) AS INT) AS conduit_count
FROM geographic_site s
LEFT JOIN (
  SELECT site_a_id AS sid, COUNT(*) AS cnt
  FROM physical_resource_conduit WHERE is_active = TRUE
  GROUP BY site_a_id
) ca ON ca.sid = s.site_id
LEFT JOIN (
  SELECT site_z_id AS sid, COUNT(*) AS cnt
  FROM physical_resource_conduit WHERE is_active = TRUE
  GROUP BY site_z_id
) cz ON cz.sid = s.site_id
WHERE s.is_active = TRUE AND s.region = :region
  AND s.tier IN ('tier_1', 'tier_2')
ORDER BY s.tier, s.site_name
"""

_TOPOLOGY_CONDUITS_SQL = """
SELECT
  c.conduit_id,
  c.conduit_name,
  c.corridor,
  c.conduit_type,
  ROUND(c.length_km, 1) AS length_km,
  c.site_a_id,
  c.site_z_id,
  CAST(COALESCE(sp_cnt.cnt, 0) AS INT) AS span_count,
  -- P36-APP-V4-BB-SRLG-DISCLOSURE: backbone spans by span_id (conduit prefixes do NOT identify
  -- backbone: CDT-BB-* conduits carry SPAN-* spans). v3: 90 BB-only conduits, 2 mixed.
  CAST(COALESCE(sp_cnt.bb_cnt, 0) AS INT) AS backbone_span_count
FROM physical_resource_conduit c
JOIN geographic_site sa ON c.site_a_id = sa.site_id
JOIN geographic_site sz ON c.site_z_id = sz.site_id
LEFT JOIN (
  SELECT conduit_id, COUNT(*) AS cnt,
         SUM(CASE WHEN span_id LIKE 'BB%' THEN 1 ELSE 0 END) AS bb_cnt
  FROM physical_resource_span WHERE is_active = TRUE
  GROUP BY conduit_id
) sp_cnt ON sp_cnt.conduit_id = c.conduit_id
WHERE c.is_active = TRUE
  AND (sa.region = :region OR sz.region = :region)
  AND sa.tier IN ('tier_1', 'tier_2')
  AND sz.tier IN ('tier_1', 'tier_2')
ORDER BY c.length_km DESC
"""

# P36-APP-V4-CONDUIT-COVERAGE-FILTER (V4-KPI-COPY-SPEC §3): PRI_V4_KPIS=true topology edges.
# Same columns + filters as _TOPOLOGY_CONDUITS_SQL, plus span_coverage_class, read from the v4
# shadow conduit/span tables (READ-ONLY). v4 conduits are a superset of v3 (all 1,969 v3 ids +
# 92 CDT-BBR-* BB_SEGMENTED routes, which exist only in v4), so v3 path-trace conduit ids still
# resolve. The v3 constant above stays byte-identical for the flag-off (freeze) UI.
_TOPOLOGY_CONDUITS_V4_SQL = """
SELECT
  c.conduit_id,
  c.conduit_name,
  c.corridor,
  c.conduit_type,
  ROUND(c.length_km, 1) AS length_km,
  c.site_a_id,
  c.site_z_id,
  CAST(COALESCE(sp_cnt.cnt, 0) AS INT) AS span_count,
  CAST(COALESCE(sp_cnt.bb_cnt, 0) AS INT) AS backbone_span_count,
  -- BUG-DW-114: per-conduit backbone spans with NO shared_risk_group row (same anti-join as
  -- _BB_SRLG_COVERAGE_SQL). The UI BB caveat follows these, not all backbone spans.
  CAST(COALESCE(sp_cnt.bb_unc, 0) AS INT) AS backbone_uncovered_span_count,
  c.span_coverage_class
FROM physical_resource_conduit_v4_candidate c
JOIN geographic_site sa ON c.site_a_id = sa.site_id
JOIN geographic_site sz ON c.site_z_id = sz.site_id
LEFT JOIN (
  SELECT s.conduit_id, COUNT(*) AS cnt,
         SUM(CASE WHEN s.span_id LIKE 'BB%' THEN 1 ELSE 0 END) AS bb_cnt,
         SUM(CASE WHEN s.span_id LIKE 'BB%' AND cov.span_id IS NULL THEN 1 ELSE 0 END) AS bb_unc
  FROM physical_resource_span_v4_candidate s
  LEFT JOIN (
    SELECT DISTINCT span_id FROM shared_risk_group WHERE span_id LIKE 'BB%'
  ) cov ON cov.span_id = s.span_id
  WHERE s.is_active = TRUE
  GROUP BY s.conduit_id
) sp_cnt ON sp_cnt.conduit_id = c.conduit_id
WHERE c.is_active = TRUE
  AND (sa.region = :region OR sz.region = :region)
  AND sa.tier IN ('tier_1', 'tier_2')
  AND sz.tier IN ('tier_1', 'tier_2')
ORDER BY c.length_km DESC
"""

# P35-APP-CONDUIT-COVERAGE-BADGE: v4 shadow conduit table (READ-ONLY).
# span_coverage_class / segmented_km / coverage_pct landed in DE S35 (v21); B2 (v29) replaced
# BB_ONLY with BB_SEGMENTED (92 CDT-BBR-* conduits). BB_ONLY kept in the allow-list for compat.
# The v3 FROZEN physical_resource_conduit used by /topology is untouched.
_CONDUIT_COVERAGE_TABLE = "physical_resource_conduit_v4_candidate"

# P36-APP-V4-MRC-PROTECTED-KPI: v4 candidate metric view (renamed by @data-analyst at cutover,
# P30-DA-GENIE-MRC-PROTECTED-CUTOVER; update this constant then).
_MRC_PROTECTED_VIEW = "mv_mrc_protected_v4_candidate"
_MRC_PROTECTED_SQL = f"""
SELECT
  MEASURE(`MRC Protected USD`)  AS mrc_protected_usd,
  MEASURE(`Services Protected`) AS services_protected,
  MEASURE(`MRC Protected Share`) AS mrc_share,
  MEASURE(`Total MRC USD`)      AS total_mrc_usd,
  MEASURE(`Total Services`)     AS total_services
FROM {_MRC_PROTECTED_VIEW}
"""
# P36-APP-V4-BB-SRLG-DISCLOSURE (V4-KPI-COPY-SPEC §2) + BUG-QA-083: coverage is 'complete' only
# when there is >= 1 active backbone span (span_id BB-* v3 / BBS-* v4) AND every one of them has
# at least one row in the SRLG table this app reads (anti-join: uncovered = 0). A partial backfill
# (e.g. 1 of 5,325 BBS spans covered) stays 'partial' so the backbone caveat is never dropped early.
# Live v3 (2026-10-29): 92 active BB spans, 92 uncovered -> 'partial'.
_BB_SRLG_COVERAGE_SQL = """
SELECT
  CAST(COUNT(*) AS BIGINT)                    AS bb_active_spans,
  CAST(COUNT_IF(cov.span_id IS NULL) AS BIGINT) AS bb_uncovered_spans
FROM physical_resource_span sp
LEFT JOIN (
  SELECT DISTINCT span_id FROM shared_risk_group WHERE span_id LIKE 'BB%'
) cov ON cov.span_id = sp.span_id
WHERE sp.is_active = TRUE
  AND sp.span_id LIKE 'BB%'
"""
# P41-APP-V4-INTERIM-BADGE (V4-KPI-COPY-SPEC §6.2): FINAL only when every attribution row is FINAL;
# any INTERIM/other row keeps the badge. Empty table -> NULL (router treats unknown as INTERIM).
_KPI_DELTA_TABLE = "kpi_delta_attribution_v4_candidate"
_V4_REPORT_STATUS_SQL = f"""
SELECT CASE
         WHEN COUNT(*) = 0 THEN NULL
         WHEN COUNT_IF(UPPER(TRIM(report_status)) = 'FINAL') = COUNT(*) THEN 'FINAL'
         ELSE 'INTERIM'
       END AS report_status
FROM {_KPI_DELTA_TABLE}
"""
# BUG-QA-100: live KEPT_V3_PROVISIONAL derivation (v3 manifest AND live object). See provisional_objects.py.
_PROVISIONAL_OBJECTS_SQL = PROVISIONAL_OBJECTS_SQL
_CONDUIT_COVERAGE_CLASSES = ("REAL_SEGMENTED", "BB_SEGMENTED", "BB_ONLY", "INVENTORY_ONLY")

_CONDUIT_COVERAGE_SQL = f"""
SELECT
  c.conduit_id,
  c.conduit_name,
  c.corridor,
  c.conduit_type,
  c.owner,
  sa.region,
  ROUND(c.length_km, 1)    AS length_km,
  c.span_coverage_class,
  ROUND(c.segmented_km, 1) AS segmented_km,
  c.coverage_pct,
  c.site_a_id,
  c.site_z_id,
  sa.latitude  AS lat_a,
  sa.longitude AS lon_a,
  sz.latitude  AS lat_z,
  sz.longitude AS lon_z
FROM {_CONDUIT_COVERAGE_TABLE} c
LEFT JOIN geographic_site sa ON c.site_a_id = sa.site_id
LEFT JOIN geographic_site sz ON c.site_z_id = sz.site_id
WHERE c.is_active = TRUE {{where}}
ORDER BY c.length_km DESC
"""

_CONDUIT_COVERAGE_SUMMARY_SQL = f"""
SELECT
  span_coverage_class,
  CAST(COUNT(*) AS INT)          AS conduit_count,
  ROUND(SUM(length_km), 1)       AS length_km,
  ROUND(SUM(segmented_km), 1)    AS segmented_km
FROM {_CONDUIT_COVERAGE_TABLE}
WHERE is_active = TRUE
GROUP BY span_coverage_class
"""

# ---------------------------------------------------------------------------
# Path Trace + SRLG + Hazard Overlay SQL (TOPOLOGY-VIS-SPEC §2, §3, §4)
# ---------------------------------------------------------------------------

_SERVICE_PATH_TRACE_SQL = """
SELECT
  sp.service_id,
  -- BUG-QA-080: physical column is hop_sequence; API contract keeps hop_index.
  sp.hop_sequence AS hop_index,
  sp.span_id,
  sp.path_type,
  prs.conduit_id,
  prs.site_a_id AS span_site_a_id,
  prs.site_z_id AS span_site_z_id,
  ROUND(prs.length_km, 1) AS span_length_km,
  prs.fiber_type,
  -- BUG-QA-080 (found by live contract): span column is fiber_count.
  prs.fiber_count AS strand_count,
  prc.conduit_type,
  ROUND(prc.length_km, 1) AS conduit_length_km,
  prc.corridor,
  sa.site_name AS site_a_name,
  sz.site_name AS site_z_name,
  sa.region AS site_a_region,
  sz.region AS site_z_region
FROM service_path sp
JOIN physical_resource_span prs ON sp.span_id = prs.span_id
LEFT JOIN physical_resource_conduit prc ON prs.conduit_id = prc.conduit_id
LEFT JOIN geographic_site sa ON prs.site_a_id = sa.site_id
LEFT JOIN geographic_site sz ON prs.site_z_id = sz.site_id
WHERE sp.service_id = :service_id
ORDER BY sp.path_type, sp.hop_sequence
"""

# BUG-QA-094: PRI_V4_KPIS=true path trace. /topology edges come from conduit_v4, but service_path is
# still v3, so v3 backbone hops (span_id BB-*) point at the 90 v3 BB-placeholder conduits, which are
# INVENTORY_ONLY in v4 (span_count=0). The traced hop was drawn 'Inventory only' and lost the BB
# caveat. Remap each v3 BB hop to its v4 CDT-BBR-* route conduit via span_v4.parent_route_id
# (= v3 span_id; 1:1, 92/92 parents -> 92 distinct CDT-BBR conduits, MIN() is defensive only), and
# read conduit metadata from conduit_v4. Non-BB hops keep their v3 conduit_id (ids are a subset of
# v4). Same columns, params and ORDER BY as _SERVICE_PATH_TRACE_SQL; that v3 constant is unchanged.
# Live 2026-10-30: 54,572 hops (no fan-out), 30,769 remapped onto CDT-BBR, 0 on INVENTORY_ONLY.
_SERVICE_PATH_TRACE_V4_SQL = """
SELECT
  sp.service_id,
  sp.hop_sequence AS hop_index,
  sp.span_id,
  sp.path_type,
  COALESCE(bbr.route_conduit_id, prs.conduit_id) AS conduit_id,
  prs.site_a_id AS span_site_a_id,
  prs.site_z_id AS span_site_z_id,
  ROUND(prs.length_km, 1) AS span_length_km,
  prs.fiber_type,
  prs.fiber_count AS strand_count,
  prc.conduit_type,
  ROUND(prc.length_km, 1) AS conduit_length_km,
  prc.corridor,
  sa.site_name AS site_a_name,
  sz.site_name AS site_z_name,
  sa.region AS site_a_region,
  sz.region AS site_z_region
FROM service_path sp
JOIN physical_resource_span prs ON sp.span_id = prs.span_id
LEFT JOIN (
  SELECT parent_route_id, MIN(conduit_id) AS route_conduit_id
  FROM physical_resource_span_v4_candidate
  WHERE is_active = TRUE AND parent_route_id IS NOT NULL
  GROUP BY parent_route_id
) bbr ON bbr.parent_route_id = sp.span_id
LEFT JOIN physical_resource_conduit_v4_candidate prc
  ON prc.conduit_id = COALESCE(bbr.route_conduit_id, prs.conduit_id)
LEFT JOIN geographic_site sa ON prs.site_a_id = sa.site_id
LEFT JOIN geographic_site sz ON prs.site_z_id = sz.site_id
WHERE sp.service_id = :service_id
ORDER BY sp.path_type, sp.hop_sequence
"""

# BUG-QA-080: service_inventory has no path_diversity_status column. Diversity is derived
# from the governed path structure (service_path -> span -> conduit, shared_risk_group);
# see classify_diversity(). path_diversity_score is returned for context only, because it
# is not consistent with path structure (single-path services can score 100).
_SERVICE_DIVERSITY_SQL = """
WITH hops AS (
  SELECT sp.path_type, sp.span_id, prs.conduit_id
  FROM service_path sp
  LEFT JOIN physical_resource_span prs ON sp.span_id = prs.span_id
  WHERE sp.service_id = :service_id
),
w_srlg AS (
  SELECT DISTINCT srg.srlg_id FROM shared_risk_group srg
  JOIN hops h ON srg.span_id = h.span_id WHERE h.path_type = 'working'
),
p_srlg AS (
  SELECT DISTINCT srg.srlg_id FROM shared_risk_group srg
  JOIN hops h ON srg.span_id = h.span_id WHERE h.path_type = 'protect'
),
w_cdt AS (SELECT DISTINCT conduit_id FROM hops WHERE path_type = 'working' AND conduit_id IS NOT NULL),
p_cdt AS (SELECT DISTINCT conduit_id FROM hops WHERE path_type = 'protect' AND conduit_id IS NOT NULL),
agg AS (
  SELECT
    COUNT(DISTINCT CASE WHEN path_type = 'working' THEN span_id END) AS working_hops,
    COUNT(DISTINCT CASE WHEN path_type = 'protect' THEN span_id END) AS protect_hops,
    COUNT(DISTINCT CASE WHEN path_type = 'working' THEN conduit_id END) AS working_conduits,
    COUNT(DISTINCT CASE WHEN path_type = 'protect' THEN conduit_id END) AS protect_conduits,
    -- P36-APP-V4-BB-SRLG-DISCLOSURE: backbone spans are BB-* (v3) / BBS-* (v4 segments)
    MAX(CASE WHEN span_id LIKE 'BB%' THEN 1 ELSE 0 END) AS crosses_backbone
  FROM hops
),
score AS (
  SELECT path_diversity_score FROM resilience_score_snapshot
  WHERE service_id = :service_id
  ORDER BY score_time DESC
  LIMIT 1
)
SELECT
  si.service_id,
  si.sold_as_diverse,
  a.working_hops,
  a.protect_hops,
  a.working_conduits,
  a.protect_conduits,
  (SELECT COUNT(*) FROM w_cdt JOIN p_cdt USING (conduit_id)) AS shared_conduit_count,
  (SELECT COUNT(*) FROM w_srlg JOIN p_srlg USING (srlg_id)) AS shared_srlg_count,
  a.crosses_backbone,
  (SELECT ROUND(path_diversity_score, 1) FROM score) AS path_diversity_score
FROM service_inventory si
CROSS JOIN agg a
WHERE si.service_id = :service_id
"""


def classify_diversity(protect_hops: int, shared_conduit_count: int, shared_srlg_count: int, working_hops: int) -> str:
    """BUG-QA-080: fully_diverse | partially_diverse | single_path | unknown from path structure."""
    if working_hops <= 0:
        return "unknown"
    if protect_hops <= 0:
        return "single_path"
    if shared_conduit_count == 0 and shared_srlg_count == 0:
        return "fully_diverse"
    return "partially_diverse"


_SRLG_BY_REGION_SQL = """
SELECT
  srg.srlg_id,
  srg.srlg_type,
  srg.severity,
  srg.span_id,
  -- BUG-QA-080: shared_risk_group has no description column; srlg_name is the label.
  srg.srlg_name AS description,
  prs.site_a_id,
  prs.site_z_id,
  prs.conduit_id,
  ROUND(prs.length_km, 1) AS span_length_km,
  sa.site_name AS site_a_name,
  sz.site_name AS site_z_name
FROM shared_risk_group srg
JOIN physical_resource_span prs ON srg.span_id = prs.span_id AND prs.is_active = TRUE
JOIN geographic_site sa ON prs.site_a_id = sa.site_id
JOIN geographic_site sz ON prs.site_z_id = sz.site_id
WHERE (sa.region = :region OR sz.region = :region)
  AND sa.tier IN ('tier_1', 'tier_2')
  AND sz.tier IN ('tier_1', 'tier_2')
ORDER BY
  CASE srg.severity WHEN 'critical' THEN 1 WHEN 'high' THEN 2 WHEN 'medium' THEN 3 ELSE 4 END,
  srg.srlg_type
LIMIT 500
"""

# P97-APP-V4-SRLG-OVERLAY-SPANS: PRI_V4_KPIS=true SRLG overlay / conduit panel list. The v3 query
# above joins the v3 span table, so SRLG rows keyed on v4 backbone segments (span_id BBS-<route>-NNN,
# conduit_id CDT-BBR-<route>) never reach the v4 /topology BBR conduit panel: after BUG-DW-114 a
# covered BBR conduit would drop the caveat yet list 0 SRLGs. This variant resolves span_id against
# physical_resource_span_v4_candidate (READ-ONLY). Its SPAN-* rows are identical to v3 (same
# conduit/sites/length/is_active), so non-backbone results do not change. Same columns, params,
# ORDER BY and LIMIT as _SRLG_BY_REGION_SQL; that v3 constant stays byte-identical.
_SRLG_BY_REGION_V4_SQL = _SRLG_BY_REGION_SQL.replace(
    "JOIN physical_resource_span prs ON",
    "JOIN physical_resource_span_v4_candidate prs ON",
    1,
)

# P108-APP-SRLG-OVERLAY-LIMIT-TRUNCATION (designer ruling S91 option a, PM R98). The v3
# _SRLG_BY_REGION_SQL above stays byte-identical (freeze sha c24ace6c); /topology no longer reads
# it. Its per-span LIMIT 500 with a tied ORDER BY cut every region (live: 3,382 / 4,722 / 2,114 /
# 3,455 member rows), so only 23-56% of conduit-SRLG pairs reached the UI.
# Two NEW read-only queries replace it on the map and panel. Same joins and region/tier filters,
# so the per-conduit count M in the summary equals the length of the per-conduit list.
# Data note: shared_risk_group severity varies by member span for one srlg_id (713/809 ids), and
# srlg_type never does. So severity is the WORST active member on that conduit.
_SRLG_MEMBER_CTE = """
WITH member AS (
  SELECT
    srg.srlg_id,
    srg.srlg_type,
    srg.severity,
    srg.span_id,
    srg.srlg_name AS description,
    prs.site_a_id,
    prs.site_z_id,
    prs.conduit_id,
    ROUND(prs.length_km, 1) AS span_length_km,
    sa.site_name AS site_a_name,
    sz.site_name AS site_z_name,
    CASE srg.severity WHEN 'critical' THEN 1 WHEN 'high' THEN 2 WHEN 'medium' THEN 3
                      WHEN 'low' THEN 4 ELSE 5 END AS sev_rank
  FROM shared_risk_group srg
  JOIN physical_resource_span prs ON srg.span_id = prs.span_id AND prs.is_active = TRUE
  JOIN geographic_site sa ON prs.site_a_id = sa.site_id
  JOIN geographic_site sz ON prs.site_z_id = sz.site_id
  WHERE (sa.region = :region OR sz.region = :region)
    AND sa.tier IN ('tier_1', 'tier_2')
    AND sz.tier IN ('tier_1', 'tier_2')
    AND prs.conduit_id IS NOT NULL
)"""

# Map badges, ring, '+N' and aria-labels: one row per (conduit_id, srlg_type), no LIMIT (live max
# 16 conduits x 6 types per region). srlg_type is constant per srlg_id, so the sum of srlg_count
# over a conduit's rows is its distinct SRLG count M. Deterministic ORDER BY.
_SRLG_CONDUIT_SUMMARY_SQL = _SRLG_MEMBER_CTE + """
SELECT
  conduit_id,
  srlg_type,
  COUNT(DISTINCT srlg_id) AS srlg_count,
  COUNT(*) AS member_span_count,
  MIN(sev_rank) AS max_severity_rank,
  CASE MIN(sev_rank) WHEN 1 THEN 'critical' WHEN 2 THEN 'high' WHEN 3 THEN 'medium'
                     WHEN 4 THEN 'low' ELSE NULL END AS max_severity
FROM member
GROUP BY conduit_id, srlg_type
ORDER BY conduit_id, max_severity_rank, srlg_type
"""

# Conduit panel list (lazy, per conduit): one row per srlg_id. The kept row is the worst-severity
# member span (tie-break span_id), with member_span_count. Total ORDER BY: severity rank, srlg_type,
# srlg_id, span_id. The LIMIT is a safety cap (live max 134); the UI shows 'Showing N of M' if hit.
# BUG-QA-131: CONDUIT_SRLG_LIST_CAP is the single source of truth for both the SQL LIMIT and the
# row_limit passed to _execute. The LIMIT is built from this int constant (never user input).
CONDUIT_SRLG_LIST_CAP = 500


def _sql_limit(cap: int) -> str:
    """Render a LIMIT clause from a trusted positive int constant (rejects bool/non-int/<=0)."""
    if isinstance(cap, bool) or not isinstance(cap, int) or cap <= 0:
        raise ValueError(f"LIMIT cap must be a positive int, got {cap!r}")
    return "LIMIT " + str(cap)


_CONDUIT_SRLGS_SQL = _SRLG_MEMBER_CTE + """,
ranked AS (
  SELECT
    m.*,
    ROW_NUMBER() OVER (PARTITION BY m.srlg_id ORDER BY m.sev_rank, m.span_id) AS rn,
    COUNT(*) OVER (PARTITION BY m.srlg_id) AS member_span_count
  FROM member m
  WHERE m.conduit_id = :conduit_id
)
SELECT
  srlg_id,
  srlg_type,
  severity,
  span_id,
  description,
  site_a_id,
  site_z_id,
  conduit_id,
  span_length_km,
  site_a_name,
  site_z_name,
  member_span_count
FROM ranked
WHERE rn = 1
ORDER BY sev_rank, srlg_type, srlg_id, span_id
""" + _sql_limit(CONDUIT_SRLG_LIST_CAP) + "\n"


def _span_v4(sql: str) -> str:
    """P97 pattern: the PRI_V4_KPIS variant only swaps the span table (READ-ONLY)."""
    return sql.replace("JOIN physical_resource_span prs ON", "JOIN physical_resource_span_v4_candidate prs ON", 1)


_SRLG_CONDUIT_SUMMARY_V4_SQL = _span_v4(_SRLG_CONDUIT_SUMMARY_SQL)
_CONDUIT_SRLGS_V4_SQL = _span_v4(_CONDUIT_SRLGS_SQL)

_HAZARD_OVERLAY_SQL = """
SELECT
  h.hazard_id,
  h.hazard_type,
  COALESCE(h.description, CONCAT(UPPER(REPLACE(h.hazard_type, '_', ' ')), ' near ', ROUND(h.latitude, 2), ', ', ROUND(h.longitude, 2))) AS name,
  COALESCE(h.severity, 'medium') AS severity,
  h.latitude,
  h.longitude,
  h.event_start,
  COALESCE(hsp.direct_count, 0) AS direct_impact_spans,
  COALESCE(hsp.near_count, 0) AS near_impact_spans,
  COALESCE(hsp.advisory_count, 0) AS advisory_spans
FROM geographic_hazard_event h
LEFT JOIN (
  SELECT
    p.hazard_id,
    CAST(SUM(CASE WHEN p.distance_km < 5 THEN 1 ELSE 0 END) AS INT) AS direct_count,
    CAST(SUM(CASE WHEN p.distance_km >= 5 AND p.distance_km < 25 THEN 1 ELSE 0 END) AS INT) AS near_count,
    CAST(SUM(CASE WHEN p.distance_km >= 25 AND p.distance_km < 100 THEN 1 ELSE 0 END) AS INT) AS advisory_count
  FROM hazard_span_proximity p
  GROUP BY p.hazard_id
) hsp ON hsp.hazard_id = h.hazard_id
WHERE h.event_end IS NULL
ORDER BY
  CASE COALESCE(h.severity, 'medium') WHEN 'critical' THEN 1 WHEN 'high' THEN 2 WHEN 'medium' THEN 3 ELSE 4 END
LIMIT 100
"""

_ACTIONS_SQL = """
SELECT
  a.action_id,
  a.action_type,
  a.service_id,
  CASE
    WHEN ga.city IS NOT NULL AND gz.city IS NOT NULL
    THEN CONCAT(ga.city, '\u2013', gz.city, ' ', UPPER(REPLACE(s.service_type, '_', ' ')), ' ', s.bandwidth)
    ELSE CONCAT(a.service_id, ' ', UPPER(REPLACE(s.service_type, '_', ' ')), ' ', s.bandwidth)
  END AS service_name,
  a.trigger_reason     AS risk_trigger,
  a.priority,
  a.status,
  a.assigned_to,
  a.trigger_reason     AS description,
  a.resolution_notes,
  a.created_at,
  COALESCE(a.resolved_at, a.created_at) AS updated_at,
  -- Hazard context (HAZARD-VIS-SPEC §5) via span_id → nearest active hazard
  hz.hazard_type,
  hz.description       AS hazard_name,
  hz.severity          AS hazard_severity,
  hz_cnt.spans_affected AS hazard_spans_affected,
  hz.latitude          AS hazard_latitude,
  hz.longitude         AS hazard_longitude,
  hz.created_at        AS hazard_last_update
FROM proactive_action a
JOIN service_inventory s       ON a.service_id = s.service_id
LEFT JOIN geographic_site ga   ON s.site_a_id  = ga.site_id
LEFT JOIN geographic_site gz   ON s.site_z_id  = gz.site_id
LEFT JOIN (
  SELECT p.span_id, p.hazard_id,
         ROW_NUMBER() OVER (PARTITION BY p.span_id ORDER BY p.distance_km) AS rn
  FROM hazard_span_proximity p
  JOIN geographic_hazard_event h ON p.hazard_id = h.hazard_id
  WHERE h.event_end IS NULL AND p.distance_km < 25
) nearest_hz ON nearest_hz.span_id = a.span_id AND nearest_hz.rn = 1
LEFT JOIN geographic_hazard_event hz ON nearest_hz.hazard_id = hz.hazard_id
LEFT JOIN (
  SELECT hazard_id, CAST(COUNT(DISTINCT span_id) AS INT) AS spans_affected
  FROM hazard_span_proximity
  WHERE distance_km < 25
  GROUP BY hazard_id
) hz_cnt ON hz_cnt.hazard_id = nearest_hz.hazard_id
ORDER BY
  CASE a.priority WHEN 'critical' THEN 1 WHEN 'high' THEN 2 WHEN 'medium' THEN 3 ELSE 4 END,
  a.created_at DESC
"""


# ---------------------------------------------------------------------------
# CatalogSqlService
# ---------------------------------------------------------------------------

class CatalogSqlService:
    """Reads resilience scorecard data from Unity Catalog gold tables."""

    def __init__(self, config: AppConfig):
        self._config = config
        self._w: WorkspaceClient | None = None
        self._available = False
        self._init()

    def _init(self) -> None:
        try:
            self._w = WorkspaceClient()
            # Quick connectivity test — query row count
            result = self._execute(
                "SELECT COUNT(*) AS cnt FROM resilience_score_snapshot"
            )
            if result and result[0]["cnt"] > 0:
                self._available = True
                logger.info(
                    "CatalogSqlService ready — %d scores in gold tables",
                    result[0]["cnt"],
                )
            else:
                logger.warning("Gold tables empty — falling back to mock")
        except Exception:
            logger.warning(
                "CatalogSqlService init failed — falling back to mock",
                exc_info=True,
            )

    @property
    def is_available(self) -> bool:
        return self._available

    def _execute(
        self,
        sql: str,
        row_limit: int = 12000,
        params: dict[str, str] | None = None,
    ) -> list[dict[str, Any]] | None:
        """Execute SQL via Statement Execution API and return rows as dicts.

        BUG-QA-077: user-supplied values MUST be passed in ``params`` and referenced as
        ``:name`` markers in the SQL. Never interpolate them into the statement text.
        """
        if self._w is None:
            return None
        try:
            parameters = (
                [StatementParameterListItem(name=k, value=v, type="STRING") for k, v in params.items()]
                if params
                else None
            )
            resp = self._w.statement_execution.execute_statement(
                warehouse_id=self._config.warehouse_id,
                statement=sql,
                catalog=self._config.catalog,
                schema=self._config.schema_name,
                wait_timeout="50s",
                row_limit=row_limit,
                parameters=parameters,
            )
            if resp.status and resp.status.state == StatementState.SUCCEEDED:
                cols = [c.name for c in resp.manifest.schema.columns]
                rows = []
                if resp.result and resp.result.data_array:
                    for raw_row in resp.result.data_array:
                        row = {}
                        for i, col in enumerate(cols):
                            val = raw_row[i]
                            # Parse numeric types — API returns all values as strings
                            col_type = resp.manifest.schema.columns[i].type_name
                            if val is not None and col_type in (
                                ColumnInfoTypeName.INT,
                                ColumnInfoTypeName.LONG,
                                ColumnInfoTypeName.SHORT,
                            ):
                                row[col] = int(val)
                            elif val is not None and col_type in (
                                ColumnInfoTypeName.DOUBLE,
                                ColumnInfoTypeName.FLOAT,
                                ColumnInfoTypeName.DECIMAL,
                            ):
                                row[col] = float(val)
                            else:
                                row[col] = val
                        rows.append(row)
                return rows
            else:
                logger.warning(
                    "Statement failed: %s",
                    resp.status.error if resp.status else "unknown",
                )
                return None
        except Exception:
            logger.warning("SQL execution failed", exc_info=True)
            return None

    # ------------------------------------------------------------------
    # Scorecard endpoints
    # ------------------------------------------------------------------

    def list_scores(
        self,
        min_score: float | None = None,
        max_score: float | None = None,
        customer_id: str | None = None,
    ) -> list[dict] | None:
        """Return all resilience scores with service/customer info."""
        rows = self._execute(_SCORES_SQL)
        if rows is None:
            return None

        # Enrich with computed fields
        for r in rows:
            score = r.get("resilience_score", 0) or 0
            r["path_diversity_rating"] = _score_to_rating(score)

        # Apply filters
        if min_score is not None:
            rows = [r for r in rows if (r.get("resilience_score") or 0) >= min_score]
        if max_score is not None:
            rows = [r for r in rows if (r.get("resilience_score") or 0) <= max_score]
        if customer_id:
            rows = [r for r in rows if r.get("customer_id") == customer_id]

        return rows

    def get_summary(self) -> dict | None:
        """Return aggregate summary from all services."""
        rows = self._execute(_SUMMARY_SQL)
        if rows is None or len(rows) == 0:
            return None
        row = rows[0]
        return {
            "total_services": int(row.get("total_services", 0)),
            "avg_resilience_score": float(row.get("avg_resilience_score", 0)),
            "critical_count": int(row.get("critical_count", 0) or 0),
            "at_risk_count": int(row.get("at_risk_count", 0) or 0),
            "moderate_count": int(row.get("moderate_count", 0) or 0),
            "healthy_count": int(row.get("healthy_count", 0) or 0),
            "risk_level_cuts": self.get_risk_level_cuts(),
            "total_single_point_failures": int(row.get("total_single_point_failures", 0)),
            "total_srlg_groups": int(row.get("total_srlg_groups", 0)),
            "total_revenue_at_risk_usd": float(row.get("total_revenue_at_risk_usd", 0) or 0),
        }

    def get_risk_level_cuts(self) -> list[dict]:
        """Governed bands worst to best from risk_band_vocabulary; falls back to 40/60/80 constants."""
        rows = self._execute(_RISK_LEVEL_CUTS_SQL)
        if not rows:
            return [dict(c) for c in GOVERNED_RISK_CUTS]
        return [
            {
                "level": str(r["level"]),
                "score_min_inclusive": float(r["score_min_inclusive"]),
                "score_max_exclusive": float(r["score_max_exclusive"]),
            }
            for r in rows
        ]

    def get_risk_distribution(self) -> list[dict] | None:
        """Return risk breakdown by category."""
        rows = self._execute(_RISK_DISTRIBUTION_SQL)
        if rows is None:
            return None
        result = []
        for row in rows:
            total = max(int(row.get("total", 1)), 1)
            at_risk = int(row.get("at_risk_count", 0))
            result.append({
                "category": row["category"],
                "count": at_risk,
                "percentage": round(at_risk / total * 100, 1),
            })
        return result

    def get_service_score(self, service_id: str) -> dict | None:
        """Get resilience score for a single service."""
        sql = """
            SELECT
              r.service_id,
              CASE
                WHEN ga.city IS NOT NULL AND gz.city IS NOT NULL
                THEN CONCAT(ga.city, '\u2013', gz.city, ' ', UPPER(REPLACE(s.service_type, '_', ' ')), ' ', s.bandwidth)
                ELSE CONCAT(r.service_id, ' ', UPPER(REPLACE(s.service_type, '_', ' ')), ' ', s.bandwidth)
              END AS service_name,
              s.customer_id,
              c.customer_name,
              ROUND(r.overall_score, 1)            AS resilience_score,
              ROUND(r.path_diversity_score, 1)     AS physical_redundancy_score,
              ROUND(r.telemetry_health_score, 1)   AS network_health_score,
              ROUND(r.hazard_exposure_score, 1)    AS environmental_risk_score,
              r.srlg_count,
              r.active_alarms                      AS single_point_failures,
              r.score_time                         AS snapshot_timestamp,
              ROUND(r.revenue_at_risk_usd, 2)      AS revenue_at_risk_usd
            FROM resilience_score_snapshot r
            JOIN service_inventory s        ON r.service_id = s.service_id
            JOIN customer c                 ON s.customer_id = c.customer_id
            LEFT JOIN geographic_site ga    ON s.site_a_id   = ga.site_id
            LEFT JOIN geographic_site gz    ON s.site_z_id   = gz.site_id
            WHERE r.service_id = :service_id
        """
        rows = self._execute(sql, params={"service_id": service_id})
        if rows is None or len(rows) == 0:
            return None
        row = rows[0]
        score = row.get("resilience_score", 0) or 0
        row["path_diversity_rating"] = _score_to_rating(score)
        return row

    def get_hazard_list(self) -> list[dict] | None:
        """Return active hazard events for the hazard summary table."""
        rows = self._execute(_HAZARD_LIST_SQL)
        if rows is None:
            return None
        # Ensure boolean for is_active
        for r in rows:
            r["is_active"] = bool(r.get("is_active", False))
            r["spans_affected"] = int(r.get("spans_affected", 0))
        return rows

    def get_hazard_summary(self) -> dict | None:
        """Return hazard KPI summary: active hazards, spans at risk, services impacted, revenue exposed."""
        rows = self._execute(_HAZARD_SUMMARY_SQL)
        if rows is None or len(rows) == 0:
            return None
        row = rows[0]
        return {
            "active_hazards": int(row.get("active_hazards", 0)),
            "spans_at_risk": int(row.get("spans_at_risk", 0)),
            "services_impacted": int(row.get("services_impacted", 0)),
            "revenue_exposed_usd": float(row.get("revenue_exposed_usd", 0) or 0),
        }

    # ------------------------------------------------------------------
    # Product Offerings (P10-APP-PRODUCT-VIEW-PREP)
    # P20-APP-LINT-CLEANUP: Removed F811 duplicate (was lines 697+710)
    # ------------------------------------------------------------------

    def list_product_offerings(self) -> list[dict] | None:
        """Return Lakelink Fiber product offerings from UC."""
        rows = self._execute(_PRODUCT_OFFERINGS_SQL)
        if rows is None:
            return None
        for r in rows:
            r["is_diverse_eligible"] = bool(r.get("is_diverse_eligible", False))
        return rows

    # ------------------------------------------------------------------
    # Hazard × Span Crosswalk (P10-APP-HAZARD-XWALK-VIEW)
    # ------------------------------------------------------------------

    def get_crosswalk(self, hazard_type: str | None = None) -> list[dict] | None:
        """Return in-radius hazard×span crosswalk aggregated by type × proximity band.

        Only rows with is_within_radius = TRUE are counted (BUG-QA-129).
        """
        if hazard_type:
            sql = """
                SELECT
                  hazard_type,
                  proximity_band,
                  CAST(COUNT(*) AS INT) AS intersection_count,
                  CAST(COUNT(DISTINCT span_id) AS INT) AS distinct_spans,
                  ROUND(AVG(affected_service_cnt), 1) AS avg_services_per_span,
                  ROUND(AVG(distance_km), 2) AS avg_distance_km
                FROM hazard_span_intersection
                WHERE is_within_radius = TRUE
                  AND hazard_type = :hazard_type
                GROUP BY hazard_type, proximity_band
                ORDER BY CASE proximity_band
                    WHEN 'direct_impact' THEN 1
                    WHEN 'near_field' THEN 2
                    WHEN 'buffer_zone' THEN 3
                  END
            """
            return self._execute(sql, params={"hazard_type": hazard_type})
        return self._execute(_CROSSWALK_SQL)

    def get_crosswalk_totals(self, hazard_type: str | None = None) -> dict | None:
        """Return true tfoot totals for the crosswalk table (BUG-DW-164).

        distinct_spans is COUNT(DISTINCT span_id) over the whole scope, never a
        sum of per-bucket distinct counts (a span can sit in many buckets).
        """
        if hazard_type:
            rows = self._execute(
                _CROSSWALK_TOTALS_SQL + "  AND hazard_type = :hazard_type\n",
                params={"hazard_type": hazard_type},
            )
        else:
            rows = self._execute(_CROSSWALK_TOTALS_SQL)
        if rows is None or len(rows) == 0:
            return None
        row = rows[0]
        return {
            "hazard_type": hazard_type or None,
            "intersection_count": int(row.get("intersection_count") or 0),
            "distinct_spans": int(row.get("distinct_spans") or 0),
        }

    def get_crosswalk_summary(self) -> dict | None:
        """Return KPI summary for the hazard crosswalk view."""
        rows = self._execute(_CROSSWALK_SUMMARY_SQL)
        if rows is None or len(rows) == 0:
            return None
        row = rows[0]
        total_spans = max(int(row.get("total_spans", 1)), 1)
        distinct_exposed = int(row.get("distinct_spans_exposed", 0))
        return {
            "total_intersections": int(row.get("total_intersections", 0)),
            "distinct_spans_exposed": distinct_exposed,
            "total_spans": total_spans,
            "exposure_pct": round(distinct_exposed / total_spans * 100, 1),
            "hazard_types": int(row.get("hazard_types", 0)),
            "direct_impact_count": int(row.get("direct_impact_count", 0)),
            "near_field_count": int(row.get("near_field_count", 0)),
            "buffer_zone_count": int(row.get("buffer_zone_count", 0)),
        }

    def list_actions(
        self,
        status_filter: str | None = None,
        priority_filter: str | None = None,
    ) -> list[dict] | None:
        """Return proactive actions from UC gold table."""
        rows = self._execute(_ACTIONS_SQL)
        if rows is None:
            return None

        # BUG-DW-030: No normalization needed — UI now uses 'cancelled' to match UC data

        # Apply filters
        if status_filter:
            rows = [r for r in rows if r.get("status") == status_filter]
        if priority_filter:
            rows = [r for r in rows if r.get("priority") == priority_filter]

        return rows

    # ------------------------------------------------------------------
    # Topology endpoints (TOPOLOGY-VIS-SPEC §10, §13)
    # ------------------------------------------------------------------

    def get_topology_regions(self) -> list[dict] | None:
        """Return region-level topology summary (4 rows)."""
        rows = self._execute(_TOPOLOGY_REGIONS_SQL)
        if rows is None:
            return None
        for r in rows:
            r["site_count"] = int(r.get("site_count", 0))
            r["tier_1_count"] = int(r.get("tier_1_count", 0))
            r["tier_2_count"] = int(r.get("tier_2_count", 0))
            r["tier_3_count"] = int(r.get("tier_3_count", 0))
            r["co_count"] = int(r.get("co_count", 0))
            r["dc_count"] = int(r.get("dc_count", 0))
            r["conduit_count"] = int(r.get("conduit_count", 0))
            r["span_count"] = int(r.get("span_count", 0))
        return rows

    def get_topology_sites(self, region: str) -> list[dict] | None:
        """Return tier_1+tier_2 sites in a region for drill-in view."""
        rows = self._execute(_TOPOLOGY_SITES_SQL, params={"region": region})
        if rows is None:
            return None
        for r in rows:
            r["conduit_count"] = int(r.get("conduit_count", 0))
            r["latitude"] = float(r.get("latitude", 0))
            r["longitude"] = float(r.get("longitude", 0))
        return rows

    def get_topology_conduits(self, region: str, v4: bool = False) -> list[dict] | None:
        """Return conduits between tier_1+tier_2 sites in a region.

        v4=True (PRI_V4_KPIS) reads the v4 shadow tables and adds span_coverage_class
        (P36-APP-V4-CONDUIT-COVERAGE-FILTER). v4=False is the unchanged v3 freeze query.
        """
        sql = _TOPOLOGY_CONDUITS_V4_SQL if v4 else _TOPOLOGY_CONDUITS_SQL
        rows = self._execute(sql, params={"region": region})
        if rows is None:
            return None
        for r in rows:
            r["span_count"] = int(r.get("span_count", 0))
            r["backbone_span_count"] = int(r.get("backbone_span_count", 0) or 0)
            # BUG-DW-114: v4 only. Absent on the v3 freeze query -> None (UI falls back to all BB).
            if r.get("backbone_uncovered_span_count") is not None:
                r["backbone_uncovered_span_count"] = int(r["backbone_uncovered_span_count"])
            r["length_km"] = float(r.get("length_km", 0))
        return rows

    # ------------------------------------------------------------------
    # Conduit coverage (P35-APP-CONDUIT-COVERAGE-BADGE) — v4 shadow, read-only
    # ------------------------------------------------------------------

    def list_conduit_coverage(
        self,
        coverage_class: str | None = "REAL_SEGMENTED",
        region: str | None = None,
    ) -> list[dict] | None:
        """Return conduits with span_coverage_class. coverage_class=None means all classes.

        coverage_class is allow-listed; both values are bound as statement parameters
        (BUG-QA-077). Only fixed clause text is spliced into {where}.
        """
        clauses: list[str] = []
        params: dict[str, str] = {}
        if coverage_class is not None:
            if coverage_class not in _CONDUIT_COVERAGE_CLASSES:
                raise ValueError(f"invalid coverage_class: {coverage_class}")
            clauses.append("AND c.span_coverage_class = :coverage_class")
            params["coverage_class"] = coverage_class
        if region:
            clauses.append("AND sa.region = :region")
            params["region"] = region
        sql = _CONDUIT_COVERAGE_SQL.replace("{where}", " ".join(clauses))
        rows = self._execute(sql, row_limit=5000, params=params or None)
        if rows is None:
            return None
        for r in rows:
            for k in ("length_km", "segmented_km", "coverage_pct"):
                r[k] = float(r.get(k) or 0)
            for k in ("lat_a", "lon_a", "lat_z", "lon_z"):
                r[k] = float(r[k]) if r.get(k) is not None else None
        return rows

    def get_conduit_coverage_summary(self) -> dict | None:
        """Per-class conduit counts for the coverage legend."""
        rows = self._execute(_CONDUIT_COVERAGE_SUMMARY_SQL)
        if rows is None:
            return None
        # Classes present in the data, in known order; unknown future classes go last.
        order = {c: i for i, c in enumerate(_CONDUIT_COVERAGE_CLASSES)}
        rows = sorted(
            (r for r in rows if r.get("span_coverage_class")),
            key=lambda r: (order.get(r["span_coverage_class"], len(order)), r["span_coverage_class"]),
        )
        classes = [
            {
                "span_coverage_class": r["span_coverage_class"],
                "conduit_count": int(r.get("conduit_count") or 0),
                "length_km": float(r.get("length_km") or 0),
                "segmented_km": float(r.get("segmented_km") or 0),
            }
            for r in rows
        ]
        return {
            "total_conduits": sum(c["conduit_count"] for c in classes),
            "classes": classes,
            "source_table": _CONDUIT_COVERAGE_TABLE,
        }

    # ------------------------------------------------------------------
    # Path trace + SRLG + Hazard overlay (TOPOLOGY-VIS-SPEC §2, §3, §4)
    # ------------------------------------------------------------------

    def get_service_path_trace(self, service_id: str, v4: bool = False) -> list[dict] | None:
        """Return hop-by-hop path for a service (working + protect).

        v4=True (PRI_V4_KPIS, BUG-QA-094) remaps v3 backbone hops onto their v4 CDT-BBR-* route
        conduit so they match the v4 /topology edges. v4=False is the unchanged v3 freeze query.
        """
        sql = _SERVICE_PATH_TRACE_V4_SQL if v4 else _SERVICE_PATH_TRACE_SQL
        rows = self._execute(sql, row_limit=500, params={"service_id": service_id})
        if rows is None:
            return None
        for r in rows:
            r["hop_index"] = int(r.get("hop_index", 0))
            r["span_length_km"] = float(r.get("span_length_km", 0) or 0)
            r["conduit_length_km"] = float(r.get("conduit_length_km", 0) or 0)
            r["strand_count"] = int(r.get("strand_count", 0) or 0)
        return rows

    def get_service_diversity(self, service_id: str) -> dict | None:
        """Return diversity status for a service.

        Returns None only when the query succeeded with zero rows (service not found).
        Raises CatalogQueryError when the live query failed (BUG-QA-086), so the router
        can answer 503 + X-PRI-Data-Source: unavailable instead of a false 404.
        """
        rows = self._execute(_SERVICE_DIVERSITY_SQL, params={"service_id": service_id})
        if rows is None:
            raise CatalogQueryError(f"Diversity query failed for service {service_id}")
        if len(rows) == 0:
            return None
        row = rows[0]
        working_hops = int(row.get("working_hops", 0) or 0)
        protect_hops = int(row.get("protect_hops", 0) or 0)
        shared_conduits = int(row.get("shared_conduit_count", 0) or 0)
        shared_srlgs = int(row.get("shared_srlg_count", 0) or 0)
        sold = row.get("sold_as_diverse")
        score = row.get("path_diversity_score")
        return {
            "service_id": row.get("service_id"),
            "diversity_status": classify_diversity(protect_hops, shared_conduits, shared_srlgs, working_hops),
            "working_hops": working_hops,
            "protect_hops": protect_hops,
            "working_conduits": int(row.get("working_conduits", 0) or 0),
            "protect_conduits": int(row.get("protect_conduits", 0) or 0),
            "shared_conduit_count": shared_conduits,
            "shared_srlg_count": shared_srlgs,
            "sold_as_diverse": None if sold is None else str(sold).lower() in ("true", "1"),
            "path_diversity_score": None if score is None else float(score),
            "crosses_backbone": (
                None if row.get("crosses_backbone") is None else int(row["crosses_backbone"]) > 0
            ),
        }

    def get_srlgs_by_region(self, region: str, v4: bool = False) -> list[dict] | None:
        """Return SRLG memberships for spans in a region.

        v4=True (PRI_V4_KPIS, P97-APP-V4-SRLG-OVERLAY-SPANS) resolves span_id against the v4
        span table so SRLG rows on BBS-* segments carry their CDT-BBR-* conduit_id and land on
        the v4 /topology conduit panel. v4=False is the unchanged v3 freeze query.
        """
        sql = _SRLG_BY_REGION_V4_SQL if v4 else _SRLG_BY_REGION_SQL
        rows = self._execute(sql, row_limit=500, params={"region": region})
        if rows is None:
            return None
        for r in rows:
            r["span_length_km"] = float(r.get("span_length_km", 0) or 0)
        return rows

    def get_srlg_conduit_summary(self, region: str, v4: bool = False) -> list[dict] | None:
        """P108: per-(conduit_id, srlg_type) SRLG aggregate for a region, complete (no LIMIT)."""
        sql = _SRLG_CONDUIT_SUMMARY_V4_SQL if v4 else _SRLG_CONDUIT_SUMMARY_SQL
        rows = self._execute(sql, row_limit=10000, params={"region": region})
        if rows is None:
            return None
        for r in rows:
            r["srlg_count"] = int(r.get("srlg_count", 0) or 0)
            r["member_span_count"] = int(r.get("member_span_count", 0) or 0)
            r.pop("max_severity_rank", None)
        return rows

    def get_conduit_srlgs(self, conduit_id: str, region: str, v4: bool = False) -> list[dict] | None:
        """P108: distinct SRLGs on one conduit (worst member per srlg_id), deterministic order."""
        sql = _CONDUIT_SRLGS_V4_SQL if v4 else _CONDUIT_SRLGS_SQL
        rows = self._execute(
            sql, row_limit=CONDUIT_SRLG_LIST_CAP, params={"region": region, "conduit_id": conduit_id}
        )
        if rows is None:
            return None
        for r in rows:
            r["span_length_km"] = float(r.get("span_length_km", 0) or 0)
            r["member_span_count"] = int(r.get("member_span_count", 1) or 1)
        return rows

    def get_hazard_overlay(self) -> list[dict] | None:
        """Return active hazards for the topology overlay."""
        rows = self._execute(_HAZARD_OVERLAY_SQL)
        if rows is None:
            return None
        for r in rows:
            r["latitude"] = float(r.get("latitude", 0) or 0)
            r["longitude"] = float(r.get("longitude", 0) or 0)
            r["direct_impact_spans"] = int(r.get("direct_impact_spans", 0) or 0)
            r["near_impact_spans"] = int(r.get("near_impact_spans", 0) or 0)
            r["advisory_spans"] = int(r.get("advisory_spans", 0) or 0)
        return rows

    def get_action_summary(self) -> dict | None:
        """Aggregate action queue counts from UC."""
        sql = """
            SELECT
              COUNT(*)                                                AS total_actions,
              SUM(CASE WHEN status = 'pending'     THEN 1 ELSE 0 END) AS pending_count,
              SUM(CASE WHEN status = 'in_progress' THEN 1 ELSE 0 END) AS in_progress_count,
              SUM(CASE WHEN status = 'completed'   THEN 1 ELSE 0 END) AS completed_count,
              SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) AS cancelled_count,
              SUM(CASE WHEN status = 'dismissed' THEN 1 ELSE 0 END) AS dismissed_count,
              SUM(CASE WHEN status = 'pending' AND priority = 'critical' THEN 1 ELSE 0 END) AS critical_pending
            FROM proactive_action
        """
        rows = self._execute(sql)
        if rows is None or len(rows) == 0:
            return None
        row = rows[0]
        return {
            "total_actions": int(row.get("total_actions", 0)),
            "pending_count": int(row.get("pending_count", 0)),
            "in_progress_count": int(row.get("in_progress_count", 0)),
            "completed_count": int(row.get("completed_count", 0)),
            "cancelled_count": int(row.get("cancelled_count", 0)),
            "dismissed_count": int(row.get("dismissed_count", 0) or 0),
            "critical_pending": int(row.get("critical_pending", 0)),
        }

    def get_bb_srlg_coverage(self) -> str | None:
        """'complete' only if >= 1 active backbone span exists and 0 are missing an SRLG row.

        Any uncovered backbone span (partial backfill) or no backbone spans at all -> 'partial'.
        None = unknown (query failed / null counts); the router then reports 'partial'.
        """
        rows = self._execute(_BB_SRLG_COVERAGE_SQL)
        if not rows:
            return None
        active = rows[0].get("bb_active_spans")
        uncovered = rows[0].get("bb_uncovered_spans")
        if active is None or uncovered is None:
            return None
        return "complete" if int(active) > 0 and int(uncovered) == 0 else "partial"

    def get_v4_report_status(self) -> str | None:
        """'INTERIM' or 'FINAL' from the v4 delta attribution table. None = unknown."""
        rows = self._execute(_V4_REPORT_STATUS_SQL)
        if not rows:
            return None
        state = rows[0].get("report_status")
        return state if state in ("INTERIM", "FINAL") else None

    def get_provisional_objects(self) -> list[str] | None:
        """BUG-QA-100: KEEP_V3 candidates that would be KEPT_V3_PROVISIONAL in partial mode.

        A candidate counts only if it is in the v3 manifest and has a live object, so DEFERRED_V4_1
        v4-only objects are excluded. Returns None when the query fails, and the router then uses
        DEFAULT_PROVISIONAL_OBJECTS.
        """
        rows = self._execute(_PROVISIONAL_OBJECTS_SQL)
        if rows is None:
            return None
        return [r["object_name"] for r in rows if r.get("object_name")]

    def get_mrc_protected(self) -> dict | None:
        """MRC Protected KPI from the v4 metric view (P36-APP-V4-MRC-PROTECTED-KPI).

        Deduplicated per service inside the metric view; never sum per action.
        Returns None on null/zero so the UI hides the card instead of showing $0.
        """
        rows = self._execute(_MRC_PROTECTED_SQL)
        if not rows:
            return None
        row = rows[0]
        keys = ("mrc_protected_usd", "services_protected", "mrc_share", "total_mrc_usd", "total_services")
        if any(row.get(k) is None for k in keys):
            return None
        mrc = float(row["mrc_protected_usd"])
        services = int(row["services_protected"])
        if mrc <= 0 or services <= 0:
            return None
        return {
            "mrc_protected_usd": mrc,
            "services_protected": services,
            "mrc_share": float(row["mrc_share"]),
            "total_mrc_usd": float(row["total_mrc_usd"]),
            "total_services": int(row["total_services"]),
            "source": _MRC_PROTECTED_VIEW,
        }
