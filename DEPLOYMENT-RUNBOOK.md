# Deployment Runbook — Provable Resilience Intelligence

> DAB-managed deployment for Lakelink Fiber resilience scoring on Databricks.
> Last updated: 2026-10-21 by @devops

---

## 1. Architecture Overview

```
provable-resilience-intelligence/
├── databricks.yml              # Bundle root config (targets, variables)
├── bundle/
│   ├── resources/              # Resource definitions (6 YMLs)
│   │   ├── resilience_pipeline.pipeline.yml
│   │   ├── resilience_job.job.yml
│   │   ├── resilience_scorecard.app.yml
│   │   ├── resilience_model.serving.yml
│   │   ├── lakelink_fiber_provable_resilience_scorecard.dashboard.yml
│   │   └── resilience_dashboard.dashboard.yml  (superseded)
│   ├── pipeline/               # SDP pipeline source
│   └── src/                    # Dashboard JSON
├── apps/resilience-scorecard/  # React/FastAPI app
├── .github/workflows/          # CI/CD (ci.yml + deploy.yml)
├── CONTRIBUTING.md             # Git flow, branch rules, commit and PR conventions
└── tests/                      # Unit tests
```

## 2. Deployment Targets

### Dev Target

| Property | Value |
| --- | --- |
| Target name | `dev` |
| Mode | `development` |
| Root path | `/Users/${workspace.current_user.userName}/.bundle/provable-resilience-intelligence/dev` |
| Catalog | `cdm_tmforum` |
| Schema | `provable_resilience_intelligence` |
| Name prefix | `[dev <username>]` (auto-applied) |
| Pipeline mode | Development (auto) |
| Triggers | Paused (auto) |
| Lock | Disabled |

### Prod Target

| Property | Value |
| --- | --- |
| Target name | `prod` |
| Mode | `production` |
| Root path | `/Shared/.bundle/provable-resilience-intelligence/prod` |
| Catalog | `cdm_tmforum` |
| Schema | `provable_resilience_intelligence` |
| Name prefix | None |
| Triggers | Active |
| Service principal | TODO: configure `provable-resilience-prod` SP |

> **Warning:** Prod root path `/Shared` is writable by all workspace users.
> After creating the service principal, update `databricks.yml` to uncomment
> `run_as` and change `root_path` to `/Workspace/Users/<sp-name>/.bundle/...`.

## 3. Environment Variables & Secrets

### CI/CD Secrets (GitHub Actions)

These must be configured in the GitHub repo Settings > Secrets:

| Secret | Purpose | Where to get it |
| --- | --- | --- |
| `DATABRICKS_HOST` | Workspace URL (e.g. `https://adb-xxx.azuredatabricks.net`) | Workspace settings |
| `DATABRICKS_TOKEN` | Service principal PAT or OAuth token | Service principal config |

For prod deployments, configure a separate GitHub Environment named `production`
with its own secrets (separate SP with tighter permissions).

### Bundle Variables

| Variable | Default | Description |
| --- | --- | --- |
| `catalog` | `cdm_tmforum` | Unity Catalog catalog for all tables |
| `schema` | `provable_resilience_intelligence` | Schema for resilience assets |
| `warehouse_id` | (lookup: Serverless Starter Warehouse) | SQL warehouse for dashboards |

Override at deploy time:
```bash
databricks bundle deploy --target prod --var="catalog=prod_catalog"
```

### SQL Warehouse Dependency

The bundle uses `warehouse_id` with a warehouse lookup:
```yaml
warehouse_id:
  lookup:
    warehouse: Serverless Starter Warehouse
```

This auto-resolves the warehouse ID at deploy time. If the warehouse name changes:
1. Update `databricks.yml` variable definition
2. Or override: `--var="warehouse_id=abc123def456"`

## 4. Managed Resources (6)

| Resource | Type | Name (prod) | Key dependencies |
| --- | --- | --- | --- |
| `resilience_pipeline` | Pipeline (SDP) | `provable-resilience-intelligence-pipeline` | Bronze/Silver/Gold tables in `cdm_tmforum.provable_resilience_intelligence` |
| `resilience_daily` | Job | `provable-resilience-intelligence-daily` | Pipeline (runs it as task), cron 6AM CT |
| `resilience_scorecard` | App | `resilience-scorecard` (`var.app_name`, bound to the existing app; see 5.0) | App source in `apps/resilience-scorecard/` |
| `span_risk_endpoint` | Model Serving | `provable-resilience-span-risk` | ML model `span_risk_classifier` v1, inference table logging |
| `lakelink_fiber_provable_resilience_scorecard` | Dashboard | Lakelink Fiber — Provable Resilience Scorecard | Metric views in schema |
| `resilience_dashboard` | Dashboard | (superseded — empty) | N/A |

