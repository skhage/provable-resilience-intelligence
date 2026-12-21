"""Consolidated tests: crosswalk (P379). Merged from 4 modules: test_crosswalk_dw163.py, test_crosswalk_totals_dw164.py, test_crosswalk_totals_dw166.py, test_hsi_crosswalk_in_radius_p108.py."""


# ======================================================================
# Section: test_crosswalk_dw163.py
# ======================================================================
"""BUG-DW-163 regression tests — hazard crosswalk filter focus retention and result
announcement.

Acceptance criteria (from @designer S115, P172):
  (a) The <select id="xwalk-hazard-filter"> must NOT be a descendant of the
      Suspense fallback swap — i.e. it lives above (or outside) the <Suspense>
      boundary. setHazardFilter is called inside startTransition.
  (b) A polite live region (role="status") exists outside the table and will
      contain a status string matching 'Showing N rows for <label>'.
  (c) grep lumen = 0 in the source file.
  (d) The error-fallback container has role="alert".

These tests parse the TSX source as text (no JSX transpiler on serverless).
They are designed to FAIL on HEAD 22ed333 and PASS after the fix.
"""
import re
import pathlib
import pytest

_SRC = pathlib.Path(__file__).resolve().parent.parent / (
    "apps/resilience-scorecard/src/resilience_scorecard/ui/components/hazards/"
    "hazard-crosswalk-table.tsx"
)


@pytest.fixture(scope="module")
def source() -> str:
    return _SRC.read_text(encoding="utf-8")


# ---------- (a) select is above Suspense ----------------------------------


def test_select_above_suspense(source: str):
    """The <select id='xwalk-hazard-filter'> must appear BEFORE the first
    <Suspense in the file.  If it is inside the Suspense subtree, React
    will unmount it on suspension and the user loses focus."""
    sel_pos = source.find('id="xwalk-hazard-filter"')
    # BUG-DW-178: Suspense now lives inside the shared <RetryBoundary>.
    sus_pos = source.find("<RetryBoundary")
    assert sel_pos != -1, "select element not found"
    assert sus_pos != -1, "Suspense boundary not found"
    assert sel_pos < sus_pos, (
        f"select (pos {sel_pos}) must appear before <Suspense (pos {sus_pos})"
    )


def test_filter_uses_start_transition(source: str):
    """setHazardFilter (or setCommittedFilter) must be called inside
    startTransition to keep the current table mounted during the fetch."""
    assert "startTransition" in source, "startTransition not found"
    # The pattern: startTransition(() => { ...setCommitted... or setHazard... })
    assert re.search(
        r"startTransition\s*\(\s*\(\)\s*=>\s*\{?", source
    ), "startTransition call pattern not found"


def test_useTransition_imported(source: str):
    """useTransition must be imported from React."""
    assert re.search(r'import\s+\{[^}]*useTransition[^}]*\}\s+from\s+["\x27]react["\x27]', source)


# ---------- (b) live region for result announcement -----------------------


def test_live_region_exists(source: str):
    """A polite live region (role='status') must exist outside the table."""
    assert 'role="status"' in source, "No role='status' live region found"


def test_status_text_format(source: str):
    """The status text must include 'Showing' and 'rows for' so screen readers
    announce count + filter label."""
    # The format string in the useEffect
    assert re.search(r'[\x27"`]Showing\s', source), (
        "Status text 'Showing ...' pattern not found"
    )
    assert re.search(r"rows\s+for", source), (
        "Status text '... rows for ...' pattern not found"
    )


# ---------- (c) branding: zero 'lumen' hits -------------------------------


def test_no_lumen_string(source: str):
    hits = [
        (i + 1, line)
        for i, line in enumerate(source.splitlines())
        if re.search(r"lumen", line, re.IGNORECASE)
    ]
    assert hits == [], f"'lumen' found on lines: {[h[0] for h in hits]}"


# ---------- (d) error fallback has role=alert -----------------------------


