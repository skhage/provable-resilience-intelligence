"""BUG-DW-206: binding @designer spec for the legacy read-only 'dismissed' action status.

Ships with BUG-APP-206 (1,936 live Lakebase proactive_actions rows are 'dismissed').
Covers: label, filter word, filter chip, badge class + contrast, forced colors,
summary reconciliation (status counts sum to total_actions), read-only transition,
header comment, and brand guard.

Project: Lakelink Fiber - Provable Resilience Intelligence
"""

import os
import re
import sys

import pytest
from pydantic import ValidationError

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
APP_SRC = os.path.join(REPO, "apps", "resilience-scorecard", "src")
PKG = os.path.join(APP_SRC, "resilience_scorecard")
UI = os.path.join(PKG, "ui")
if APP_SRC not in sys.path:
    sys.path.insert(0, APP_SRC)

from resilience_scorecard.backend.models import (  # noqa: E402
    ActionQueueSummaryOut,
    ActionStatus,
    ActionStatusUpdate,
)
from resilience_scorecard.backend.services.mock_data import (  # noqa: E402
    generate_mock_action_summary,
)

STATUS_COUNT_FIELDS = (
    "pending_count", "in_progress_count", "completed_count", "cancelled_count", "dismissed_count",
)


def _read(path: str) -> str:
    with open(os.path.join(PKG, path), encoding="utf-8") as f:
        return f.read()


def _ui(rel: str) -> str:
    return _read(os.path.join("ui", rel))


# ---------- WCAG contrast helpers ----------

def _lum(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    chans = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in chans]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast(a: str, b: str) -> float:
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _token(css: str, name: str) -> str:
    m = re.search(rf"--{name}:\s*(#[0-9A-Fa-f]{{6}})", css)
    assert m, name
    return m.group(1)


def _base_rule(css: str, selector: str) -> str:
    """First (non-media) rule body for selector."""
    m = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", css)
    assert m, selector
    return m.group(1)


def test_contrast_helper_known_answers():
    assert _contrast("#000000", "#FFFFFF") == pytest.approx(21.0, abs=0.01)
    assert _contrast("#777777", "#FFFFFF") == pytest.approx(4.48, abs=0.01)


# ---------- (1)-(4) label, filter word, chip, type ----------

def test_api_status_type_includes_dismissed():
    assert '| "cancelled" | "dismissed";' in _ui("lib/api.ts")


def test_status_label_is_explicit():
    assert 'dismissed: "Dismissed"' in _ui("lib/action-queue-copy.ts")


def test_filter_word_for_result_line():
    assert 'dismissed: "dismissed"' in _ui("lib/action-queue-focus.ts")


def test_filter_chip_after_cancelled_with_shared_button_markup():
    tsx = _ui("components/actions/action-queue-table.tsx")
    assert '[undefined, "pending", "in_progress", "completed", "cancelled", "dismissed"].map' in tsx
    # one chip template for every status => same 44px target and focus ring as the others
    assert tsx.count('aria-label="Status filters"') == 1


# ---------- (5) badge ----------

def test_dismissed_badge_rule_is_spec_exact():
    css = _ui("styles/lakelink-theme.css")
    assert ".badge.dismissed { background: #FFFFFF; color: var(--lf-iron); border: 1px dashed var(--lf-iron); }" in css


def test_dismissed_badge_differs_from_cancelled():
    css = _ui("styles/lakelink-theme.css")
    dismissed = _base_rule(css, ".badge.dismissed")
    cancelled = _base_rule(css, ".badge.cancelled")
    assert dismissed != cancelled
    assert "dashed" in dismissed and "dashed" not in cancelled
    assert "--lf-platinum" not in dismissed  # no platinum fill


def test_dismissed_badge_contrast_text_and_outline():
    css = _ui("styles/lakelink-theme.css")
    iron = _token(css, "lf-iron")
    platinum = _token(css, "lf-platinum")
    # text: iron on the badge's own white fill (WCAG 1.4.3)
    assert _contrast(iron, "#FFFFFF") >= 4.5
    # outline: dashed iron vs both zebra row colours (WCAG 1.4.11)
    assert _contrast(iron, "#FFFFFF") >= 3.0
    assert _contrast(iron, platinum) >= 3.0