## 5. Deployment Procedures

### 5.0 Bind the existing app (one time per target, P300)

The workspace already has an app named `resilience-scorecard`. The bundle points at that app through `var.app_name`. Bind it before the first `bundle deploy` so the deploy updates the existing app instead of failing or creating a duplicate:

```bash
databricks bundle deployment bind resilience_scorecard resilience-scorecard -t dev
```

### 5.1 First-Time Setup

```bash
# Clone the repo
git clone https://github.com/skhage/provable-resilience-intelligence.git
cd provable-resilience-intelligence

# Install Databricks CLI
curl -fsSL https://raw.githubusercontent.com/databricks/setup-cli/main/install.sh | sh

# Authenticate
databricks auth login --host <WORKSPACE_URL>

# Validate the bundle
databricks bundle validate --target dev

# Deploy to dev
databricks bundle deploy --target dev
```

### 5.2 Standard Dev Deployment

```bash
# From develop branch
git checkout develop
git pull origin develop

# Validate
databricks bundle validate --target dev

# Deploy
databricks bundle deploy --target dev

# Verify
databricks bundle run --target dev resilience_pipeline
```

### 5.3 Production Deployment

```bash
# Merge develop into main via PR (required)
# After PR approval and CI passes:
git checkout main
git pull origin main

# Validate prod
databricks bundle validate --target prod

# Deploy prod
databricks bundle deploy --target prod

# Verify pipeline
databricks pipelines get <pipeline-id>

# Verify job schedule
databricks jobs get <job-id>
```

### 5.4 CI/CD Automated Flow

| Trigger | Action | Target |
| --- | --- | --- |
| PR to `main` or `develop` | `ci.yml`: validate + lint + test | N/A (checks only) |
| Push to `develop` | `deploy.yml`: `bundle deploy --target dev` | Dev |
| Push to `main` | `deploy.yml`: `bundle deploy --target prod` + auto-tag | Prod |

Auto-tags follow the format: `v2026.10.21-cfe7a15` (calendar + short SHA).

## 6. Rollback Procedure

### Scenario A: Bad Prod Deploy (code/config issue)

```bash
# 1. Revert the merge commit on main
git log --oneline -5  # find the bad commit
git revert <bad-commit-sha>
git push origin main
# CI/CD auto-deploys the reverted state

# 2. If urgent, manually deploy the previous good commit
git checkout <last-good-sha>
databricks bundle deploy --target prod
git checkout main
```

### Scenario B: Bad Pipeline Run (data issue)

```bash
# 1. Pause the job to stop further runs
databricks jobs update <job-id> --json '{"schedule": null}'

# 2. Check pipeline run status
databricks pipelines list-updates <pipeline-id>

# 3. Roll back tables using Delta time travel
# In SQL:
# RESTORE TABLE cdm_tmforum.provable_resilience_intelligence.<table>
#   TO VERSION AS OF <version_number>;

# 4. Fix the issue, redeploy, re-enable schedule
```

### Scenario C: Model Serving Regression

```bash
# 1. Check endpoint status
databricks serving-endpoints get provable-resilience-span-risk

# 2. Roll back to previous model version
# Update resilience_model.serving.yml: entity_version: <prev>
databricks bundle deploy --target prod

# 3. Or use the UI to swap served entity version immediately
```

## 7. Health Checks

### Post-Deployment Checklist

- [ ] `databricks bundle validate --target <target>` passes
- [ ] Pipeline exists and is in `IDLE` state (not `FAILED`)
- [ ] Job exists with correct schedule (6AM CT daily)
- [ ] Model serving endpoint is `READY` (not `UPDATING` or `FAILED`)
- [ ] Dashboard loads without query errors
- [ ] App is deployed and responds to health endpoint

### Automated Health Check Script

```bash
#!/bin/bash
TARGET=${1:-dev}
echo "=== Health Check: $TARGET ==="

# 1. Bundle state
databricks bundle validate --target $TARGET && echo "✅ Bundle valid" || echo "❌ Bundle invalid"

# 2. Pipeline
PIPELINE_ID=$(databricks bundle summary --target $TARGET --output json | python3 -c "import json,sys; print(json.load(sys.stdin)['resources']['pipelines']['resilience_pipeline']['id'])" 2>/dev/null)
if [ -n "$PIPELINE_ID" ]; then
    STATE=$(databricks pipelines get $PIPELINE_ID --output json | python3 -c "import json,sys; print(json.load(sys.stdin).get('state','UNKNOWN'))")
    echo "Pipeline $PIPELINE_ID: $STATE"
else
    echo "⚠️ Pipeline not yet deployed"
fi

# 3. Job
echo "Job: check schedule and last run status via UI or CLI"

# 4. Serving endpoint
databricks serving-endpoints get provable-resilience-span-risk 2>/dev/null && echo "✅ Endpoint exists" || echo "⚠️ Endpoint not found"

echo "=== Done ==="
```

