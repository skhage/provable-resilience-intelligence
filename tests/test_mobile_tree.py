"""Consolidated tests: mobile_tree (P379). Merged from 2 modules: test_mobile_tree_enter_dw195.py, test_mobile_tree_search_border_dw171.py."""


# ======================================================================
# Section: test_mobile_tree_enter_dw195.py
# ======================================================================
"""BUG-DW-195: mobile topology tree Enter/Space must activate the treeitem (WCAG 2.1.1).

handleTreeKeyDown used to call target.click() on the <li role="treeitem">, but the
onClick handlers sit on the direct child <div class="mobile-tree-row">. Click events
do not propagate downward, so Enter/Space did nothing and conduit detail was
unreachable by keyboard. The fix dispatches to
target.querySelector(':scope > .mobile-tree-row') and keeps onClick off the <li>.

Negative check: these tests fail on f70f90e.
"""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(os.environ.get("PRI_REPO", Path(__file__).resolve().parents[1]))
TOPOLOGY = REPO / "apps/resilience-scorecard/src/resilience_scorecard/ui/routes/topology.tsx"
ROW_SELECTOR = ":scope > .mobile-tree-row"


def src() -> str:
    return TOPOLOGY.read_text(encoding="utf-8")


def strip_comments(text: str) -> str:
    text = re.sub(r"\{/\*.*?\*/\}", "", text, flags=re.S)
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"(?<![:\w\"'])//[^\n]*", "", text)


def handler_body() -> str:
    s = strip_comments(src())
    start = s.index("const handleTreeKeyDown = useCallback(")
    end = s.index("[expandedRegions, expandedSites, toggleRegion, toggleSite]", start)
    return s[start:end]


def enter_branch(body: str) -> str:
    """Statements of the Enter/Space case, up to and including its break."""
    m = re.search(r'case "Enter":\s*case " ":\s*\{?(.*?)\bbreak;', body, re.S)
    assert m, "Enter/Space case not found in handleTreeKeyDown"
    return m.group(1)


def to_js(ts: str) -> str:
    return re.sub(r"\)\s*as\s+HTMLElement\s*\|\s*null", ")", ts)


# ---------- static checks ----------

def test_enter_branch_does_not_click_treeitem_itself():
    branch = enter_branch(handler_body())
    assert "target.click()" not in branch


def test_enter_branch_targets_direct_child_row():
    branch = enter_branch(handler_body())
    assert re.search(r'target\.querySelector\(\s*":scope > \.mobile-tree-row"\s*\)', branch), branch
    assert re.search(r"\?\.click\(\)", branch)


def test_enter_branch_keeps_prevent_default():
    assert "e.preventDefault()" in enter_branch(handler_body())


def test_treeitem_li_has_no_onclick():
    s = strip_comments(src())
    for m in re.finditer(r'<li\b(?:[^<>{}]|\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\})*?role="treeitem"(?:[^<>{}]|\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\})*?>', s, re.S):
        assert "onClick" not in m.group(0), m.group(0)[:200]


@pytest.mark.parametrize("level", ["region", "site", "conduit"])
def test_each_treeitem_first_child_is_clickable_row(level):
    s = strip_comments(src())
    li = s.index(f'className="mobile-tree-{level}"')
    after = s[li:]
    close = after.index(">")
    nxt = after[close + 1:].lstrip()
    assert nxt.startswith("<div"), nxt[:80]
    div = nxt[: nxt.index(">") + 1] if "onClick" not in nxt[: nxt.index(">")] else nxt[:400]
    assert f'className="mobile-tree-row mobile-tree-row--{level}"' in nxt[:200]
    assert "onClick=" in nxt[:300], div


def test_no_banned_brand_string():
    banned = "lu" + "men"
    assert banned not in src().lower()
    assert banned not in Path(__file__).read_text(encoding="utf-8").lower()


# ---------- behavioural check (Node fake DOM) ----------

NODE = shutil.which("node") or ("/usr/local/bin/node" if Path("/usr/local/bin/node").exists() else None)

HARNESS = r"""
const body = %s;
const calls = [];
const row = { click: () => calls.push('row') };
const nested = { click: () => calls.push('nested') };
const target = {
  click: () => calls.push('li'),
  querySelector: (sel) => { calls.push('qs:' + sel); return sel === ':scope > .mobile-tree-row' ? row : nested; },
};
let prevented = false;
const e = { preventDefault: () => { prevented = true; } };
new Function('e', 'target', body)(e, target);
console.log(JSON.stringify({ calls, prevented }));
"""


