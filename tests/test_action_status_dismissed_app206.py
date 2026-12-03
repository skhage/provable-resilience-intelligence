"""BUG-APP-206: /api/actions returned HTTP 500 on live data.

1,936 Lakebase proactive_actions rows have status='dismissed', which was not in ActionStatus,
so response_model=list[ProactiveActionOut] validation failed for the whole list.
Fix: 'dismissed' is a readable legacy status; writes still reject it (BUG-DW-030 guard).

Project: Lakelink Fiber - Provable Resilience Intelligence
"""

import os
import sys
from datetime import datetime, timezone

import pytest
from pydantic import TypeAdapter, ValidationError

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
APP_SRC = os.path.join(REPO, "apps", "resilience-scorecard", "src")
UI = os.path.join(APP_SRC, "resilience_scorecard", "ui")
if APP_SRC not in sys.path:
    sys.path.insert(0, APP_SRC)

from resilience_scorecard.backend.models import (  # noqa: E402
    ActionQueueSummaryOut,
    ActionStatus,
    ActionStatusUpdate,
    ProactiveActionOut,
)
from resilience_scorecard.backend.services.mock_data import (  # noqa: E402
    generate_mock_action_summary,
)


def _row(status: str, i: int = 1) -> dict:
    now = datetime(2026, 11, 30, tzinfo=timezone.utc)
    return {
        "action_id": f"ACT-{i:05d}",
        "action_type": "dispatch_crew",
        "service_id": f"SVC-{i:05d}",
        "service_name": f"Service {i}",
        "risk_trigger": "hazard proximity",
        "priority": "high",
        "status": status,
        "assigned_to": None,
        "description": "test row",
        "resolution_notes": None,
        "created_at": now,
        "updated_at": now,
    }


def _read(rel: str) -> str:
    with open(os.path.join(UI, rel), encoding="utf-8") as f:
        return f.read()


# ---------- backend: read path ----------

def test_dismissed_is_a_status_value():
    assert ActionStatus("dismissed") is ActionStatus.DISMISSED


@pytest.mark.parametrize("status", ["pending", "in_progress", "completed", "cancelled", "dismissed"])
def test_proactive_action_out_accepts_every_live_status(status):
    assert ProactiveActionOut(**_row(status)).status.value == status


def test_list_response_validates_with_mixed_live_statuses():
    """Same validation FastAPI runs for response_model=list[ProactiveActionOut]."""
    rows = [_row(s, i) for i, s in enumerate(["completed", "pending", "dismissed", "dismissed"])]
    out = TypeAdapter(list[ProactiveActionOut]).validate_python(rows)
    assert [a.status.value for a in out].count("dismissed") == 2


def test_router_list_actions_returns_lakebase_dismissed_rows():
    from resilience_scorecard.backend import router as r

    class FakeLb:
        is_connected = True

        def list_actions(self, status_filter=None, priority_filter=None):
            rows = [_row("dismissed", 1), _row("pending", 2)]
            return [x for x in rows if not status_filter or x["status"] == status_filter]

    class NoCsql:
        is_available = False

    out = r.list_actions(lb=FakeLb(), csql=NoCsql(), status_filter="dismissed", priority_filter=None)
    TypeAdapter(list[ProactiveActionOut]).validate_python(out)
    assert [a["status"] for a in out] == ["dismissed"]


# ---------- backend: write path stays strict ----------

def test_status_update_still_rejects_dismissed():
    with pytest.raises(ValidationError):
        ActionStatusUpdate(status="dismissed")


def test_status_update_accepts_cancelled():
    assert ActionStatusUpdate(status="cancelled").status is ActionStatus.CANCELLED


# ---------- backend: summary ----------

def test_summary_model_has_dismissed_count_with_default():
    base = dict(total_actions=3, pending_count=1, in_progress_count=0, completed_count=1,
                cancelled_count=0, critical_pending=0)
    assert ActionQueueSummaryOut(**base).dismissed_count == 0
    assert ActionQueueSummaryOut(**base, dismissed_count=1).dismissed_count == 1


def test_mock_summary_counts_dismissed():
    s = generate_mock_action_summary([{"status": "dismissed", "priority": "high"}])
    assert s["dismissed_count"] == 1 and s["total_actions"] == 1


def test_lakebase_and_uc_summaries_count_dismissed():
    svc = os.path.join(APP_SRC, "resilience_scorecard", "backend", "services")
    for name in ("lakebase.py", "catalog_sql.py"):
        with open(os.path.join(svc, name), encoding="utf-8") as f:
            src = f.read()
        assert "status = 'dismissed'" in src and "dismissed_count" in src, name


# ---------- UI ----------

def test_ui_status_label_and_filter_words():
    assert 'dismissed: "Dismissed"' in _read("lib/action-queue-copy.ts")
    assert 'dismissed: "dismissed"' in _read("lib/action-queue-focus.ts")


def test_ui_filter_tab_and_type_include_dismissed():
    assert '"cancelled", "dismissed"].map' in _read("components/actions/action-queue-table.tsx")
    assert '| "cancelled" | "dismissed";' in _read("lib/api.ts")


def test_ui_dismissed_badge_matches_cancelled_treatment():
    """BUG-DW-206 superseded the shared look: cancelled keeps platinum; dismissed is covered in test_dismissed_status_ui_dw206."""
    css = _read("styles/lakelink-theme.css")
    rule = "{ background: var(--lf-platinum); color: var(--lf-iron); border-color: var(--lf-platinum-shade); }"
    assert f".badge.cancelled {rule}" in css
    assert ".badge.dismissed {" in css


def test_no_row_action_buttons_for_dismissed():
    """Dismissed is terminal: only pending/in_progress rows render Start/Complete."""
    tsx = _read("components/actions/action-queue-table.tsx")
    assert 'a.status === "dismissed"' not in tsx
