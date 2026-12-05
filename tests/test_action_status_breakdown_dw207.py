"""BUG-DW-207: /actions status breakdown caption under the KPI row.

The KPI cards show 3 of the 5 status counts (pending 2,684 + in progress 0 + completed 6,181
= 8,865), but total_actions is 10,801. A plain-text caption now lists all five counts and
the total, each formatted with formatCount(), so the queue reconciles.

Node evaluation of the pure helper plus static source / CSS checks.
Project: Lakelink Fiber - Provable Resilience Intelligence
"""

import json
import os
import re
import shutil
import subprocess
import tempfile

import pytest

UI = os.path.abspath(os.path.join(
    os.path.dirname(__file__), os.pardir, "apps", "resilience-scorecard", "src",
    "resilience_scorecard", "ui"))
_COPY = os.path.join(UI, "lib", "action-queue-copy.ts")
_FMT = os.path.join(UI, "lib", "bb-srlg-disclosure.ts")
_AQ = os.path.join(UI, "components", "actions", "action-queue-table.tsx")
_CSS = os.path.join(UI, "styles", "lakelink-theme.css")

LIVE = {
    "total_actions": 10801, "pending_count": 2684, "in_progress_count": 0,
    "completed_count": 6181, "cancelled_count": 0, "dismissed_count": 1936,
}
EXPECTED = ("10,801 actions: 2,684 pending, 0 in progress, 6,181 completed, "
            "0 cancelled, 1,936 dismissed (read-only)")


def _read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def _node(expr):
    """Evaluate expr with M = action-queue-copy.ts and F = bb-srlg-disclosure.ts."""
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    d = tempfile.mkdtemp()
    shutil.copy(_COPY, os.path.join(d, "m.ts"))
    # formatCount is a one-liner; copy only it so bb-srlg-disclosure imports are not needed.
    fmt_src = _read(_FMT)
    m = re.search(r"export function formatCount\(n: number\): string \{[^}]*\}", fmt_src)
    assert m, "formatCount not found in bb-srlg-disclosure.ts"
    with open(os.path.join(d, "f.ts"), "w") as f:
        f.write(m.group(0) + "\n")
    main = os.path.join(d, "main.ts")
    with open(main, "w") as f:
        f.write("import * as M from './m.ts';\nimport * as F from './f.ts';\n"
                "console.log(JSON.stringify(" + expr + "));\n")
    r = subprocess.run([node, "--experimental-strip-types", "--no-warnings", main],
                       capture_output=True, text=True, timeout=20,
                       env={**os.environ, "LANG": "de_DE.UTF-8", "LC_ALL": "de_DE.UTF-8"})
    if r.returncode != 0 and "strip-types" in r.stderr:
        pytest.skip("node lacks --experimental-strip-types")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip())


# ---------- helper output ----------

def test_live_fixture_caption_exact():
    assert _node(f"M.statusBreakdownCaption({json.dumps(LIVE)}, F.formatCount)") == EXPECTED


def test_live_fixture_reconciles():
    parts = [LIVE[k] for k in ("pending_count", "in_progress_count", "completed_count",
                               "cancelled_count", "dismissed_count")]
    assert sum(parts) == LIVE["total_actions"] == 10801


def test_caption_numbers_all_go_through_fmt():
    # A marker formatter proves every one of the six numbers is passed through fmt.
    out = _node(f"M.statusBreakdownCaption({json.dumps(LIVE)}, (n) => '<' + n + '>')")
    assert re.findall(r"<(\d+)>", out) == ["10801", "2684", "0", "6181", "0", "1936"]


def test_caption_large_counts_grouped_en_us_under_other_locale():
    big = {k: 1234567 for k in LIVE}
    out = _node(f"M.statusBreakdownCaption({json.dumps(big)}, F.formatCount)")
    assert out.count("1,234,567") == 6 and "1.234.567" not in out


def test_missing_or_bad_counts_render_zero():
    out = _node("M.statusBreakdownCaption({total_actions: 5, pending_count: null, "
                "in_progress_count: undefined, completed_count: NaN}, F.formatCount)")
    assert out == ("5 actions: 0 pending, 0 in progress, 0 completed, "
                   "0 cancelled, 0 dismissed (read-only)")


def test_copy_module_stays_import_free():
    assert not re.search(r"^\s*import\s", _read(_COPY), re.M)


# ---------- component wiring ----------

def _summary_cards_src():
    src = _read(_AQ)
    start = src.index("function ActionSummaryCards()")
    end = src.index("const PAGE_SIZES", start)
    return src[start:end]


def test_component_imports_and_uses_helper_with_formatcount():
    src = _read(_AQ)
    assert re.search(r"statusBreakdownCaption,?\s*\n?[^;]*from \"@/lib/action-queue-copy\"", src)
    assert "statusBreakdownCaption(summary, formatCount)" in _summary_cards_src()


def test_caption_follows_cards_and_uses_kpi_caption_class():
    body = _summary_cards_src()
    row_close = body.index("{v4Kpis && <MrcProtectedCard />}")
    cap = body.index('className="kpi-caption action-status-breakdown"')
    assert cap > row_close, "caption must follow the cards in DOM order"
    tag = body[body.rfind("<", 0, cap):body.index(">", cap) + 1]
    assert "role=" not in tag and "aria-live" not in tag


def test_caption_shown_in_both_v3_and_v4_modes():
    body = _summary_cards_src()
    line = [l for l in body.splitlines() if "action-status-breakdown" in l][0]
    assert "v4Kpis" not in line


def test_kpi_card_count_unchanged():
    # Spec: do NOT add a KPI card; 4 cards + the optional MRC card.
    assert len(re.findall(r'className="kpi-card[ "]', _summary_cards_src())) == 4


# ---------- CSS ----------

def _lum(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def test_css_rule_and_contrast():
    css = _read(_CSS)
    m = re.search(r"\.kpi-row \+ \.action-status-breakdown \{([^}]*)\}", css)
    assert m, "missing .kpi-row + .action-status-breakdown rule"
    rule = m.group(1)
    assert "color" not in rule and "#" not in rule, "no new hues: inherit .kpi-caption iron"
    cap = re.search(r"\n\.kpi-caption \{([^}]*)\}", css).group(1)
    assert "#4D4D4D" in cap and "font-size: 12px" in cap and "white-space: normal" in cap
    assert _contrast("#4D4D4D", "#E8E8E8") >= 6.89  # 6.899 -> reported as 6.90:1
    assert _contrast("#4D4D4D", "#FFFFFF") >= 8.4


def test_brand_guard():
    banned = "lu" + "men"
    for p in (_COPY, _AQ, _CSS, os.path.abspath(__file__)):
        assert banned not in _read(p).lower(), p