def test_error_fallback_role_alert(source: str):
    """The ErrorBoundary fallback container must carry role='alert' so a load
    failure is announced to assistive technology."""
    # Find the fallbackRender region
    # BUG-DW-178: fallback moved to <RetryBoundary fallback={(retryButton) => ...}>.
    fb_idx = source.find("fallback={(retryButton) =>")
    assert fb_idx != -1, "RetryBoundary fallback not found"
    fb_region = source[fb_idx : fb_idx + 400]
    assert 'role="alert"' in fb_region, (
        "role='alert' missing from error-fallback container"
    )


# ---------- aria-busy on scroll region ------------------------------------


def test_aria_busy_on_scroll_region(source: str):
    """The scroll region must have aria-busy={isPending} so assistive
    technology knows the table is being updated."""
    assert "aria-busy={isPending}" in source, (
        "aria-busy={isPending} not found on scroll region"
    )


# ---------- requestedFilter / committedFilter split -----------------------


def test_dual_filter_state(source: str):
    """The component should maintain separate requested and committed filter
    states so the <select> reflects the user's choice immediately while the
    query uses the deferred committed value."""
    assert "requestedFilter" in source, "requestedFilter state not found"
    assert "committedFilter" in source, "committedFilter state not found"
    assert 'value={requestedFilter}' in source, (
        "select should use requestedFilter for its value"
    )
    assert 'hazardFilter={committedFilter}' in source, (
        "CrosswalkTableContent should receive committedFilter"
    )



# ======================================================================
# Section: test_crosswalk_totals_dw164.py
# ======================================================================
"""BUG-DW-164 regression tests: /hazards crosswalk tfoot 'Spans' must be a true
COUNT(DISTINCT span_id) over the filter scope, never a sum of per-bucket distinct counts.

Acceptance (from @designer S115, P172):
  * 'All Hazard Types' tfoot Spans == summary distinct_spans_exposed and <= total_spans.
  * A single type matches COUNT(DISTINCT) for that type.
  * A unit test with overlapping spans across bands proves the value is not a sum.
  * Tests fail on 22ed333 (no totals endpoint/SQL; tfoot used rows.reduce on distinct_spans).
"""
import pathlib
import re
import sqlite3

import pytest

from resilience_scorecard.backend.services import catalog_sql, mock_data

_ROOT = pathlib.Path(__file__).resolve().parent.parent
_TSX = _ROOT / (
    "apps/resilience-scorecard/src/resilience_scorecard/ui/components/hazards/"
    "hazard-crosswalk-table.tsx"
)
_ROUTER = _ROOT / "apps/resilience-scorecard/src/resilience_scorecard/backend/router.py"


# ---------- SQL semantics on overlapping spans (sqlite stand-in) -------------


@pytest.fixture()
def db():
    con = sqlite3.connect(":memory:")
    con.execute(
        "CREATE TABLE hazard_span_intersection (span_id TEXT, hazard_type TEXT, "
        "proximity_band TEXT, is_within_radius BOOLEAN)"
    )
    rows = [
        # S1 sits in 3 buckets, S2 in 2 buckets, S3 in 1; S4 is out of radius only.
        ("S1", "wildfire", "direct_impact", 1),
        ("S1", "wildfire", "buffer_zone", 1),
        ("S1", "flood", "near_field", 1),
        ("S2", "wildfire", "near_field", 1),
        ("S2", "flood", "near_field", 1),
        ("S3", "flood", "buffer_zone", 1),
        ("S4", "flood", "buffer_zone", 0),
    ]
    con.executemany("INSERT INTO hazard_span_intersection VALUES (?,?,?,?)", rows)
    yield con
    con.close()


def _bucket_sum(con, hazard_type=None):
    where = "WHERE is_within_radius = TRUE" + (" AND hazard_type = :h" if hazard_type else "")
    q = (
        "SELECT SUM(d) FROM (SELECT COUNT(DISTINCT span_id) AS d FROM hazard_span_intersection "
        f"{where} GROUP BY hazard_type, proximity_band)"
    )
    return con.execute(q, {"h": hazard_type}).fetchone()[0]


def _service(con):
    svc = object.__new__(catalog_sql.CatalogSqlService)

    def _execute(sql, params=None):
        cur = con.execute(sql, params or {})
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

    svc._execute = _execute
    return svc