@pytest.mark.skipif(NODE is None, reason="node not available")
def test_enter_dispatches_click_to_row_not_li():
    js = to_js(enter_branch(handler_body()))
    out = subprocess.run([NODE, "-e", HARNESS % json.dumps(js)], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    res = json.loads(out.stdout.strip().splitlines()[-1])
    assert res["prevented"] is True
    assert "li" not in res["calls"], res
    assert "nested" not in res["calls"], res
    assert res["calls"] == [f"qs:{ROW_SELECTOR}", "row"], res


@pytest.mark.skipif(NODE is None, reason="node not available")
def test_enter_is_safe_when_row_missing():
    js = to_js(enter_branch(handler_body()))
    harness = HARNESS.replace("? row : nested", "? null : null")
    out = subprocess.run([NODE, "-e", harness % json.dumps(js)], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    res = json.loads(out.stdout.strip().splitlines()[-1])
    assert res["calls"] == [f"qs:{ROW_SELECTOR}"], res



# ======================================================================
# Section: test_mobile_tree_search_border_dw171.py
# ======================================================================
"""BUG-DW-171 regression tests: mobile tree search input resting border (WCAG 1.4.11).

Acceptance (from @designer S116):
  * .mobile-tree-search-input resting border uses var(--lf-platinum-shade), not var(--lf-platinum).
  * --lf-platinum-shade resolves to #858585: >= 3:1 on white (#FFFFFF) and on platinum (#E8E8E8).
  * :focus-visible keeps the dark-teal border and box-shadow.
  * No .mobile-tree-search-input rule anywhere re-applies a platinum border.
  * grep lu""" """men = 0 in the theme file.
These tests fail on HEAD 6cdc0f2 and pass after the fix.
"""
import pathlib
import re

_CSS = pathlib.Path(__file__).resolve().parent.parent / (
    "apps/resilience-scorecard/src/resilience_scorecard/ui/styles/lakelink-theme.css"
)


def _css() -> str:
    return _CSS.read_text(encoding="utf-8")


def _rules(src: str, selector: str):
    """Yield (selector_text, body) for every rule whose selector list contains selector exactly."""
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", src):
        head = re.sub(r"/\*.*?\*/", "", m.group(1), flags=re.S)
        sels = [s.strip() for s in head.split(",")]
        if selector in sels:
            yield m.group(1), m.group(2)


def _var(src: str, name: str) -> str:
    m = re.search(rf"{re.escape(name)}\s*:\s*(#[0-9A-Fa-f]{{6}})", src)
    assert m, name
    return m.group(1)


def _lum(hex_: str) -> float:
    out = []
    for i in (1, 3, 5):
        c = int(hex_[i : i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    r, g, b = out
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _ratio(a: str, b: str) -> float:
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def test_contrast_helper_known_values():
    assert round(_ratio("#000000", "#FFFFFF"), 1) == 21.0
    assert round(_ratio("#E8E8E8", "#FFFFFF"), 2) == 1.23


def test_resting_border_uses_platinum_shade():
    bodies = [b for _, b in _rules(_css(), ".mobile-tree-search-input")]
    assert len(bodies) >= 1
    base = bodies[0]
    assert re.search(r"border\s*:\s*2px solid var\(--lf-platinum-shade\)", base), base


def test_no_platinum_border_on_search_input_anywhere():
    for sel, body in _rules(_css(), ".mobile-tree-search-input"):
        assert not re.search(r"border(-color)?\s*:[^;]*var\(--lf-platinum\)", body), sel


def test_platinum_shade_meets_non_text_contrast():
    src = _css()
    shade = _var(src, "--lf-platinum-shade")
    assert shade.upper() == "#858585"
    assert _ratio(shade, "#FFFFFF") >= 3.0
    assert _ratio(shade, _var(src, "--lf-platinum")) >= 3.0


def test_wrapper_background_is_white():
    bodies = [b for _, b in _rules(_css(), ".mobile-tree-search")]
    if bodies:
        assert "var(--lf-white)" in bodies[0]


def test_focus_visible_unchanged():
    bodies = [b for _, b in _rules(_css(), ".mobile-tree-search-input:focus-visible")]
    assert bodies, "focus-visible rule missing"
    b = bodies[0]
    assert "border-color: var(--lf-dark-teal)" in b
    assert "box-shadow: 0 0 0 3px rgba(0, 98, 114, 0.15)" in b


def test_placeholder_rule_unchanged():
    bodies = [b for _, b in _rules(_css(), ".mobile-tree-search-input::placeholder")]
    assert bodies and "color: var(--lf-iron)" in bodies[0]


def test_no_oldbrand_in_theme():
    assert "lu" "men" not in _css().lower()