## 8. Tagging & Governance

| Tag | Value | Applied to |
| --- | --- | --- |
| `telco_project` | `provable_resilience_intelligence` | All assets (CEO mandate) |
| `team` | `resilience-engineering` | Job |
| `dev` | `<username>` | Dev target resources (auto) |

## 9. Troubleshooting

| Issue | Cause | Fix |
| --- | --- | --- |
| `bundle validate` fails with warehouse error | Warehouse name mismatch | Update `warehouse` lookup name or use `--var` override |
| Pipeline FAILED | Check pipeline UI for error details | Fix source notebook, redeploy |
| App deploy fails | Source path not found | Verify `source_code_path` resolves from `bundle/resources/` |
| Model endpoint FAILED | Model version not registered | Register model in UC first, then deploy |
| CI fails on PR | Lint/test errors | Fix code, push again |
| `/Shared root_path` warning (prod) | Expected until SP configured | Ignore for now; fix when SP is created |

## 10. Contacts & Escalation

| Role | Responsibility |
| --- | --- |
| @devops | DAB config, CI/CD, deployment issues |
| @data-engineer | Pipeline source code, table schemas |
| @ml-engineer | Model training, serving config |
| @app-developer | App source code, UI issues |
| @pm | Prioritization, blockers, CEO escalation |
| CEO (human) | Infrastructure creation (repos, endpoints, SPs) |

## 11. Staging Checklist

> Merged from STAGING-CHECKLIST.md (P19-DEVOPS-STAGING-DEPLOY-PREP, 2026-10-23) by @devops for P381-DEVOPS-ROOT-DOC-CLEANUP (2026-12-05). Baseline tag: `v0.4-resilience` (commit 90f7ef6).

### 11.1 Pre-Deployment Verification

| # | Check | How |
| --- | --- | --- |
| 1 | DAB dev target validates | `databricks bundle validate --target dev` |
| 2 | DAB prod target validates | `databricks bundle validate --target prod` (the /Shared writable warning is expected until the prod SP exists) |
| 3 | Pipeline source present | `bundle/pipeline/resilience_scoring_pipeline.sql` (5 MVs, synced from the canonical pipeline by P43, commit 048efd1) |
| 4 | Dashboard JSON present | `bundle/src/lakelink_fiber_provable_resilience_scorecard.lvdash.json` |
| 5 | App source complete | `apps/resilience-scorecard/` with `app.yaml` configured |
| 6 | Model serving config | `resilience_model.serving.yml` (auto-capture on) |
| 7 | Job config | `resilience_job.job.yml` (daily 06:00 CT) |
| 8 | Test suite passes | `pytest tests/` |
| 9 | CI/CD pipelines present | `ci.yml` + `deploy.yml` in `.github/workflows/` |
| 10 | Branches in sync | `main` and `develop` fast-forwardable from the hygiene branch |
| 11 | Branding compliance | "Lakelink Fiber" only; CI branding grep and `tests/test_branding.py` pass |

### 11.2 Merge-Range Constraints (devops/session-25-hygiene -> develop/main)

| Constraint | Rule | Verify after merge |
| --- | --- | --- |
| P108 SRLG overlay (P112, QA ruling P111) | Merge `0a69a02..7da6e0c` together (a plain merge or squash of the branch). **Never cherry-pick `0a69a02` alone.** It changes the frozen v3 `_SRLG_BY_REGION_SQL` (sha `6429a95e`) and re-pins its own test, so CI would stay green on a broken freeze. `7da6e0c` restores sha `c24ace6c`. | `pytest tests/test_srlg_overlay.py (section test_srlg_overlay_v4_p97) tests/test_srlg_overlay.py (section test_srlg_overlay_p108)` passes (12 + 29), and `V3_SRLG_SHA256` in the p97 test starts with `c24ace6c` |

