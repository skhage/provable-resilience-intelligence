# Lakelink Fiber — Provable Resilience Intelligence App

React/TypeScript + FastAPI Databricks App providing a resilience scorecard and
proactive action queue for enterprise network services.

## Architecture

```
Frontend (React + TypeScript)          Backend (FastAPI)
├─ / Scorecard Dashboard         ───▸  GET  /api/scores
│   └─ KPI header + service table       GET  /api/scores/summary
│                                       GET  /api/scores/risk-distribution
├─ /actions Action Queue          ───▸  GET  /api/actions
│   └─ Filter/sort + status buttons     PATCH /api/actions/{id}
│                                       GET  /api/actions/summary
└─ Health                         ───▸  GET  /api/health
     └─ Lakebase connectivity check
```

**State management:** Action queue state lives in Lakebase Postgres
(`proactive_actions` table) for durability across restarts.

**Data sources (3-tier fallback):**
- **Scorecard:** Live from Unity Catalog gold tables (8,000 services, $62.88M revenue at risk) via Statement Execution API. Falls back to mock if warehouse unavailable.
- **Action queue reads:** Lakebase `proactive_actions` (10,801 actions) → UC `proactive_action` → mock
- **Action queue writes:** Lakebase `proactive_actions` (status updates persist across restarts)

### Action Queue Scope (DEC-PRI-ACTION-QUEUE-SCOPE-20261209)

The live queue on `/actions` holds only the **10,801 SYNTHETIC seed actions** that were loaded into Lakebase `proactive_actions` on 2026-10-20. Its status counts are 2,684 pending, 6,181 completed and 1,936 dismissed, which add up to 10,801.

- UC `proactive_action` has **11,276** rows. The extra **475 DERIVED pending** rows were written to UC on 2026-10-24 and are **analytic-only**: they show up in dashboards, metric views and Genie answers that read UC, but they are **not** in the app queue and cannot be actioned there.
- The status names differ between stores. UC `cancelled` (1,936 SYNTHETIC) is the same set as the app's `dismissed`.
- These 475 rows are not inserted into Lakebase, because there is no write to the live demo store without a cutover window. The decision will be revisited at the v4 cutover (P81).
- Reconciliation: the Lakebase queue total (10,801) equals the UC SYNTHETIC count (10,801). UC total (11,276) = 10,801 + 475 DERIVED.

## Lakelink Fiber Brand

| Token | Value |
|-------|-------|
| Dark Teal | `#006272` |
| Platinum | `#E8E8E8` |
| Iron | `#4D4D4D` |
| Orange | `#F26522` |

## Project Structure

```
apps/resilience-scorecard/
├─ pyproject.toml              # Python dependencies
├─ app.yaml                    # Databricks App config
├─ README.md
└─ src/resilience_scorecard/
   ├─ backend/
   │  ├─ app.py                 # FastAPI entry point
   │  ├─ core.py                # Config, DI, app factory
   │  ├─ models.py              # Pydantic models
   │  ├─ router.py              # API routes
   │  └─ services/
   │     ├─ catalog_sql.py       # Unity Catalog SQL service (live data)
    │     ├─ lakebase.py          # Lakebase Postgres client (action state)
    │     └─ mock_data.py         # Mock data fallback
   └─ ui/
      ├─ routes/
      │  ├─ index.tsx            # Scorecard dashboard
      │  └─ actions.tsx          # Action queue
      ├─ components/
      │  ├─ dashboard/
      │  │  ├─ scorecard-header.tsx
      │  │  └─ service-table.tsx
      │  └─ actions/
      │     └─ action-queue-table.tsx
      └─ styles/
         └─ lakelink-theme.css   # Brand CSS variables
```

## API Endpoints