def test_all_types_total_is_distinct_not_sum(db):
    t = _service(db).get_crosswalk_totals()
    assert t["distinct_spans"] == 3  # S1, S2, S3
    assert _bucket_sum(db) == 6  # the old tfoot value: 3x S1 + 2x S2 + 1x S3
    assert t["distinct_spans"] != _bucket_sum(db)
    assert t["intersection_count"] == 6  # COUNT(*) stays additive, S4 excluded


def test_single_type_total_is_distinct_not_sum(db):
    t = _service(db).get_crosswalk_totals(hazard_type="wildfire")
    assert t == {"hazard_type": "wildfire", "intersection_count": 3, "distinct_spans": 2}
    assert _bucket_sum(db, "wildfire") == 3


def test_out_of_radius_excluded(db):
    t = _service(db).get_crosswalk_totals(hazard_type="flood")
    assert t["distinct_spans"] == 3  # S1, S2, S3; S4 is is_within_radius = FALSE
    assert t["intersection_count"] == 3


def test_totals_sql_uses_count_distinct_and_bound_param():
    sql = catalog_sql._CROSSWALK_TOTALS_SQL
    assert "COUNT(DISTINCT span_id)" in sql
    assert "is_within_radius = TRUE" in sql
    assert "GROUP BY" not in sql
    src = pathlib.Path(catalog_sql.__file__).read_text(encoding="utf-8")
    body = src[src.index("def get_crosswalk_totals"):src.index("def get_crosswalk_summary")]
    assert ":hazard_type" in body and "f\"" not in body  # no string interpolation


# ---------- mock data follows the same rule ---------------------------------


def test_mock_all_types_matches_summary_kpi():
    t = mock_data.generate_mock_crosswalk_totals()
    s = mock_data.generate_mock_crosswalk_summary()
    rows = mock_data.generate_mock_crosswalk()
    assert t["distinct_spans"] == s["distinct_spans_exposed"] == 10085
    assert t["distinct_spans"] <= s["total_spans"]
    assert t["intersection_count"] == s["total_intersections"] == sum(r["intersection_count"] for r in rows)
    assert sum(r["distinct_spans"] for r in rows) > s["total_spans"]  # proves summing is wrong


def test_mock_wildfire_true_distinct():
    t = mock_data.generate_mock_crosswalk_totals("wildfire")
    assert t["distinct_spans"] == 7624
    rows = [r for r in mock_data.generate_mock_crosswalk() if r["hazard_type"] == "wildfire"]
    assert sum(r["distinct_spans"] for r in rows) == 7908  # the reported wrong value
    for r in rows:
        assert t["distinct_spans"] >= r["distinct_spans"]


def test_mock_unknown_type_is_zero():
    assert mock_data.generate_mock_crosswalk_totals("nope")["distinct_spans"] == 0


# ---------- route + UI wiring -------------------------------------------------


def test_router_exposes_totals_endpoint():
    src = _ROUTER.read_text(encoding="utf-8")
    assert '"/hazards/crosswalk/totals"' in src
    assert "get_crosswalk_totals" in src and "generate_mock_crosswalk_totals" in src


def test_tsx_does_not_sum_distinct_spans():
    src = _TSX.read_text(encoding="utf-8")
    assert not re.search(r"reduce\([^)]*\)\s*=>\s*s\s*\+\s*r\.distinct_spans", src)
    assert "r.distinct_spans, 0" not in src
    assert "/api/hazards/crosswalk/totals" in src


def test_tsx_em_dash_fallback_with_sr_note():
    src = _TSX.read_text(encoding="utf-8")
    assert '<span aria-hidden="true">\u2014</span>' in src
    assert "not additive" in src


def test_no_lumen_in_changed_files():
    for p in (_TSX, _ROUTER, pathlib.Path(catalog_sql.__file__), pathlib.Path(mock_data.__file__)):
        assert "lumen" not in p.read_text(encoding="utf-8").lower(), p



