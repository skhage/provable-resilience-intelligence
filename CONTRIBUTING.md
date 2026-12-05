# Contributing — Provable Resilience Intelligence

## Branch Strategy (GitFlow-lite)

### Protected Branches

| Branch | Protection | Merge From |
|--------|-----------|------------|
| `main` | Requires PR + 1 approval, no force-push | `develop` (release) or `hotfix/*` |
| `develop` | Requires PR, no force-push | `feature/*` |

### Working Branches

| Pattern | Purpose | Base | Merges Into |
|---------|---------|------|-------------|
| `feature/<task-code>-<slug>` | New capability | `develop` | `develop` |
| `hotfix/<task-code>-<slug>` | Urgent production fix | `main` | `main` + `develop` |
| `data/<task-code>-<slug>` | Synthetic data or schema changes | `develop` | `develop` |

### Deploy Targets and Merge Style

| Branch | Merge via | Deploy target |
|--------|-----------|---------------|
| `main` | PR + 1 approval + passing CI, squash merge (or fast-forward of a reviewed hygiene branch) | `prod` |
| `develop` | PR + passing CI, merge commit | `dev` |
| `feature/*`, `fix/*`, `data/*`, `hotfix/*` | PR into the base shown above | none |

A recorded CEO approval in the Lakebase `decisions` table (e.g. `DEC-PRI-MAIN-FF-269506F-APPROVED`) counts as the 1 approval for a specific commit only; a new head needs a new approval.

### Naming Convention

Branch names MUST include the Lakebase task code:
```
feature/P1-SYNTH-GEO-SITE-geographic-sites
hotfix/P2-GOLD-RESILIENCE-SCORE-null-fix
data/P1-SYNTH-CONDUIT-conduit-generator
```

## Commit Messages

Use Conventional Commits:
```
feat(P1-SYNTH-GEO-SITE): add geographic_site synthetic generator
fix(P2-GOLD-RESILIENCE-SCORE): handle null SRLG scores
chore(P0-BUNDLE-INIT): initialize DAB config
docs(README): update deployment instructions
```

Older history may use the `[TASK-CODE] description` form; new commits use Conventional Commits with the task code as the scope.

## Agent Workflow

1. Agent picks a task from the Lakebase task board and marks it `in_progress`
2. Creates a branch from `develop` named with the task code (see above)
3. Commits with a Conventional Commit message that carries the task code
4. Opens a PR into `develop`; CI runs `bundle validate`, lint and tests
5. @qa reviews, @devops merges
6. Agent marks the task `completed` in Lakebase

## CI/CD Pipeline

* **On PR to develop:** `bundle validate --target dev` + Python lint + unit tests + branding grep
* **On merge to develop:** `bundle deploy --target dev`
* **On merge to main:** `bundle deploy --target prod`, then a calendar auto-tag `vYYYY.MM.DD-<sha7>`

## Tags

* Release tags follow semver and are created manually: `v0.1.0`, `v0.4-resilience`, etc.
* `deploy.yml` adds calendar tags `vYYYY.MM.DD-<sha7>` on each prod deploy for traceability.
* Milestone tags match project phases: `phase-0`, `phase-1`, etc.

## PR Checklist

- [ ] Task code referenced in branch name and PR title
- [ ] `databricks bundle validate --target dev` passes
- [ ] No `Lumen` or `Lumen Technologies` in any produced asset (use `Lakelink Fiber`)
- [ ] All tables/columns have COMMENT ON descriptions
- [ ] Tests pass (`pytest tests/`)
- [ ] Lakebase task status updated

## DAB Deployment

```bash
# Always validate first
cd bundle && databricks bundle validate --target dev

# Deploy to dev for testing
databricks bundle deploy --target dev

# Only @devops deploys to prod after PR merge to main
databricks bundle deploy --target prod
```

## Tagging Mandate

All assets MUST be tagged: `telco_project: provable_resilience_intelligence`