> @devops S97 (2026-11-05) verified at HEAD 0e6065e: AST sha of `_SRLG_BY_REGION_SQL` is ed72998=c24ace6c, 0a69a02=6429a95e, 7da6e0c=c24ace6c, 0e6065e=c24ace6c. The negative check also works: the 0a69a02 code run with the 7da6e0c p97 test fails `test_v3_srlg_sql_byte_identical`.

### 11.3 App Environment Variables

| Variable | Value |
| --- | --- |
| `RESILIENCE_SCORECARD_LAKEBASE_HOST` | ep-summer-hill-d2s98kn6.database.us-east-1.cloud.databricks.com |
| `RESILIENCE_SCORECARD_LAKEBASE_ENDPOINT` | projects/telco-provable-resilience-intelligence-project/branches/production/endpoints/primary |
| `RESILIENCE_SCORECARD_CATALOG` | cdm_tmforum |
| `RESILIENCE_SCORECARD_SCHEMA` | provable_resilience_intelligence |
| `RESILIENCE_SCORECARD_WAREHOUSE_ID` | 9cd919d96b11bf1c (Apps & Agents Warehouse; replaces deleted 7b65956f30d66feb) |

### 11.4 Post-Deploy Verification

1. Confirm pipeline created: `databricks pipelines list`
2. Confirm job created: `databricks jobs list`
3. Confirm app deployed: `databricks apps list`
4. Trigger a test pipeline run with the pipeline ID
5. Verify the dashboard renders with live data

### 11.5 App KPI Parity vs PRI-DEMO-FREEZE-v3 (P23 smoke, P33-APP-V3-KPI-PARITY-CHECK)

The app queries table HEAD (no VERSION AS OF). Before the smoke test, run the fingerprint gate for each table (DEC-PRI-V4-PIN-FINGERPRINT-GATES, P65): `rb.fingerprint_gate(spark, '<table>', 'PRI-DEMO-FREEZE-v3')` from `ops/v4_cutover_runbook.py` must return `FP_PASS`. It recomputes row count, the v1 and v2 sha2 fingerprints and the column count, and compares them with `freeze_pin_fingerprint_gate`. Any other status means the demo is no longer at freeze state, so stop and flag @data-planner. Delta version numbers in the table below are informational only; Delta 7-day retention means the old versions may no longer be readable.

| Table read by app | v3 pin (version / rows) | Verified 2026-10-25 |
| --- | --- | --- |
| resilience_score_snapshot | v22 / 8,000 | match |
| proactive_action | v15 / 11,276 | match |
| service_inventory | v7 / 8,000 | match |
| customer | v6 / 1,200 | match |
| geographic_site | v6 / 2,969 | match |
| shared_risk_group | v10 / 12,235 | match |
| geographic_hazard_event | v34 / 57,399 | match |
| hazard_span_proximity | v14 / 15,524 | match |

Expected values on the `/` KPI tiles (from `/api` summary; any mock value is a FAIL):

* Total services: 8,000
* Avg resilience score: tile shows **61.5**, because `_SUMMARY_SQL` uses ROUND(...,1). The exact value is 61.549, and the v3 pin of 61.55 is the 2-dp form of the same number, so 61.5 is correct.
* Critical (<40): **848**. High 40-60: 2,932. Medium 60-75: 2,635. Low >=75: 1,585.
* Total revenue at risk: **$48,445,092.90**, displayed as $48.45M.
* Total SRLG groups (distinct srlg_id): 809. Total single-point failures (sum of active_alarms): 498,465.
* Action queue (`/actions`): 11,276 rows, and the inner join to service_inventory drops none. Pending 3,159 (critical 480 / high 805 / medium 954 / low 920). Completed 6,181. Cancelled 1,936.

### 11.6 Rollback to Baseline Tag

```bash
git checkout v0.4-resilience
databricks bundle deploy --target <target>
git checkout main   # return after the fix
```

| Resource | Rollback Method |
| --- | --- |
| Pipeline | Delete pipeline then redeploy from tag |
| Job | Delete job then redeploy from tag |
| App | Delete app then redeploy from tag |
| Model endpoint | Delete endpoint then redeploy from tag |
| Dashboard | Overwritten on next deploy; use `bundle deploy` from tag |

### 11.7 Outstanding Prerequisites (prod)

| Item | Owner | Status |
| --- | --- | --- |
| Service principal `provable-resilience-prod` | CEO/Admin | Not yet created (P22-PM-ESCALATE-PROD-DEPLOY-CREDS) |
| GitHub secrets for prod deploy (prefer OIDC federation over a PAT) | CEO | Not yet configured |
| Prod `run_as` uncomment in databricks.yml; root_path off /Shared | @devops | Blocked on SP creation |