# ======================================================================
# Section: test_crosswalk_totals_dw166.py
# ======================================================================
"""BUG-DW-166 regression tests: crosswalk tfoot Spans honesty.

(1) Loading state must not render the 'unavailable' text; 'unavailable' only on error.
(2) Live-mode totals failure must not return mock values (503 -> em dash path).
Mock totals only when the whole app is in mock mode.
These tests fail on 30ceb9e.
"""
import pathlib
import re

import pytest
from fastapi import HTTPException

from resilience_scorecard.backend import router
from resilience_scorecard.backend.services import mock_data

_ROOT_dw166 = pathlib.Path(__file__).resolve().parent.parent
_TSX_dw166 = _ROOT_dw166 / (
    "apps/resilience-scorecard/src/resilience_scorecard/ui/components/hazards/"
    "hazard-crosswalk-table.tsx"
)
_ROUTER_dw166 = pathlib.Path(router.__file__)


class _Live:
    is_available = True

    def __init__(self, result=None, exc=None):
        self.result, self.exc = result, exc

    def get_crosswalk_totals(self, hazard_type=None):
        if self.exc:
            raise self.exc
        return self.result


class _Mock:
    is_available = False


# ---------- backend: no mock/live mix ----------------------------------------


def test_live_failure_raises_503_not_mock():
    with pytest.raises(HTTPException) as e:
        router.get_hazard_crosswalk_totals(csql=_Live(exc=RuntimeError("warehouse down")), hazard_type=None)
    assert e.value.status_code == 503


def test_live_none_raises_503_not_mock():
    with pytest.raises(HTTPException) as e:
        router.get_hazard_crosswalk_totals(csql=_Live(result=None), hazard_type="wildfire")
    assert e.value.status_code == 503


def test_live_success_returns_live_values():
    live = {"hazard_type": "flood", "intersection_count": 11, "distinct_spans": 7}
    assert router.get_hazard_crosswalk_totals(csql=_Live(result=live), hazard_type="flood") == live


def test_mock_mode_still_serves_mock():
    got = router.get_hazard_crosswalk_totals(csql=_Mock(), hazard_type="wildfire")
    assert got == mock_data.generate_mock_crosswalk_totals("wildfire")


def test_router_totals_body_has_no_mock_after_live_branch():
    src = _ROUTER_dw166.read_text(encoding="utf-8")
    body = src[src.index("def get_hazard_crosswalk_totals"):]
    body = body[: body.index("@router.")]
    # The mock call appears exactly once, in the not-available branch.
    assert body.count("generate_mock_crosswalk_totals(") == 1
    assert "status_code=503" in body


# ---------- UI: loading vs unavailable ---------------------------------------


def _tfoot_cell(src):
    i = src.index("BUG-DW-166: three honest states")
    return src[i: src.index("</td>", i)]


def test_tsx_reads_error_and_fetching_flags():
    src = _TSX_dw166.read_text(encoding="utf-8")
    assert "isError: totalsError" in src and "isFetching: totalsFetching" in src


def test_tsx_loading_branch_has_no_unavailable_text():
    cell = _tfoot_cell(_TSX_dw166.read_text(encoding="utf-8"))
    loading = cell[cell.index("Skeleton") - 200:]
    loading = loading[loading.index(") : ("):]
    assert "Loading distinct span total" in loading
    assert "unavailable" not in loading.lower()


def test_tsx_unavailable_only_when_error_or_settled():
    cell = _tfoot_cell(_TSX_dw166.read_text(encoding="utf-8"))
    m = re.search(r"\)\s*:\s*totalsError \|\| !totalsFetching \? \(", cell)
    assert m, "unavailable branch must be gated on error / settled"
    after = cell[m.end():]
    assert after.index("unavailable") < after.index("Loading distinct span total")


def test_tsx_cell_aria_busy_while_fetching():
    assert 'aria-busy={totalsFetching}' in _tfoot_cell(_TSX_dw166.read_text(encoding="utf-8"))


def test_no_lumen_in_changed_files_dw166():
    for p in (_TSX_dw166, _ROUTER_dw166):
        assert "lumen" not in p.read_text(encoding="utf-8").lower(), p