def test_dismissed_badge_keeps_dashed_outline_in_forced_colors():
    css = _ui("styles/lakelink-theme.css")
    fc = css[css.index("@media (forced-colors: active)"):]
    assert ".badge.dismissed { border-color: CanvasText; border-style: dashed; border-width: 1px; }" in fc


def test_no_new_hues_in_dismissed_rule():
    rule = _base_rule(_ui("styles/lakelink-theme.css"), ".badge.dismissed")
    hexes = {h.upper() for h in re.findall(r"#[0-9A-Fa-f]{6}", rule)}
    assert hexes <= {"#FFFFFF"}


# ---------- (6) summary reconciliation ----------

def test_ui_summary_type_has_all_status_counts():
    api = _ui("lib/api.ts")
    block = api[api.index("export type ActionQueueSummary"):]
    block = block[:block.index("};")]
    for f in ("total_actions",) + STATUS_COUNT_FIELDS:
        assert f"{f}: number;" in block, f


def test_backend_summary_model_has_dismissed_count():
    assert "dismissed_count" in ActionQueueSummaryOut.model_fields


@pytest.mark.parametrize("path", ["backend/services/lakebase.py", "backend/services/catalog_sql.py"])
def test_live_summary_queries_count_dismissed(path):
    assert "dismissed_count" in _read(path)


def test_mock_summary_status_counts_sum_to_total():
    statuses = ["pending"] * 3 + ["in_progress"] * 2 + ["completed"] * 4 + ["cancelled"] + ["dismissed"] * 5
    s = generate_mock_action_summary([{"status": st, "priority": "high"} for st in statuses])
    assert s["dismissed_count"] == 5
    assert sum(s[f] for f in STATUS_COUNT_FIELDS) == s["total_actions"] == 15
    ActionQueueSummaryOut(**s)  # validates against the API model


def test_live_snapshot_reconciliation_known_answer():
    """Live /api/actions/summary 2026-12-03: 2,684 pending + 6,181 completed + 1,936 dismissed = 10,801 total."""
    s = ActionQueueSummaryOut(
        total_actions=10801, pending_count=2684, in_progress_count=0, completed_count=6181,
        cancelled_count=0, dismissed_count=1936, critical_pending=244,
    )
    assert sum(getattr(s, f) for f in STATUS_COUNT_FIELDS) == s.total_actions


def test_no_new_kpi_card_for_dismissed():
    tsx = _ui("components/actions/action-queue-table.tsx")
    assert "dismissed_count" not in tsx
    assert "Dismissed:" not in tsx


# ---------- (7) read-only transition ----------

def test_patch_rejects_dismissed():
    with pytest.raises(ValidationError):
        ActionStatusUpdate(status=ActionStatus.DISMISSED)


def test_ui_never_offers_dismissed_as_target():
    tsx = _ui("components/actions/action-queue-table.tsx")
    assert not re.search(r"handleStatusChange\([^)]*\"dismissed\"", tsx)
    # row buttons only exist for pending / in_progress rows
    assert set(re.findall(r'a\.status === "(\w+)" &&', tsx)) == {"pending", "in_progress"}


# ---------- (8) header comment ----------

def test_actions_route_documents_dismissed_terminal():
    head = _ui("routes/actions.tsx").split("*/", 1)[0]
    assert "Terminal states: completed, cancelled, dismissed" in head
    assert "read-only" in head


# ---------- brand guard ----------

def test_changed_files_have_no_banned_brand():
    banned = "lu" + "men"
    for rel in (
        "ui/styles/lakelink-theme.css", "ui/lib/api.ts", "ui/routes/actions.tsx",
        "ui/components/actions/action-queue-table.tsx", "ui/lib/action-queue-copy.ts",
        "ui/lib/action-queue-focus.ts",
    ):
        assert banned not in _read(rel).lower(), rel
    with open(__file__, encoding="utf-8") as f:
        assert banned not in f.read().lower().replace('"lu" + "men"', "")