| Method | Path | operation_id | Description |
|--------|------|-------------|-------------|
| GET | `/api/health` | `getHealth` | Readiness + Lakebase status |
| GET | `/api/scores` | `listResilienceScores` | All service scores |
| GET | `/api/scores/summary` | `getResilienceSummary` | Aggregate KPIs |
| GET | `/api/scores/risk-distribution` | `getRiskDistribution` | Risk by category |
| GET | `/api/scores/{service_id}` | `getServiceScore` | Single service |
| GET | `/api/actions` | `listActions` | Action queue (Lakebase) |
| GET | `/api/actions/summary` | `getActionSummary` | Queue counts |
| GET | `/api/config/features` | `getFeatureFlags` | UI feature flags (`v4_kpis`) |
| GET | `/api/actions/mrc-protected` | `getMrcProtected` | MRC Protected KPI (v4 flag only; 404 when off, 503 when null/unavailable) |
| PATCH | `/api/actions/{action_id}` | `updateActionStatus` | Update status |
| GET | `/api/actions/{action_id}` | `getAction` | Single action |

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `RESILIENCE_SCORECARD_LAKEBASE_HOST` | `ep-summer-hill-...` | Lakebase Postgres host |
| `RESILIENCE_SCORECARD_LAKEBASE_ENDPOINT` | `projects/telco-...` | Lakebase endpoint path |
| `RESILIENCE_SCORECARD_CATALOG` | `cdm_tmforum` | Unity Catalog name |
| `RESILIENCE_SCORECARD_SCHEMA` | `provable_resilience_intelligence` | Schema with gold tables |
| `RESILIENCE_SCORECARD_WAREHOUSE_ID` | `9cd919d96b11bf1c` | SQL warehouse for live queries |
| `PRI_V4_KPIS` | `false` | Gates all V4-KPI-COPY-SPEC UI changes. Keep `false` until the @pm v4 cutover; off = v3 freeze UI |
| `PRI_BB_SRLG_COVERAGE` | `auto` | Backbone SRLG disclosure state (spec §2), used only when `PRI_V4_KPIS=true`. `auto` = `complete` only if `shared_risk_group` has backbone (BB-*/BBS-*) span rows, otherwise `partial`. Unknown/error = `partial`. `partial`/`complete` force the state |

### MRC Protected (v4, `PRI_V4_KPIS=true`)

Monthly recurring charge of distinct services with at least one completed proactive action. Each service is counted once.

Source: `mv_mrc_protected_v4_candidate` (MEASURE `MRC Protected USD`, deduplicated per `service_id`). Shown as the 5th Action Queue card after Completed, with a `/mo` unit; the scorecard Revenue at Risk card also gets `/mo` under the same flag. If the measure is null or the query fails, the card is hidden (never `$0`).

## Prerequisites

1. **SQL Warehouse:** A serverless SQL warehouse (default: Serverless Starter Warehouse). Must have access to `cdm_tmforum.provable_resilience_intelligence`.
2. **Lakebase Project:** `telco-provable-resilience-intelligence-project` with `proactive_actions` table.
3. **Gold Tables:** `resilience_score_snapshot`, `service_inventory`, `customer`, `geographic_site`, `proactive_action` — all populated by the data pipeline.

## Setup

```bash
# Initialize with apx
apx init --as-member=apps/resilience-scorecard
apx dev apply lakebase

# Start dev servers
apx dev start

# Deploy to Databricks Apps
apx build
databricks apps deploy resilience-scorecard
```

## Demo Walkthrough

See `demo-flow-guide.md` in the project root for the full 3-act demo structure. This app covers:

- **Scene 4 (App Action Queue):** Navigate to `/actions` — NOC manager reviews pending reroutes, dispatches, escalations. Filter by status/priority. Update action status (Lakebase write).
- **Scene 5 (Sales Genie):** Return to `/` — Sales AE views customer portfolio resilience scores sorted by risk. Identify false-diversity services where working/protect paths share SRLGs.

## Live Data Integration

The app uses the Databricks SDK Statement Execution API to query gold tables directly. On startup, `CatalogSqlService` runs a connectivity test — if the warehouse responds, all scorecard endpoints serve live data. The health endpoint at `/api/health` reports `data_source: "live"` or `"mock"`.

**Key metrics (live):**
- 8,000 monitored services across 1,200 enterprise customers
- Avg resilience score: 50.0 (calibrated: 0.40×diversity + 0.30×hazard + 0.30×telemetry)
- 1,614 critical / 4,657 high / 1,728 medium / 1 low
- $62.88M total monthly revenue at risk
- 10,801 proactive actions in the live queue (2,684 pending, 6,181 completed, 1,936 dismissed); UC also has 475 DERIVED analytic-only pending rows (see Action Queue Scope)

## Status

- [x] Live scorecard data from UC gold tables (P8-LIVE-DATA-SCORECARD)
- [x] Lakebase action state management
- [x] WCAG 2.1 AA accessibility (37 verified items)
- [x] Lakelink Fiber brand compliance (0 violations)
- [x] Responsive layout with mobile touch targets
- [x] Seed Lakebase action queue from UC SYNTHETIC rows (10,801). DERIVED rows are out of scope by decision (DEC-PRI-ACTION-QUEUE-SCOPE-20261209)
- [ ] Tag deployed app with `telco_project: provable_resilience_intelligence`
- [ ] Geospatial map view for at-risk spans (future)