# ======================================================================
# Section: test_hsi_crosswalk_in_radius_p108.py
# ======================================================================
"""P108-APP-HSI-CROSSWALK-IN-RADIUS (BUG-QA-129 ruling, @data-planner P91).

proximity_band is a distance band that is orthogonal to the hazard radius. Impact and exposure
semantics come ONLY from is_within_radius = TRUE. The /hazards crosswalk used to count every
hazard_span_intersection row (live v3: total 173,323, direct_impact 1,502). In-radius it is
total 83,029 and direct_impact 600.

Known answer: the real SQL constants run on a SQLite fixture with rows both inside and outside
the radius in every band. The expected values are computed independently in Python.
Project: Lakelink Fiber - Provable Resilience Intelligence.
"""

import os
import random
import re
import sqlite3
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
APP = os.path.join(ROOT, "apps", "resilience-scorecard", "src")
if APP not in sys.path:
    sys.path.insert(0, APP)

from resilience_scorecard.backend.services import catalog_sql as cs  # noqa: E402
from resilience_scorecard.backend.services import mock_data as md  # noqa: E402

UI = os.path.join(APP, "resilience_scorecard", "ui")
TABLE_TSX = os.path.join(UI, "components", "hazards", "hazard-crosswalk-table.tsx")
MODELS_PY = os.path.join(APP, "resilience_scorecard", "backend", "models.py")

BANDS = ("direct_impact", "near_field", "buffer_zone")
TYPES = ("severe_weather", "earthquake", "flood", "wildfire", "dig_ticket")


def _rows(seed=7, n=600):
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        band = rnd.choice(BANDS)
        dist = {"direct_impact": rnd.uniform(0, 1), "near_field": rnd.uniform(1, 5),
                "buffer_zone": rnd.uniform(5, 900)}[band]
        out.append((rnd.choice(TYPES), band, f"SPAN-{rnd.randint(1, 120):05d}", dist,
                    rnd.randint(1, 500), rnd.random() < 0.45))
    return out


def _db(rows, spans=150):
    db = sqlite3.connect(":memory:")
    db.executescript(
        "CREATE TABLE hazard_span_intersection (hazard_type TEXT, proximity_band TEXT, span_id TEXT,"
        " distance_km REAL, affected_service_cnt INT, is_within_radius INT);"
        "CREATE TABLE physical_resource_span (span_id TEXT);"
    )
    db.executemany("INSERT INTO hazard_span_intersection VALUES (?,?,?,?,?,?)",
                   [(t, b, s, d, a, int(w)) for t, b, s, d, a, w in rows])
    db.executemany("INSERT INTO physical_resource_span VALUES (?)", [(f"SPAN-{i:05d}",) for i in range(spans)])
    db.row_factory = sqlite3.Row
    return db


def _run(db, sql, **params):
    return [dict(r) for r in db.execute(sql.replace("TRUE", "1"), params).fetchall()]


def _expected(rows, hazard_type=None):
    keep = [r for r in rows if r[5] and (hazard_type is None or r[0] == hazard_type)]
    agg = {}
    for t, b, s, _d, _a, _w in keep:
        k = agg.setdefault((t, b), [0, set()])
        k[0] += 1
        k[1].add(s)
    return keep, {k: (v[0], len(v[1])) for k, v in agg.items()}


# --- SQL text -----------------------------------------------------------------

def test_crosswalk_sql_constants_filter_in_radius():
    for sql in (cs._CROSSWALK_SQL, cs._CROSSWALK_SUMMARY_SQL):
        assert re.search(r"WHERE\s+is_within_radius\s*=\s*TRUE", sql), sql


class _Capture:
    is_available = True

    def __init__(self, ret=None):
        self.calls = []
        self.ret = ret if ret is not None else []

    def _execute(self, sql, row_limit=12000, params=None):
        self.calls.append((sql, params))
        return self.ret


def test_hazard_type_branch_filters_in_radius_and_binds_param():
    fake = _Capture()
    cs.CatalogSqlService.get_crosswalk(fake, hazard_type="flood")
    sql, params = fake.calls[0]
    assert re.search(r"is_within_radius\s*=\s*TRUE\s+AND\s+hazard_type\s*=\s*:hazard_type", sql)
    assert params == {"hazard_type": "flood"}


# --- SQLite known answer --------------------------------------------------------

@pytest.mark.parametrize("seed", [1, 7, 42])
def test_crosswalk_known_answer_excludes_outside_radius(seed):
    rows = _rows(seed)
    db = _db(rows)
    _, exp = _expected(rows)
    got = {(r["hazard_type"], r["proximity_band"]): (r["intersection_count"], r["distinct_spans"])
           for r in _run(db, cs._CROSSWALK_SQL)}
    assert got == exp
    # Negative check: the unfiltered total is strictly larger on this fixture.
    assert sum(v[0] for v in got.values()) < len(rows)


@pytest.mark.parametrize("htype", TYPES)
def test_crosswalk_hazard_type_branch_known_answer(htype):
    rows = _rows(3)
    db = _db(rows)
    _, exp = _expected(rows, htype)
    fake = _Capture()
    cs.CatalogSqlService.get_crosswalk(fake, hazard_type=htype)
    sql, params = fake.calls[0]
    got = {(r["hazard_type"], r["proximity_band"]): (r["intersection_count"], r["distinct_spans"])
           for r in _run(db, sql, **params)}
    assert got == exp


def test_summary_known_answer_and_band_sum():
    rows = _rows(11)
    db = _db(rows, spans=150)
    keep, _ = _expected(rows)
    r = _run(db, cs._CROSSWALK_SUMMARY_SQL)[0]
    assert r["total_intersections"] == len(keep)
    assert r["distinct_spans_exposed"] == len({k[2] for k in keep})
    assert r["total_spans"] == 150  # denominator is NOT radius-filtered
    for b in BANDS:
        assert r[f"{b}_count"] == sum(1 for k in keep if k[1] == b)
    assert r["direct_impact_count"] + r["near_field_count"] + r["buffer_zone_count"] == r["total_intersections"]


def test_get_crosswalk_summary_service_shape():
    row = {"total_intersections": 83029, "distinct_spans_exposed": 10085, "total_spans": 10092,
           "direct_impact_count": 600, "near_field_count": 3169, "buffer_zone_count": 79260, "hazard_types": 5}
    out = cs.CatalogSqlService.get_crosswalk_summary(_Capture([row]))
    assert out["exposure_pct"] == 99.9
    assert out["direct_impact_count"] == 600 and out["total_intersections"] == 83029


# --- Mock fallback mirrors in-radius live values ----------------------------------

def test_mock_summary_matches_bug_qa_129_expected_values():
    s = md.generate_mock_crosswalk_summary()
    assert s["total_intersections"] == 83029
    assert s["direct_impact_count"] == 600
    assert s["direct_impact_count"] + s["near_field_count"] + s["buffer_zone_count"] == s["total_intersections"]


def test_mock_rows_consistent_with_mock_summary():
    s = md.generate_mock_crosswalk_summary()
    rows = md.generate_mock_crosswalk()
    assert sum(r["intersection_count"] for r in rows) == s["total_intersections"]
    for b in BANDS:
        assert sum(r["intersection_count"] for r in rows if r["proximity_band"] == b) == s[f"{b}_count"]
    assert {r["hazard_type"] for r in rows} == set(TYPES)
    assert len({r["hazard_type"] for r in rows}) == s["hazard_types"]


# --- Copy ------------------------------------------------------------------------

def test_buffer_zone_band_label_is_ge_5_km():
    src = open(TABLE_TSX, encoding="utf-8").read()
    m = re.search(r"buffer_zone:\s*\"([^\"]*)\"", src)
    assert m and m.group(1) == "Buffer Zone (\u22655 km)"
    assert "radius km" not in src


def test_pydantic_descriptions_drop_radius_km_band():
    src = open(MODELS_PY, encoding="utf-8").read()
    assert "5-radius_km" not in src
    assert "buffer_zone (>=5 km)" in src
    assert "is_within_radius = TRUE" in src
