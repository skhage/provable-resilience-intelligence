"""Topology UI regression tests (consolidated per-ticket modules).

Merged by @devops P395 (for @qa P378) from 22 per-ticket modules:
  - test_topology_dw088.py
  - test_topology_dw101.py
  - test_topology_dw106.py
  - test_topology_dw108.py
  - test_topology_dw111.py
  - test_topology_dw112.py
  - test_topology_dw113.py
  - test_topology_dw114.py
  - test_topology_dw115.py
  - test_topology_dw117.py
  - test_topology_dw118.py
  - test_topology_dw119.py
  - test_topology_dw120.py
  - test_topology_dw121.py
  - test_topology_dw132.py
  - test_topology_dw133.py
  - test_topology_dw134.py
  - test_topology_dw149.py
  - test_topology_dw162.py
  - test_topology_empty_states_dw173.py
  - test_topology_icons_dw174.py
  - test_topology_svg_group_dw177.py
Each section keeps its source module code verbatim; module-level names that
collided across modules carry the section suffix (e.g. _read_dw088).
"""
import glob
import hashlib
import importlib.util
import json
import math
import os
import pathlib
import pytest
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path


# ============================================================================
# Section DW088 (merged from tests/test_topology_dw088.py, P395/P378)
# ============================================================================

"""BUG-DW-088: /topology SRLG badge '+N' label must not collide with the critical outer ring.

Geometry is checked numerically (glyph box vs ring stroke band, 100% and 200% zoom), the
halo + forced-colors CSS statically, and maxSrlgSeverity is computed once per conduit.
Project: Lakelink Fiber - Provable Resilience Intelligence
"""



UI_dw088 = os.path.abspath(os.path.join(
    os.path.dirname(__file__), os.pardir, "apps", "resilience-scorecard", "src",
    "resilience_scorecard", "ui"))

# Badge geometry from topology.tsx (BUG-DW-087): inner r=8 stroke<=3, critical outer r=11 stroke 1.5.
INNER_R, INNER_SW = 8.0, 3.0
OUTER_R, OUTER_SW = 11.0, 1.5
FONT_PX = 10.0          # .srlg-badge-extra font size
CAP_HEIGHT = 0.73       # Inter cap/figure height ratio (digits and '+' sit within it)
ADVANCE = 0.62          # generous per-glyph advance for Inter 600 digits/'+'
HALO_SW = 3.0           # .srlg-badge-extra stroke-width (halo)


def _read_dw088(*parts):
    with open(os.path.join(UI_dw088, *parts), encoding="utf-8") as f:
        return f.read()


def _label_anchor(src):
    x = int(re.search(r"const SRLG_EXTRA_LABEL_X = (-?\d+);", src).group(1))
    y = int(re.search(r"const SRLG_EXTRA_LABEL_Y = (-?\d+);", src).group(1))
    return x, y


def _glyph_box(x, y, chars=2, scale=1.0):
    """text-anchor start + alphabetic baseline: box spans [x, x+w] x [y-cap, y]."""
    w = chars * ADVANCE * FONT_PX
    return (x * scale, (y - CAP_HEIGHT * FONT_PX) * scale, (x + w) * scale, y * scale)


def _min_dist(box):
    x0, y0, x1, y1 = box
    dx = 0.0 if x0 <= 0 <= x1 else min(abs(x0), abs(x1))
    dy = 0.0 if y0 <= 0 <= y1 else min(abs(y0), abs(y1))
    return math.hypot(dx, dy)


def _clears_rings(x, y, scale):
    """True if glyph box (inflated by half the halo) stays outside the outer ring stroke band."""
    inner_edge = _min_dist(_glyph_box(x, y, scale=scale)) - (HALO_SW / 2) * scale
    outer_ring_out = (OUTER_R + OUTER_SW / 2) * scale
    return inner_edge > outer_ring_out


def test_known_answer_old_anchor_collides():
    # Designer's evidence: (9,-7) is ~11.4px from centre, inside the 10.25-11.75 ring band.
    d = _min_dist(_glyph_box(9, -7))
    assert d == pytest.approx(11.40, abs=0.01)
    assert (OUTER_R - OUTER_SW / 2) <= d <= (OUTER_R + OUTER_SW / 2)
    assert not _clears_rings(9, -7, 1.0)


@pytest.mark.parametrize("scale", [1.0, 2.0])
def test_new_anchor_clears_both_rings(scale):
    x, y = _label_anchor(_read_dw088("routes", "topology.tsx"))
    assert (x, y) == (13, -10)
    assert _clears_rings(x, y, scale)
    # and clear of the inner ring stroke as well
    assert _min_dist(_glyph_box(x, y, scale=scale)) > (INNER_R + INNER_SW / 2) * scale


def test_label_uses_anchor_constants_everywhere():
    src = _read_dw088("routes", "topology.tsx")
    assert "x={9} y={-7}" not in src
    m = re.search(r'<text x=\{(\w+)\} y=\{(\w+)\} className="srlg-badge-extra">', src)
    assert m and m.groups() == ("SRLG_EXTRA_LABEL_X", "SRLG_EXTRA_LABEL_Y")
    # route file keeps a single export (TanStack code-splitting)
    assert re.findall(r"(?m)^export ", src) == ["export "]


def test_max_severity_computed_once_per_conduit():
    src = _read_dw088("routes", "topology.tsx")
    calls = re.findall(r"maxSrlgSeverity\(", src)
    assert len(calls) == 2, "definition + single memoised call expected"
    assert "maxSrlgSeverity(srlgs.filter(" not in src
    assert "const srlgSevByConduit = useMemo(" in src
    assert src.count("srlgSevByConduit.get(c.conduit_id)") == 3  # glow, aria-label, badge
    block = src[src.index('className="srlg-badge-layer"'):]
    block = block[:block.index("</g>\n      )}")]
    assert "isCritical && (" in block and "strokeWidth={isCritical ? 3 : 2}" in block


def _rule_dw088(css, selector):
    m = re.search(r"(?m)^" + re.escape(selector) + r"\s*\{([^}]*)\}", css)
    assert m, selector
    return m.group(1)


def test_halo_css():
    css = _read_dw088("styles", "lakelink-theme.css")
    body = _rule_dw088(css, ".srlg-badge-extra")
    assert re.search(r"paint-order:\s*stroke;", body)
    assert re.search(r"stroke:\s*#FFFFFF;", body, re.I)
    assert re.search(r"stroke-width:\s*3px;", body)
    assert re.search(r"fill:\s*var\(--lf-iron\);", body)


def test_halo_forced_colors():
    css = _read_dw088("styles", "lakelink-theme.css")
    blocks = re.findall(r"@media \(forced-colors: active\) \{([^@]*?)\n\}", css)
    hit = [b for b in blocks if ".srlg-badge-extra" in b]
    assert hit, "forced-colors rule for .srlg-badge-extra missing"
    assert re.search(r"\.srlg-badge-extra\s*\{[^}]*stroke:\s*Canvas;", hit[0])


def test_legend_unchanged():
    src = _read_dw088("routes", "topology.tsx")
    assert '<circle cx="13" cy="13" r="11" className="srlg-badge-critical-ring" stroke={BRAND.iron} strokeWidth="1.5" fill="none" />' in src
    assert '<circle cx="13" cy="13" r="8" className="srlg-badge-ring" stroke={BRAND.iron} strokeWidth="3" />' in src
    assert "Double ring = critical severity" in src


def test_no_old_brand_name_dw088():
    for rel in (("routes", "topology.tsx"), ("styles", "lakelink-theme.css")):
        assert "lu" "men" not in _read_dw088(*rel).lower()


# ============================================================================
# Section DW101 (merged from tests/test_topology_dw101.py, P395/P378)
# ============================================================================

"""BUG-DW-101: path-trace stats shared-SRLG qualifier uses the aria-hidden / sr-only split (spec 6.3).

The visible '(metro/access)' must never reach the accessibility tree as text; speech says
'metro and access'. Mirrors the conduit panel SRLG heading pattern.
"""

HERE_dw101 = os.path.dirname(os.path.abspath(__file__))
TOPO_dw101 = os.path.join(
    HERE_dw101, "..", "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui", "routes", "topology.tsx"
)


def _src_dw101():
    with open(TOPO_dw101, encoding="utf-8") as f:
        return f.read()


def _stats_block_dw101(src):
    m = re.search(r'<span className="path-trace-stats">(.*?)\n\s*</span>\n', src, re.S)
    assert m, "path-trace-stats span not found"
    # cut at the sharedConduitStat line so the block covers only the SRLG clause region
    return m.group(1)


def test_no_inline_metro_access_in_template_literal():
    block = _stats_block_dw101(_src_dw101())
    # The old bug: METRO_ACCESS interpolated inside a text template literal
    assert "shared SRLGs${" not in block
    for lit in re.findall(r"`[^`]*`", block):
        if "aria-hidden" in lit:
            continue
        assert "${METRO_ACCESS}" not in lit or lit == "`\\u00A0${METRO_ACCESS}`", lit


def test_qualifier_split_aria_hidden_and_sr_only():
    block = _stats_block_dw101(_src_dw101())
    assert '<span aria-hidden="true">{`\\u00A0${METRO_ACCESS}`}</span>' in block
    assert '<span className="sr-only">{` ${METRO_ACCESS_SPOKEN}`}</span>' in block


def test_every_metro_access_render_is_aria_hidden():
    """File-wide: each JSX render of ${METRO_ACCESS} sits inside an aria-hidden span."""
    src = _src_dw101()
    for m in re.finditer(r"\$\{METRO_ACCESS\}", src):
        line_start = src.rfind("\n", 0, m.start()) + 1
        line = src[line_start: src.find("\n", m.end())]
        assert 'aria-hidden="true"' in line, line.strip()


def test_qualifier_only_when_partial_and_count_preserved():
    block = _stats_block_dw101(_src_dw101())
    assert 'bbCoverage === "partial" && (' in block
    assert "{` · ${formatCount(diversity.shared_srlg_count)} shared SRLGs`}" in block
    # v3 (no coverage flag) branch: same text, now formatCount'd (BUG-DW-108 item 3)
    assert "` · ${formatCount(diversity.shared_srlg_count)} shared SRLGs` /* BUG-DW-108 (3) */" in block


def test_spoken_form_constant():
    lib = os.path.join(os.path.dirname(TOPO_dw101), "..", "lib", "bb-srlg-disclosure.ts")
    with open(lib, encoding="utf-8") as f:
        t = f.read()
    assert 'export const METRO_ACCESS_SPOKEN = "metro and access";' in t
    assert "/" not in re.search(r'METRO_ACCESS_SPOKEN = "([^"]*)"', t).group(1)


# ============================================================================
# Section DW106 (merged from tests/test_topology_dw106.py, P395/P378)
# ============================================================================

"""BUG-DW-106: /topology outage-state polish (items 2 and 4; items 1 and 3 closed by BUG-DW-111).

(2) The mobile sticky summary offers the same Retry as the banner (44px target).
(4) 401/403 maps to 'auth_expired': session-expired copy, no Retry, focus target kept.
Pure helpers are evaluated with Node (type stripping); JSX wiring is checked statically.
Project: Lakelink Fiber - Provable Resilience Intelligence
"""



UI_dw106 = os.path.abspath(os.path.join(
    os.path.dirname(__file__), os.pardir, "apps", "resilience-scorecard", "src",
    "resilience_scorecard", "ui"))
_LIB_dw106 = os.path.join(UI_dw106, "lib", "topology-data-state.ts")
NODE_dw106 = shutil.which("node")
needs_node_dw106 = pytest.mark.skipif(NODE_dw106 is None, reason="node not installed")


def _read_dw106(*parts):
    with open(os.path.join(UI_dw106, *parts), encoding="utf-8") as f:
        return f.read()


def _node_dw106(body):
    js = (f"import * as m from {json.dumps('file://' + _LIB_dw106)};\nlet out;\n{body}\n"
          "process.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE_dw106, "--input-type=module", "-e", js],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _mobile_summary_nonlive_block(src):
    start = src.index("function MobileTreeView(")
    seg = src[start:]
    a = seg.index("traceBannerMessage(traceMode, tracedServiceId) && (")
    b = seg.index("</div>", a)
    return seg[a:b]


# --- item 4: auth_expired helpers -------------------------------------------

@needs_node_dw106
@pytest.mark.parametrize("status", [401, 403])
def test_401_403_are_auth_expired(status):
    assert _node_dw106(f"out = m.classifyResponse({status}, null);") == "auth_expired"


@needs_node_dw106
@pytest.mark.parametrize("path,div,expected", [
    ("auth_expired", "live", "auth_expired"),
    ("live", "auth_expired", "auth_expired"),
    ("auth_expired", "not_found", "auth_expired"),   # auth wins: the 404 cannot be trusted
    ("unavailable", "auth_expired", "auth_expired"),
    (None, "auth_expired", "pending"),
    ("unavailable", "live", "unavailable"),           # unchanged
])
def test_trace_mode_auth_priority(path, div, expected):
    assert _node_dw106(f"out = m.traceBannerMode({json.dumps(path)}, {json.dumps(div)});") == expected


@needs_node_dw106
def test_session_expired_copy_and_no_retry():
    out = _node_dw106(
        "out = [m.traceBannerMessage('auth_expired', 'SVC-1'), m.SESSION_EXPIRED_MSG,"
        " m.showTraceRetry('auth_expired'), m.showTraceRetry('not_found'),"
        " m.showTraceRetry('unavailable'), m.showTraceRetry('live'), m.showTraceRetry('pending')];")
    assert out[0] == out[1] == "Your session may have expired. Reload the page."
    assert out[2:] == [False, False, True, False, False]


@needs_node_dw106
def test_status_region_text_for_auth_expired():
    out = _node_dw106(
        "out = m.traceStatusText({mode: 'auth_expired', serviceId: 'SVC-1', busy: false,"
        " retryFeedback: null, diversityLabel: 'x', workingHops: 0, protectHops: 0});")
    assert out == "Your session may have expired. Reload the page."


@needs_node_dw106
def test_srlg_legend_discloses_auth_expired():
    assert _node_dw106("out = m.showSrlgUnavailable(true, 'West', 'auth_expired');") is True
    assert _node_dw106("out = m.showSrlgUnavailable(true, 'West', 'live');") is False


def test_banner_retry_still_unavailable_only():
    src = _read_dw106("routes", "topology.tsx")
    # banner Retry guard: auth_expired / not_found get no Retry.
    # BUG-DW-113 item 2: the gate is the shared showTraceRetry(mode) helper (== 'unavailable').
    assert '{showTraceRetry(mode) && onRetry && (' in src
    assert _node_dw106("out = ['unavailable','auth_expired','not_found','live','pending'].map(m.showTraceRetry);") == [
        True, False, False, False, False]
    # the banner renders for auth_expired (any settled mode)
    assert 'tracedServiceId && traceMode !== "pending" && (' in src


def test_focus_moves_when_retry_lands_on_auth_expired():
    src = _read_dw106("routes", "topology.tsx")
    assert ('(traceMode === "live" || traceMode === "not_found" || traceMode === "auth_expired")'
            in src)


# --- item 2: mobile summary Retry ---------------------------------------------

def test_mobile_summary_has_guarded_retry():
    blk = _mobile_summary_nonlive_block(_read_dw106("routes", "topology.tsx"))
    assert "showTraceRetry(traceMode) && onRetry && (" in blk
    assert 'type="button"' in blk
    assert 'className="path-trace-retry mobile-tree-retry"' in blk
    assert "onClick={retryBusy ? undefined : onRetry}" in blk
    assert "aria-disabled={retryBusy || undefined}" in blk
    assert "{retryBusy ? RETRYING_LABEL : RETRY_LABEL}" in blk


def test_mobile_summary_is_not_a_live_region():
    # item 1 (closed by DW-111) must stay closed: no duplicate announcement
    src = _read_dw106("routes", "topology.tsx")
    for tag in re.findall(r'<div className="mobile-tree-diversity-summary"[^>]*>', src):
        assert "role=" not in tag and "aria-live" not in tag


def test_mobile_tree_wired_to_same_retry_handler():
    src = _read_dw106("routes", "topology.tsx")
    start = src.index("<MobileTreeView")
    call = src[start:src.index("/>", start)]
    assert "onRetry={() => { retryCountRef.current += 1; setTraceRetry((n) => n + 1); }}" in call
    assert "retryBusy={retryBusy}" in call
    assert "retryFeedback={retryFeedback}" in call


def test_mobile_retry_css_wraps_and_inherits_44px():
    css = _read_dw106("styles", "lakelink-theme.css")
    m = re.search(r"(?m)^\.mobile-tree-diversity-summary \{([^}]*)\}", css)
    assert m and "flex-wrap: wrap" in m.group(1)
    assert re.search(r"(?m)^\.mobile-tree-retry \{[^}]*margin-left: auto", css)
    # 44px comes from the existing .path-trace-retry mobile rule
    assert re.search(r"@media \(max-width: 768px\) \{\s*\.path-trace-retry \{\s*min-height: 44px;", css)


def test_no_legacy_brand_in_changed_sources():
    for parts in [("routes", "topology.tsx"), ("lib", "topology-data-state.ts"),
                  ("styles", "lakelink-theme.css")]:
        assert "lu" "men" not in _read_dw106(*parts).lower()


# ============================================================================
# Section DW108 (merged from tests/test_topology_dw108.py, P395/P378)
# ============================================================================

"""BUG-DW-108: /topology PathTraceBanner polish.

(1) hop pluralization shared with the live summary (hopCount)
(2) basis caption is not inside any live region, but stays in the accessibility tree
(3) formatCount on both shared-SRLG branches
(4) mobile diversity badge: no aria-label on a generic span; sr-only 'Diversity: ' prefix
(5) .data-table th .th-qualifier font-size 12px (house floor), text-transform none
"""


HERE_dw108 = os.path.dirname(os.path.abspath(__file__))
UI_dw108 = os.path.join(HERE_dw108, "..", "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui")
TOPO_dw108 = os.path.join(UI_dw108, "routes", "topology.tsx")
STATE_TS_dw108 = os.path.join(UI_dw108, "lib", "topology-data-state.ts")
CSS_dw108 = os.path.join(UI_dw108, "styles", "lakelink-theme.css")


def _read_dw108(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def _node_ts_dw108(ts_path, expr):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    d = tempfile.mkdtemp()
    shutil.copy(ts_path, os.path.join(d, "m.ts"))
    main = os.path.join(d, "main.ts")
    with open(main, "w") as f:
        f.write("import * as M from './m.ts';\nconsole.log(JSON.stringify(" + expr + "));\n")
    r = subprocess.run([node, "--experimental-strip-types", "--no-warnings", main],
                       capture_output=True, text=True, timeout=30)
    if r.returncode != 0 and "strip-types" in r.stderr:
        pytest.skip("node lacks --experimental-strip-types")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip())


def _banner_live_block(src):
    """Live-mode PathTraceBanner return: from the banner div to its actions div."""
    start = src.index('<div className="path-trace-banner" ref={bannerRef} tabIndex={-1}>\n      <div className="path-trace-info">')
    end = src.index('<div className="path-trace-actions">\n        <Link', start)
    return src[start:end]


def _stats_block_dw108(src):
    m = re.search(r'<span className="path-trace-stats">(.*?)\n\s*</span>\n', src, re.S)
    assert m, "path-trace-stats span not found"
    return m.group(1)


# ---------- (1) pluralization ----------

def test_hopcount_known_answers():
    out = _node_ts_dw108(STATE_TS_dw108, "[M.hopCount(1,'working'), M.hopCount(0,'working'), "
                             "M.hopCount(3,'protect'), M.hopCount(1,'protect'), M.hopCount(1200,'working')]")
    assert out == ["1 working hop", "0 working hops", "3 protect hops", "1 protect hop", "1,200 working hops"]


def test_live_summary_still_matches_hopcount():
    out = _node_ts_dw108(STATE_TS_dw108, "M.traceLiveSummary('SVC-1','Fully diverse',1,1)")
    assert out == "SVC-1 traced: Fully diverse, 1 working hop, 1 protect hop."


def test_banner_uses_hopcount_not_hardcoded_plural():
    src = _read_dw108(TOPO_dw108)
    block = _stats_block_dw108(src)
    assert '{hopCount(workingHops.length, "working")}' in block
    assert '${hopCount(protectHops.length, "protect")}' in block
    assert "working hops" not in block and "protect hops" not in block
    assert re.search(r"^\s+hopCount,$", src, re.M), "hopCount must be imported from topology-data-state"


# ---------- (2) caption outside live regions, still in a11y tree ----------

def test_banner_has_no_live_region_and_caption_is_exposed():
    block = _banner_live_block(_read_dw108(TOPO_dw108))
    assert 'role="status"' not in block and "aria-live" not in block
    cap = '<span className="diversity-basis-caption">{DIVERSITY_BASIS_CAPTION}</span>'
    assert cap in block
    # caption must not be hidden from AT
    line = [ln for ln in block.splitlines() if "diversity-basis-caption" in ln][0]
    assert "aria-hidden" not in line and "sr-only" not in line


def test_live_summary_excludes_caption():
    out = _node_ts_dw108(STATE_TS_dw108, "M.traceLiveSummary('SVC-1','Partially diverse',4,2)")
    assert "From traced" not in out


# ---------- (3) formatCount on both SRLG branches ----------

def test_shared_srlg_count_formatted_in_both_branches():
    block = _stats_block_dw108(_read_dw108(TOPO_dw108))
    assert block.count("formatCount(diversity.shared_srlg_count)") == 2
    assert "${diversity.shared_srlg_count}" not in block


# ---------- (4) mobile badge ----------

def test_mobile_badge_no_aria_label_on_generic_span():
    src = _read_dw108(TOPO_dw108)
    i = src.index('className="mobile-tree-badge"')
    j = src.index("</span>\n    );", i)
    badge = re.sub(r"\{/\*.*?\*/\}", "", src[i:j], flags=re.S)  # ignore JSX comments
    assert "aria-label" not in badge
    assert '<span className="sr-only">Diversity: </span>' in badge
    assert badge.index("sr-only") < badge.index("{label}")


# ---------- (5) CSS ----------

def _base_rule(css, selector):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    m = re.search(r"(?m)^" + re.escape(selector) + r"\s*\{([^}]*)\}", css)
    assert m, selector
    return dict((k.strip(), v.strip()) for k, v in
                (d.split(":", 1) for d in m.group(1).split(";") if ":" in d))


def test_th_qualifier_font_floor():
    css = _read_dw108(CSS_dw108)
    q = _base_rule(css, ".data-table th .th-qualifier")
    th = _base_rule(css, ".data-table th")
    assert q["font-size"] == "12px"
    assert q["font-size"] == th["font-size"]
    assert q["text-transform"] == "none"


def test_no_brand_regressions():
    for p in (TOPO_dw108, STATE_TS_dw108, CSS_dw108):
        assert "lu" "men" not in _read_dw108(p).lower(), p


# ============================================================================
# Section DW111 (merged from tests/test_topology_dw111.py, P395/P378)
# ============================================================================

"""BUG-DW-111: /topology residuals after BUG-DW-105.

1) No literal \\uXXXX escapes in JSX text (Clear trace glyph), glyph aria-hidden, type=button.
2) Live trace result is written to the persistent sr-only status region (4.1.3).
3) Live + 0 hops renders a neutral 'No traced path' banner (focus target after Retry).
4) Mobile diversity summaries are not live regions (single persistent region).
5) Repeat-failure copy keeps its subject.
6) CSS hygiene: tabular-nums unconditional; no duplicate hardcoded focus rule.

Pure helpers are evaluated with Node (TS type stripping); JSX wiring is checked statically.
Project: Lakelink Fiber - Provable Resilience Intelligence
"""



UI_dw111 = os.path.abspath(os.path.join(
    os.path.dirname(__file__), os.pardir, "apps", "resilience-scorecard", "src",
    "resilience_scorecard", "ui"))
_LIB_dw111 = os.path.join(UI_dw111, "lib", "topology-data-state.ts")
NODE_dw111 = shutil.which("node")
needs_node_dw111 = pytest.mark.skipif(NODE_dw111 is None, reason="node not installed")


def _read_dw111(*parts):
    with open(os.path.join(UI_dw111, *parts), encoding="utf-8") as f:
        return f.read()


def _node_dw111(body):
    js = (f"import * as m from {json.dumps('file://' + _LIB_dw111)};\nlet out;\n{body}\n"
          "process.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE_dw111, "--input-type=module", "-e", js],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# --- 1) JSX text escapes ---------------------------------------------------

_ESCAPE = re.compile(r"\\u[0-9a-fA-F]{4}")


def jsx_text_escapes(src):
    """Return \\uXXXX escapes that sit in JSX text (between '>' and '<', outside {}).

    JSX text cannot contain unescaped < > { }, so a '>...<' run free of those is
    either JSX text or (rarely) code between comparison operators. Comments are
    stripped first so documentation mentioning escapes is ignored.
    """
    s = re.sub(r"/\*[\s\S]*?\*/", "", src)
    s = re.sub(r"(?<![:\"'\\])//[^\n]*", "", s)
    hits = []
    for m in re.finditer(r">([^<>{}]*)<", s):
        hits.extend(_ESCAPE.findall(m.group(1)))
    return hits


def test_scanner_detects_known_bad_case():
    bad = '<button className="x" onClick={f}>\n  \\u2715 Clear trace\n</button>'
    assert jsx_text_escapes(bad) == ["\\u2715"]


def test_scanner_ignores_escapes_in_js_strings_and_comments():
    ok = ('<span>{"\\u2715"}</span>\n{/* \\u2715 doc */}\n'
          'const a = `x\\u00A0y`; // \\u2026 note\n<p title="\\u2026">ok</p>')
    assert jsx_text_escapes(ok) == []


def test_no_unicode_escape_in_jsx_text_any_tsx():
    files = glob.glob(os.path.join(UI_dw111, "**", "*.tsx"), recursive=True)
    assert files, "no .tsx files found"
    offenders = {}
    for f in files:
        with open(f, encoding="utf-8") as fh:
            hits = jsx_text_escapes(fh.read())
        if hits:
            offenders[os.path.relpath(f, UI_dw111)] = hits
    assert offenders == {}


def _clear_buttons(src):
    return re.findall(r"<button[^>]*className=\"path-trace-clear\"[^>]*>[\s\S]*?</button>", src)


def test_both_clear_buttons_typed_and_glyph_hidden():
    btns = _clear_buttons(_read_dw111("routes", "topology.tsx"))
    assert len(btns) == 2
    for b in btns:
        assert 'type="button"' in b
        # BUG-DW-174: the emoji glyph became a Lucide X icon; it must stay hidden from AT.
        assert '<X size={16} strokeWidth={1.5} aria-hidden="true" focusable="false" /> Clear trace' in b


# --- 2) live summary in the persistent region ------------------------------

@needs_node_dw111
def test_live_summary_copy():
    out = _node_dw111('out = m.traceLiveSummary("SVC-00001", "Fully diverse", 4, 3);')
    assert out == "SVC-00001 traced: Fully diverse, 4 working hops, 3 protect hops."


@needs_node_dw111
def test_live_summary_singular_and_no_protect():
    out = _node_dw111('out = m.traceLiveSummary("SVC-1", "Single path", 1, 0);')
    assert out == "SVC-1 traced: Single path, 1 working hop, no protect path."


@needs_node_dw111
def test_live_summary_zero_hops():
    out = _node_dw111('out = m.traceLiveSummary("SVC-9", "No path data", 0, 0);')
    assert out == "No traced path for SVC-9."


def test_live_summary_excludes_basis_caption():
    src = _read_dw111("lib", "topology-data-state.ts")
    start = src.index("export function traceLiveSummary")
    end = src.index("export function traceStatusText")
    body = src[start:end]
    assert "DIVERSITY_BASIS_CAPTION" not in body and "basis" not in body.lower()


@needs_node_dw111
def test_status_text_priority():
    base = ('{mode:"live", serviceId:"S", busy:false, retryFeedback:null, '
            'diversityLabel:"Fully diverse", workingHops:2, protectHops:2}')
    out = _node_dw111(f"""const b = {base};
out = [
  m.traceStatusText({{...b, busy:true}}),
  m.traceStatusText({{...b, retryFeedback:"F"}}),
  m.traceStatusText({{...b, mode:"unavailable"}}),
  m.traceStatusText({{...b, mode:"not_found"}}),
  m.traceStatusText(b),
  m.traceStatusText({{...b, mode:"pending"}}),
];""")
    assert out == [
        "Retrying\u2026",
        "F",
        "Path data is temporarily unavailable.",
        "Service S not found.",
        "S traced: Fully diverse, 2 working hops, 2 protect hops.",
        "",
    ]


def _persistent_region_dw111(src):
    idx = src.index("BUG-DW-105: persistent sr-only status region")
    end = src.index("</div>", idx)
    return src[idx:end]


def test_persistent_region_writes_live_summary():
    blk = _persistent_region_dw111(_read_dw111("routes", "topology.tsx"))
    assert 'role="status"' in blk and 'aria-atomic="true"' in blk
    assert "traceStatusText({" in blk
    assert "mode: traceMode" in blk
    # BUG-DW-112 (a): summary clause uses diversitySummaryLabel (unknown -> 'Diversity not rated')
    assert "diversitySummaryLabel(diversity?.diversity_status)" in blk
    assert 'h.path_type === "working"' in blk and 'h.path_type === "protect"' in blk
    assert "DIVERSITY_BASIS_CAPTION" not in blk
    # old null-for-live expression is gone from the region
    assert "traceBannerMessage(traceMode, tracedServiceId) ?? \"\"" not in blk


# --- 3) live + 0 hops banner ---------------------------------------------

def test_banner_rendered_for_live_with_zero_hops():
    src = _read_dw111("routes", "topology.tsx")
    assert "pathHops.length > 0))" not in src
    # BUG-DW-106 widened the guard to every settled mode (live included)
    assert 'tracedServiceId && traceMode !== "pending" && (' in src
    assert ('(mode === "live" && hops.length === 0 ? noTracedPathMsg(serviceId) : null)') in src


@needs_node_dw111
def test_no_traced_path_msg():
    assert _node_dw111('out = m.noTracedPathMsg("SVC-7");') == "No traced path for SVC-7."


# --- 4) mobile summaries not live regions ----------------------------------

def test_mobile_summaries_have_no_role_status():
    src = _read_dw111("routes", "topology.tsx")
    tags = re.findall(r"<div className=\"mobile-tree-diversity-summary\"[^>]*>", src)
    assert len(tags) == 2
    for t in tags:
        assert "role=" not in t and "aria-live" not in t


def test_single_trace_live_region_outside_mobile_branch():
    src = _read_dw111("routes", "topology.tsx")
    region = src.index("BUG-DW-105: persistent sr-only status region")
    assert region < src.index("{isMobile ? (")


# --- 5) repeat-failure copy ----------------------------------------------

@needs_node_dw111
def test_still_unavailable_keeps_subject():
    out = _node_dw111("out = m.stillUnavailableMsg(new Date(2026, 9, 29, 8, 3));")
    assert out == "Path data is still unavailable. Last checked 08:03."


# --- 6) CSS hygiene --------------------------------------------------------

def _css_dw111():
    return _read_dw111("styles", "lakelink-theme.css")


def test_tabular_nums_unconditional():
    css = _css_dw111()
    m = re.search(r"(?m)^\.path-trace-unavailable\s*\{([^}]*)\}", css)
    assert m and "font-variant-numeric: tabular-nums" in m.group(1)
    assert "[aria-busy=\"true\"] .path-trace-unavailable" not in css


def test_no_duplicate_hardcoded_banner_focus_rule():
    css = _css_dw111()
    assert not re.search(r"(?m)^\.path-trace-banner-nodata:focus-visible\s*\{", css)
    assert re.search(r"\[tabindex\]:focus-visible\s*\{\s*outline: 2px solid var\(--lf-dark-teal\)", css)


# --- Branding guard -------------------------------------------------------

def test_no_old_brand_token_in_touched_files():
    for parts in [("routes", "topology.tsx"), ("lib", "topology-data-state.ts"),
                  ("styles", "lakelink-theme.css")]:
        assert "lu" "men" not in _read_dw111(*parts).lower()


# ============================================================================
# Section DW112 (merged from tests/test_topology_dw112.py, P395/P378)
# ============================================================================

"""BUG-DW-112: /topology DW-111 residuals (Lakelink Fiber resilience app).

(a) live summary with unknown diversity + hops > 0 must not say 'No path data'
(b) persistent trace region text comes from traceStatusText(all props) only
(c) mobile summary shows no diversity badge in live mode with 0 hops
"""


ROOT_dw112 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI_dw112 = os.path.join(ROOT_dw112, "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui")
TOPO_dw112 = os.path.join(UI_dw112, "routes", "topology.tsx")
STATE_TS_dw112 = os.path.join(UI_dw112, "lib", "topology-data-state.ts")
DIV_TS = os.path.join(UI_dw112, "lib", "diversity-copy.ts")


def _src_dw112(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def _node_ts_dw112(ts_path, expr):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    d = tempfile.mkdtemp()
    shutil.copy(ts_path, os.path.join(d, "m.ts"))
    main = os.path.join(d, "main.ts")
    with open(main, "w") as f:
        f.write("import * as M from './m.ts';\nconsole.log(JSON.stringify(" + expr + "));\n")
    r = subprocess.run([node, "--experimental-strip-types", "--no-warnings", main],
                       capture_output=True, text=True, timeout=20)
    if r.returncode != 0 and "strip-types" in r.stderr:
        pytest.skip("node lacks --experimental-strip-types")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip())


def _strip_jsx_comments(s):
    return re.sub(r"\{/\*.*?\*/\}", "", s, flags=re.S)


def _persistent_region_dw112(src):
    i = src.index("BUG-DW-105: persistent sr-only status region")
    j = src.index("</div>", i)
    return src[i:j]


def _mobile_live_block(src):
    i = src.index("!traceBannerMessage(traceMode, tracedServiceId) && (")
    j = src.index("</div>", i)
    return src[i:j]


# ---------- (a) ----------

def test_summary_label_unknown_is_not_rated():
    d = _node_ts_dw112(DIV_TS, "{u:M.diversitySummaryLabel(undefined), n:M.diversitySummaryLabel(null),"
                         " x:M.diversitySummaryLabel('bogus'), k:M.diversitySummaryLabel('unknown'),"
                         " f:M.diversitySummaryLabel('fully_diverse'), p:M.diversitySummaryLabel('partially_diverse'),"
                         " s:M.diversitySummaryLabel('single_path'), c:M.DIVERSITY_NOT_RATED,"
                         " badge:M.diversityLabel(undefined)}")
    assert d["c"] == "Diversity not rated"
    for k in ("u", "n", "x", "k"):
        assert d[k] == "Diversity not rated"
    assert (d["f"], d["p"], d["s"]) == ("Fully diverse", "Partially diverse", "Single path")
    # the visible badge label is unchanged
    assert d["badge"] == "No path data"


def test_live_summary_unknown_with_hops_copy():
    s = _node_ts_dw112(STATE_TS_dw112, "M.traceLiveSummary('SVC-1', 'Diversity not rated', 3, 0)")
    assert s == "SVC-1 traced: Diversity not rated, 3 working hops, no protect path."
    assert "No path data" not in s
    # 0 hops still uses the No traced path copy
    assert _node_ts_dw112(STATE_TS_dw112, "M.traceLiveSummary('SVC-1', 'Diversity not rated', 0, 0)") == \
        "No traced path for SVC-1."


def test_region_uses_summary_label_not_badge_label():
    region = _strip_jsx_comments(_persistent_region_dw112(_src_dw112(TOPO_dw112)))
    assert "diversityLabel: diversitySummaryLabel(diversity?.diversity_status)" in region
    assert "diversityLabel(diversity" not in region


# ---------- (b) ----------

def test_region_text_is_single_traceStatusText_call_with_real_props():
    region = _strip_jsx_comments(_persistent_region_dw112(_src_dw112(TOPO_dw112)))
    assert region.count("traceStatusText(") == 1
    assert "busy: retryBusy," in region
    assert re.search(r"\bretryFeedback,", region)
    assert "busy: false" not in region
    assert "retryFeedback: null" not in region
    # no outer ternary duplicating the priority order
    assert "? RETRYING_LABEL" not in region
    assert "retryBusy\n" not in region
    # the call is the only child expression: '{traceStatusText({' directly inside the div
    assert re.search(r'aria-atomic="true">\s*\{traceStatusText\(\{', region)


def test_traceStatusText_priority_order():
    base = ("{mode:'live', serviceId:'S', diversityLabel:'Single path', workingHops:2, protectHops:0")
    d = _node_ts_dw112(STATE_TS_dw112, "["
                 + "M.traceStatusText(" + base + ", busy:true, retryFeedback:'FB'}),"
                 + "M.traceStatusText(" + base + ", busy:false, retryFeedback:'FB'}),"
                 + "M.traceStatusText(" + base + ", busy:false, retryFeedback:null}),"
                 + "M.RETRYING_LABEL]")
    assert d[0] == d[3]
    assert d[1] == "FB"
    assert d[2] == "S traced: Single path, 2 working hops, no protect path."


# ---------- (c) ----------

def test_mobile_live_zero_hops_suppresses_badge():
    blk = _strip_jsx_comments(_mobile_live_block(_src_dw112(TOPO_dw112)))
    m = re.search(r"\{tracedHopCount === 0 \? \(\s*<span className=\"mobile-tree-no-path\">"
                  r"\{noTracedPathMsg\(tracedServiceId\)\}</span>\s*\) : \(\s*"
                  r"diversityBadge\(diversity\.diversity_status\)\s*\)\}", blk)
    assert m, blk[:800]
    # badge is only rendered via that branch
    assert blk.count("diversityBadge(") == 1
    # BB-unverified qualifier is also suppressed at 0 hops
    assert "tracedHopCount !== 0 && showBackboneUnverified(" in blk


def test_mobile_receives_total_hop_count():
    src = _src_dw112(TOPO_dw112)
    assert "tracedHopCount={pathHops.length}" in src
    assert "tracedHopCount?: number;" in src


def test_no_brand_leak_dw112():
    for p in (TOPO_dw112, STATE_TS_dw112, DIV_TS):
        assert "lu" "men" not in _src_dw112(p).lower()


# ============================================================================
# Section DW113 (merged from tests/test_topology_dw113.py, P395/P378)
# ============================================================================

"""BUG-DW-113: /topology auth_expired residuals.

(1) Legend copy: when the SRLG fetch is auth_expired (401/403) the legend line names the
    likely cause: 'SRLG data unavailable for <region>: session may have expired.'
    Transient outages keep the v3 copy 'SRLG data unavailable for <region>.'
(2) PathTraceBanner gates Retry with showTraceRetry(mode), the same helper as the mobile
    sticky summary, so the two cannot drift apart.
(3) Optional item: the sticky-summary Retry is described by its message span
    (aria-describedby), and the visible label is unchanged.
Pure helpers are evaluated with Node (type stripping); JSX wiring is checked statically.
Project: Lakelink Fiber - Provable Resilience Intelligence
"""



UI_dw113 = os.path.abspath(os.path.join(
    os.path.dirname(__file__), os.pardir, "apps", "resilience-scorecard", "src",
    "resilience_scorecard", "ui"))
_LIB_dw113 = os.path.join(UI_dw113, "lib", "topology-data-state.ts")
_TOPO_dw113 = os.path.join(UI_dw113, "routes", "topology.tsx")
NODE_dw113 = shutil.which("node")
needs_node_dw113 = pytest.mark.skipif(NODE_dw113 is None, reason="node not installed")


def _read_dw113(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def _strip_comments_dw113(src):
    src = re.sub(r"\{/\*.*?\*/\}", "", src, flags=re.S)
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return re.sub(r"(?m)^\s*//.*$", "", src)


def _node_dw113(body):
    js = (f"import * as m from {json.dumps('file://' + _LIB_dw113)};\nlet out;\n{body}\n"
          "process.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE_dw113, "--experimental-strip-types", "--no-warnings",
                        "--input-type=module", "-e", js],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _fn_block(src, name, end_marker):
    start = src.index(name)
    return src[start:src.index(end_marker, start)]


# ---------- (1) legend copy ----------

@needs_node_dw113
def test_legend_copy_auth_expired_names_session():
    out = _node_dw113("out = [m.srlgUnavailableMsg('West', 'auth_expired'), m.SRLG_SESSION_EXPIRED_SUFFIX];")
    assert out[0] == "SRLG data unavailable for West: session may have expired."
    assert out[1] == ": session may have expired."


@needs_node_dw113
def test_legend_copy_other_states_unchanged():
    out = _node_dw113("out = [m.srlgUnavailableMsg('West'), m.srlgUnavailableMsg('West', null),"
                " m.srlgUnavailableMsg('West', 'unavailable')];")
    assert out == ["SRLG data unavailable for West."] * 3


@needs_node_dw113
def test_legend_line_still_shown_for_auth_expired():
    # The line is kept (not suppressed) so the overlay never renders silently empty.
    out = _node_dw113("out = [m.showSrlgUnavailable(true, 'West', 'auth_expired'),"
                " m.showSrlgUnavailable(true, 'West', 'live')];")
    assert out == [True, False]


def test_legend_passes_srlg_state_through():
    src = _strip_comments_dw113(_read_dw113(_TOPO_dw113))
    legend = _fn_block(src, "function Legend(", "if (collapsed)")
    assert "srlgUnavailableState = null" in legend
    assert "srlgUnavailableMsg(srlgUnavailableRegion, srlgUnavailableState)" in legend
    call = src[src.index("<Legend\n"):]
    call = call[:call.index("/>")]
    assert "srlgUnavailableState={srlgState}" in call
    # same neutral class as before (iron, no new color)
    assert 'className="legend-coverage-note legend-srlg-unavailable"' in legend


# ---------- (2) single Retry gate ----------

def test_path_trace_banner_uses_show_trace_retry():
    src = _strip_comments_dw113(_read_dw113(_TOPO_dw113))
    banner = _fn_block(src, "function PathTraceBanner(", "const workingHops")
    assert "showTraceRetry(mode) && onRetry" in banner
    assert not re.search(r"mode\s*===\s*[\"']unavailable[\"']", banner)


def test_no_inline_unavailable_retry_gate_anywhere_in_topology():
    src = _strip_comments_dw113(_read_dw113(_TOPO_dw113))
    assert not re.search(r"(mode|traceMode)\s*===\s*[\"']unavailable[\"']", src)


# ---------- (3) optional: sticky-summary Retry context ----------

def test_mobile_retry_described_by_message_span():
    src = _strip_comments_dw113(_read_dw113(_TOPO_dw113))
    assert src.count('id="mobile-trace-summary-msg"') == 1
    m = re.search(r'<button[^>]*className="path-trace-retry mobile-tree-retry"[^>]*>', src, re.S)
    assert m and 'aria-describedby="mobile-trace-summary-msg"' in m.group(0)
    # visible label unchanged
    tail = src[m.end():m.end() + 120]
    assert "{retryBusy ? RETRYING_LABEL : RETRY_LABEL}" in tail


def test_no_old_brand_name_dw113():
    needle = "lu" + "men"
    for p in (_LIB_dw113, _TOPO_dw113):
        assert needle not in _read_dw113(p).lower()


# ============================================================================
# Section DW114 (merged from tests/test_topology_dw114.py, P395/P378)
# ============================================================================

"""BUG-DW-114: the per-conduit BB SRLG caveat follows UNCOVERED backbone spans.

After BUG-QA-083, global 'partial' also covers a partial backfill where some BB/BBS spans have
SRLG rows. The conduit caveat / caveat-only panel / suppressed badge must key off the conduit's
own uncovered backbone spans (backbone_uncovered_span_count, v4 API), not all backbone spans.

Known answers: (1) the real v4 SQL constant runs on a SQLite fixture; (2) the real .ts helpers run
under node --experimental-strip-types. Project: Lakelink Fiber - Provable Resilience Intelligence.
"""



ROOT_dw114 = os.path.join(os.path.dirname(__file__), "..")
APP_SRC = os.path.join(ROOT_dw114, "apps", "resilience-scorecard", "src")
PKG = os.path.join(APP_SRC, "resilience_scorecard")
TS = os.path.join(PKG, "ui", "lib", "bb-srlg-disclosure.ts")
TOPO_dw114 = os.path.join(PKG, "ui", "routes", "topology.tsx")
CORE = os.path.join(PKG, "backend", "core.py")
if APP_SRC not in sys.path:
    sys.path.insert(0, APP_SRC)

from resilience_scorecard.backend.services import catalog_sql as cs  # noqa: E402

# sha256 of _TOPOLOGY_CONDUITS_SQL at 62f712a (pre-fix). The flag-off freeze query is untouched.
V3_CONDUITS_SHA256 = "fe835516814554a77b466ce9210d5e487e743ec7aaa554fb6420ca743a652d81"

BB_EDGE_CAVEAT = "Backbone span: shared-risk data not available"


# --- static contract ---------------------------------------------------------------

def test_v3_conduits_sql_byte_identical():
    assert hashlib.sha256(cs._TOPOLOGY_CONDUITS_SQL.encode()).hexdigest() == V3_CONDUITS_SHA256
    assert "backbone_uncovered_span_count" not in cs._TOPOLOGY_CONDUITS_SQL


def test_v4_sql_uses_same_anti_join_as_global_coverage():
    v4 = cs._TOPOLOGY_CONDUITS_V4_SQL
    assert "AS backbone_uncovered_span_count" in v4
    anti = "SELECT DISTINCT span_id FROM shared_risk_group WHERE span_id LIKE 'BB%'"
    assert anti in v4 and anti in cs._BB_SRLG_COVERAGE_SQL
    assert "FROM physical_resource_span_v4_candidate s" in v4


def test_model_field_optional_default_none():
    from resilience_scorecard.backend.models import TopologyConduitOut
    c = TopologyConduitOut(conduit_id="X", conduit_type="underground", length_km=1,
                           site_a_id="A", site_z_id="Z", span_count=1)
    assert c.backbone_uncovered_span_count is None
    c2 = TopologyConduitOut(conduit_id="X", conduit_type="underground", length_km=1, site_a_id="A",
                            site_z_id="Z", span_count=2, backbone_span_count=2,
                            backbone_uncovered_span_count=0)
    assert c2.backbone_uncovered_span_count == 0


def test_core_comment_matches_qa083_rule():
    src = open(CORE).read()
    assert "any BB-*/BBS-* span rows -> complete" not in src
    assert "0 BB spans lack an" in src


def test_topology_reads_backbone_only_via_helpers():
    src = open(TOPO_dw114).read()
    body = re.sub(r"^\s*(/\*\*|\*).*$", "", src, flags=re.M)  # drop type doc comments
    reads = re.findall(r"\.backbone_(?:uncovered_)?span_count", body)
    assert reads == [], f"route reads backbone counts directly: {reads}"
    for h in ("hasBackboneSpans(", "isBackboneOnly(", "panelSrlgMode("):
        assert h in src


def test_no_brand_leak_dw114():
    for p in (TS, TOPO_dw114, CORE, os.path.join(PKG, "backend", "services", "catalog_sql.py"),
              os.path.join(PKG, "backend", "models.py"), __file__):
        txt = open(p).read().lower()
        assert txt.count("lu" + "men") == 0, p


# --- SQL known answer ----------------------------------------------------------------

_DDL = """
CREATE TABLE geographic_site (site_id TEXT, region TEXT, tier TEXT);
CREATE TABLE physical_resource_conduit_v4_candidate (conduit_id TEXT, conduit_name TEXT, corridor TEXT,
  conduit_type TEXT, length_km REAL, site_a_id TEXT, site_z_id TEXT, is_active BOOLEAN, span_coverage_class TEXT);
CREATE TABLE physical_resource_span_v4_candidate (span_id TEXT, conduit_id TEXT, is_active BOOLEAN);
CREATE TABLE shared_risk_group (srlg_id TEXT, span_id TEXT);
"""
_CONDUITS = [  # id, length (ORDER BY length DESC)
    ("C-COV", 50.0),    # 2 BB spans, both covered
    ("C-HALF", 40.0),   # 2 BB spans, 1 covered
    ("C-UNC", 30.0),    # 2 BB spans, none covered (today's live state)
    ("C-MIX", 20.0),    # 1 metro + 1 uncovered BB
    ("C-MT", 10.0),     # metro only
]
_SPANS = [
    ("BBS-1", "C-COV", 1), ("BBS-2", "C-COV", 1),
    ("BBS-3", "C-HALF", 1), ("BBS-4", "C-HALF", 1),
    ("BB-5", "C-UNC", 1), ("BB-6", "C-UNC", 1),
    ("SPAN-7", "C-MIX", 1), ("BB-8", "C-MIX", 1),
    ("SPAN-9", "C-MT", 1),
    ("BB-10", "C-MT", 0),  # inactive uncovered BB span: ignored
]
_SRLG = [
    ("G1", "BBS-1"), ("G2", "BBS-1"),  # two groups on one span: DISTINCT, no double count
    ("G3", "BBS-2"), ("G4", "BBS-3"), ("G5", "SPAN-7"),
]


@pytest.fixture()
def rows():
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    con.executescript(_DDL)
    con.executemany("INSERT INTO geographic_site VALUES (?,?,?)",
                    [("A", "Central", "tier_1"), ("Z", "Central", "tier_2")])
    con.executemany("INSERT INTO physical_resource_conduit_v4_candidate VALUES (?,?,?,?,?,?,?,?,?)",
                    [(cid, cid, None, "underground", km, "A", "Z", 1, "REAL_SEGMENTED") for cid, km in _CONDUITS])
    con.executemany("INSERT INTO physical_resource_span_v4_candidate VALUES (?,?,?)", _SPANS)
    con.executemany("INSERT INTO shared_risk_group VALUES (?,?)", _SRLG)
    out = {r["conduit_id"]: dict(r) for r in con.execute(cs._TOPOLOGY_CONDUITS_V4_SQL, {"region": "Central"})}
    con.close()
    return out


def test_v4_sql_per_conduit_uncovered_known_answer(rows):
    got = {k: (v["span_count"], v["backbone_span_count"], v["backbone_uncovered_span_count"])
           for k, v in rows.items()}
    assert got == {
        "C-COV": (2, 2, 0),
        "C-HALF": (2, 2, 1),
        "C-UNC": (2, 2, 2),
        "C-MIX": (2, 1, 1),
        "C-MT": (1, 0, 0),
    }


def test_get_topology_conduits_coerces_uncovered_only_when_present():
    svc = object.__new__(cs.CatalogSqlService)
    v4row = {"span_count": "2", "backbone_span_count": "2", "backbone_uncovered_span_count": "0", "length_km": "1"}
    v3row = {"span_count": "2", "backbone_span_count": "2", "length_km": "1"}
    svc._execute = lambda sql, params=None, **k: [dict(v4row)] if "uncovered" in sql else [dict(v3row)]
    assert svc.get_topology_conduits("Central", v4=True)[0]["backbone_uncovered_span_count"] == 0
    assert "backbone_uncovered_span_count" not in svc.get_topology_conduits("Central")[0]


# --- UI helpers known answer (real .ts under node) ------------------------------------

def _node_dw114(expr):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    d = tempfile.mkdtemp()
    shutil.copy(TS, os.path.join(d, "m.ts"))
    with open(os.path.join(d, "main.ts"), "w") as f:
        f.write("import * as M from './m.ts';\nconsole.log(JSON.stringify(" + expr + "));\n")
    r = subprocess.run([node, "--experimental-strip-types", "--no-warnings", os.path.join(d, "main.ts")],
                       capture_output=True, text=True, timeout=20)
    if r.returncode != 0 and "strip-types" in r.stderr:
        pytest.skip("node lacks --experimental-strip-types")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip())


_EDGE_FN = ("((cov, c) => { const bb = cov === 'partial' && M.hasBackboneSpans(c); return {"
            "mode: M.panelSrlgMode(cov, c), name: M.conduitEdgeName('Conduit X', bb), "
            "noBadge: cov === 'partial' && M.isBackboneOnly(c), desc: M.conduitEdgeDescribedBy('X', bb)}; })")


def _edge(cov, c):
    return _node_dw114(f"{_EDGE_FN}({json.dumps(cov)}, {json.dumps(c)})")


def test_a_covered_backbone_conduit_under_partial_shows_list_no_caveat():
    e = _edge("partial", {"span_count": 2, "backbone_span_count": 2, "backbone_uncovered_span_count": 0})
    assert e["mode"] in ("list", "qualified")
    assert BB_EDGE_CAVEAT not in e["name"]
    assert e["noBadge"] is False and e["desc"] == "conduit-desc-X"


def test_b_one_uncovered_backbone_span_keeps_caveat():
    e = _edge("partial", {"span_count": 2, "backbone_span_count": 2, "backbone_uncovered_span_count": 1})
    assert BB_EDGE_CAVEAT in e["name"] and e["mode"] == "qualified" and e["noBadge"] is False
    e2 = _edge("partial", {"span_count": 2, "backbone_span_count": 2, "backbone_uncovered_span_count": 2})
    assert BB_EDGE_CAVEAT in e2["name"] and e2["mode"] == "caveat-only" and e2["noBadge"] is True


def test_c_flag_off_v3_strings_unchanged():
    for c in ({"span_count": 2, "backbone_span_count": 2},
              {"span_count": 2, "backbone_span_count": 2, "backbone_uncovered_span_count": 0},
              {"span_count": 1}):
        e = _edge(None, c)
        assert e == {"mode": "list", "name": "Conduit X. Press Enter for details.",
                     "noBadge": False, "desc": "conduit-desc-X"}


def _old_rule(cov, c):
    """Pre-DW-114 rule (keys on all backbone spans), mirrored from 62f712a."""
    bb = c.get("backbone_span_count") or 0
    has, only = bb > 0, bb > 0 and bb >= c["span_count"]
    mode = "list" if cov != "partial" else ("caveat-only" if only else ("qualified" if has else "list"))
    part = cov == "partial" and has
    return {"mode": mode, "name": f"Conduit X.{' ' + BB_EDGE_CAVEAT + '.' if part else ''} Press Enter for details.",
            "noBadge": cov == "partial" and only, "desc": None if part else "conduit-desc-X"}


def test_d_live_state_all_uncovered_identical_to_today():
    # Live v3/v4 today: 92/92 BB spans uncovered, so uncovered == backbone_span_count everywhere.
    # Also covers the field being absent (v3 freeze query).
    cases = [{"span_count": n, "backbone_span_count": b, "backbone_uncovered_span_count": b}
             for n in (1, 2, 3) for b in range(0, n + 1)]
    cases += [{"span_count": n, "backbone_span_count": b} for n in (1, 2) for b in range(0, n + 1)]
    got = _node_dw114("[" + ",".join(f"{_EDGE_FN}('partial', {json.dumps(c)})" for c in cases) + "]")
    for c, g in zip(cases, got):
        exp = _old_rule("partial", c)
        g = {**g, "desc": g.get("desc")}
        assert g == exp, c


# ============================================================================
# Section DW115 (merged from tests/test_topology_dw115.py, P395/P378)
# ============================================================================

"""BUG-DW-115: /topology hazard marker must not have a child <title> (SVG-AAM description fallback).

A focusable SVG element whose direct child is <title> gets that title as its accessible
description, so the hazard summary was announced twice (aria-label + description). The fix
mirrors BUG-DW-100: <g role="none"><title/><g role=img tabIndex=0 aria-label=...>...</g></g>.

The structural test generalises DW-100: no element carrying tabIndex, in topology.tsx or any
ui/**/*.tsx, may have a direct child <title>. A small JSX tag scanner builds the element tree.
Project: Lakelink Fiber - Provable Resilience Intelligence
"""



UI_dw115 = os.path.abspath(os.path.join(
    os.path.dirname(__file__), os.pardir, "apps", "resilience-scorecard", "src",
    "resilience_scorecard", "ui"))
TOPOLOGY_dw115 = os.path.join(UI_dw115, "routes", "topology.tsx")

# Character-for-character copy of the hazard aria-label template before the fix (acceptance b).
HAZARD_ARIA_LABEL = (
    'aria-label={`${h.hazard_type.replace(/_/g, " ")} hazard: ${h.name}, severity ${h.severity}, '
    '${h.direct_impact_spans} direct impact spans, ${h.near_impact_spans} near impact spans`}'
)
HAZARD_TITLE_TEXT = (
    '{h.hazard_type.replace(/_/g, " ")} hazard: {h.name} ({h.severity}) \u2014 '
    '{h.direct_impact_spans} direct, {h.near_impact_spans} near impact spans'
)

_IDENT = re.compile(r"[A-Za-z0-9_$.)\]]")


def _read_dw115(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _strip_comments_dw115(src):
    """Blank /* */ blocks (keeping newlines) and whole-line // comments."""
    src = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group(0)), src, flags=re.S)
    return "\n".join("" if ln.lstrip().startswith("//") else ln for ln in src.split("\n"))


def _skip_braces(s, i):
    """s[i] == '{'. Return the index after the matching '}' (skips strings and template literals)."""
    depth, n = 0, len(s)
    while i < n:
        c = s[i]
        if c in "\"'":
            j = i + 1
            while j < n and s[j] != c:
                j += 2 if s[j] == "\\" else 1
            i = j + 1
            continue
        if c == "`":
            j = i + 1
            while j < n and s[j] != "`":
                if s[j] == "\\":
                    j += 2
                    continue
                if s.startswith("${", j):
                    j = _skip_braces(s, j + 1)
                    continue
                j += 1
            i = j + 1
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError("unbalanced braces")


def jsx_tags(src):
    """Yield (event, name, attrs, line) for JSX tags; event is open | close | self.

    A '<' preceded by an identifier char (generics such as useState<T>, a<b) is not a tag.
    """
    s = _strip_comments_dw115(src)
    i, n = 0, len(s)
    while i < n:
        if s[i] != "<":
            i += 1
            continue
        prev = s[i - 1] if i else " "
        m = re.match(r"</([A-Za-z][\w.]*)\s*>", s[i:])
        if m:
            yield ("close", m.group(1), "", s.count("\n", 0, i) + 1)
            i += m.end()
            continue
        m = re.match(r"<([A-Za-z][\w.]*)", s[i:])
        if not m or _IDENT.match(prev):
            i += 1
            continue
        j = start = i + m.end()
        while j < n and s[j] != ">":
            if s[j] == "{":
                j = _skip_braces(s, j)
            elif s[j] in "\"'":
                j = s.index(s[j], j + 1) + 1
            else:
                j += 1
        attrs = s[start:j]
        ev = "self" if attrs.rstrip().endswith("/") else "open"
        yield (ev, m.group(1), attrs, s.count("\n", 0, i) + 1)
        i = j + 1


def focusable_with_child_title(src):
    """[(parent_tag, parent_line, title_line)] for every tabIndex element with a direct <title> child.

    Raises ValueError if the tag tree does not balance, so a scanner miss cannot pass silently.
    """
    stack, bad = [], []
    for ev, name, attrs, line in jsx_tags(src):
        if ev == "open":
            if name == "title" and stack and re.search(r"\btabIndex\s*=", stack[-1][1]):
                bad.append((stack[-1][0], stack[-1][2], line))
            stack.append((name, attrs, line))
        elif ev == "close":
            if not stack or stack[-1][0] != name:
                raise ValueError(f"mismatched </{name}> at line {line}")
            stack.pop()
    if stack:
        raise ValueError(f"unclosed tags: {[(t, ln) for t, _, ln in stack]}")
    return bad


# --- scanner known-answer cases -------------------------------------------------------------

@pytest.mark.parametrize("src,expected", [
    ('<g tabIndex={0} aria-label="x"><title>t</title><circle/></g>', 1),
    ('<line tabIndex={0}><title>t</title></line>', 1),
    ('<g role="none"><title>t</title><g tabIndex={0}><circle r={a > b ? 1 : 2}/></g></g>', 0),
    ('const x = useState<string>(""); return (<line tabIndex={0} onKeyDown={(e) => '
     '{ if (a<b) {} }}><title>q</title></line>);', 1),
    ('<g tabIndex={0}><g><title>nested, not direct</title></g></g>', 0),
    ('<g aria-label={`${a} > ${b}`} tabIndex={-1}><title>t</title></g>', 1),
])
def test_scanner_known_answers(src, expected):
    assert len(focusable_with_child_title(src)) == expected


def test_scanner_rejects_unbalanced_tree():
    with pytest.raises(ValueError):
        focusable_with_child_title("<g><title>t</title>")


# --- acceptance (a): structural --------------------------------------------------------------

def test_topology_no_focusable_element_has_child_title():
    assert focusable_with_child_title(_read_dw115(TOPOLOGY_dw115)) == []


def test_all_ui_tsx_no_focusable_element_has_child_title():
    files = glob.glob(os.path.join(UI_dw115, "**", "*.tsx"), recursive=True)
    assert len(files) > 5
    offenders = {}
    for p in files:
        bad = focusable_with_child_title(_read_dw115(p))
        if bad:
            offenders[os.path.relpath(p, UI_dw115)] = bad
    assert offenders == {}


# --- acceptance (b)/(c): label unchanged, tooltip kept via ancestor --------------------------

def _hazard_block():
    t = _read_dw115(TOPOLOGY_dw115)
    start = t.index("overlays.hazard && hazards.map(")
    end = t.index("BUG-DW-056: sr-only hazard summary", start)
    return t[start:end]


def test_hazard_aria_label_unchanged():
    block = _hazard_block()
    assert block.count(HAZARD_ARIA_LABEL) == 1


def test_hazard_tooltip_on_role_none_ancestor():
    block = _hazard_block()
    m = re.search(
        r'<g key=\{h\.hazard_id\} role="none">\s*<title>\s*(.*?)\s*</title>\s*<g\s+className="hazard-overlay-marker"',
        block, flags=re.S)
    assert m, "hover <title> must be the first child of the role=none wrapper, before the marker"
    assert m.group(1) == HAZARD_TITLE_TEXT
    # key moved to the wrapper; the inner marker keeps role=img + tabIndex=0 (focus-visible CSS)
    marker = block[block.index('className="hazard-overlay-marker"'):]
    marker = marker[:marker.index(">")]
    assert 'role="img"' in marker and "tabIndex={0}" in marker and "key=" not in marker


def test_hazard_focus_visible_css_targets_marker_class():
    css = _read_dw115(os.path.join(UI_dw115, "styles", "lakelink-theme.css"))
    assert re.search(r"(?m)^\.hazard-overlay-marker:focus-visible\s*\{", css)
    assert "> .hazard-overlay-marker" not in css


def test_tabindex_rationale_documented():
    assert "Removal requires a designer decision" in _hazard_block()


# --- acceptance (d) --------------------------------------------------------------------------

def test_no_legacy_brand_token():
    """CEO branding mandate: the legacy brand token never appears in the route source."""
    assert "lu" "men" not in _read_dw115(TOPOLOGY_dw115).lower()


# Namespace view of this section for sections DW117/DW119 (they previously path-loaded this module).
import types as _types_p395
_DW115_SECTION = _types_p395.SimpleNamespace(HAZARD_ARIA_LABEL=HAZARD_ARIA_LABEL, HAZARD_TITLE_TEXT=HAZARD_TITLE_TEXT, focusable_with_child_title=focusable_with_child_title)


# ============================================================================
# Section DW117 (merged from tests/test_topology_dw117.py, P395/P378)
# ============================================================================

"""BUG-DW-117: hazard marker keyboard-focus callout (parity with the hover <title> tooltip).

Pure helpers in ui/lib/hazard-callout.ts are evaluated with Node (>= 22.18 strips TS types).
JSX wiring and CSS are checked statically (no npm on serverless). The DW-115 scanner and the
byte-identical aria-label are re-asserted here.
Project: Lakelink Fiber - Provable Resilience Intelligence
"""



HERE_dw117 = os.path.dirname(__file__)
UI_dw117 = os.path.abspath(os.path.join(
    HERE_dw117, os.pardir, "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui"))
TOPOLOGY_dw117 = os.path.join(UI_dw117, "routes", "topology.tsx")
CSS_dw117 = os.path.join(UI_dw117, "styles", "lakelink-theme.css")
_LIB_dw117 = os.path.join(UI_dw117, "lib", "hazard-callout.ts")
NODE_dw117 = shutil.which("node")
needs_node_dw117 = pytest.mark.skipif(NODE_dw117 is None, reason="node not installed")
CANVAS_W_dw117, CANVAS_H_dw117 = 1200, 600


def _load_dw115():
    spec = importlib.util.spec_from_file_location(
        "_dw115_for_dw117", os.path.join(HERE_dw117, "test_topology_dw115.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


DW115_dw117 = _DW115_SECTION  # was: path-load of test_topology_dw115.py (merged above)


def _read_dw117(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _node_dw117(body):
    js = (f"import * as m from {json.dumps('file://' + _LIB_dw117)};\nlet out;\n{body}\n"
          "process.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE_dw117, "--input-type=module", "-e", js],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _hazard_dw117(**kw):
    h = dict(hazard_id="HZ-0001", hazard_type="severe_weather", name="Derecho Line",
             severity="high", direct_impact_spans=3, near_impact_spans=12)
    h.update(kw)
    return h


# --- copy -----------------------------------------------------------------------------------

@needs_node_dw117
def test_callout_text_known_answer():
    out = _node_dw117(f"out = m.hazardCalloutText({json.dumps(_hazard_dw117())});")
    assert out == "severe weather hazard: Derecho Line \u00b7 high \u00b7 3 direct / 12 near spans"


@needs_node_dw117
def test_callout_text_carries_every_fact_in_aria_label():
    h = _hazard_dw117(hazard_type="dig_ticket", name="811 Ticket 42", severity="critical",
                direct_impact_spans=0, near_impact_spans=1)
    text = _node_dw117(f"out = m.hazardCalloutText({json.dumps(h)});")
    for fact in ("dig ticket", "811 Ticket 42", "critical", "0 direct", "1 near"):
        assert fact in text


# --- marker position unchanged (refactor regression) ----------------------------------------

def _old_inline_pos(hid):
    """Character-for-character port of the pre-DW-117 inline placement in topology.tsx."""
    h = sum(ord(c) for c in hid)
    return {"x": 80 + (h % (CANVAS_W_dw117 - 160)), "y": 60 + ((h * 7) % (CANVAS_H_dw117 - 120))}


@needs_node_dw117
def test_marker_position_matches_previous_inline_formula():
    ids = ["HZ-0001", "WF-2026-CA-117", "FL-9", "", "DIG-811-000042", "x" * 300]
    out = _node_dw117(f"out = {json.dumps(ids)}.map((i) => m.hazardMarkerPos(i, {CANVAS_W_dw117}, {CANVAS_H_dw117}));")
    assert out == [_old_inline_pos(i) for i in ids]


@needs_node_dw117
def test_ring_radius():
    out = _node_dw117("out = [m.hazardRingRadius({direct_impact_spans: 0}), m.hazardRingRadius({direct_impact_spans: 2})];")
    assert out == [20, 30]


# --- geometry: never covers marker or ring, always on canvas -------------------------------

RING_EXTENT_dw117 = 4      # focus outline 2px + offset 2px
STROKE_HALF_dw117 = 1.5    # max severity stroke 2.5 / 2, rounded up
LABEL_BOTTOM_dw117 = 33    # 9px name label baseline at +30, plus descender


def _marker_band(cy, r):
    return (cy - r - STROKE_HALF_dw117 - RING_EXTENT_dw117, cy + max(r + STROKE_HALF_dw117, LABEL_BOTTOM_dw117) + RING_EXTENT_dw117)


@needs_node_dw117
def test_box_clear_of_marker_and_inside_canvas_full_sweep():
    text = "severe weather hazard: Derecho Line \u00b7 high \u00b7 3 direct / 12 near spans"
    cases = [(cx, cy, r) for cx in (80, 300, 600, 1119) for cy in range(60, 541, 4) for r in (20, 30)]
    out = _node_dw117(f"const t = {json.dumps(text)};\nout = {json.dumps(cases)}.map(([x, y, r]) => "
                f"m.hazardCalloutBox(x, y, r, t, {CANVAS_W_dw117}, {CANVAS_H_dw117}));")
    placements = set()
    for (cx, cy, r), b in zip(cases, out):
        placements.add(b["placement"])
        assert b["x"] >= 4 and b["y"] >= 4
        assert b["x"] + b["width"] <= CANVAS_W_dw117 - 4 and b["y"] + b["height"] <= CANVAS_H_dw117 - 4
        top, bottom = _marker_band(cy, r)
        assert b["y"] + b["height"] <= top or b["y"] >= bottom, (cx, cy, r, b)
        assert b["height"] == 12 + 2 * 8
        assert b["textX"] == b["x"] + 8 and b["textY"] == b["y"] + b["height"] / 2
        assert b["text"] == text
    assert placements == {"above", "below"}


@needs_node_dw117
def test_box_flips_below_near_top_known_answer():
    # cy=60, r=30: above would need y = 60-31.5-8-28 = -7.5 < 4, so flip below the name label.
    b = _node_dw117(f"out = m.hazardCalloutBox(600, 60, 30, 'abc', {CANVAS_W_dw117}, {CANVAS_H_dw117});")
    assert b["placement"] == "below"
    assert b["y"] == 60 + 33 + 8
    b = _node_dw117(f"out = m.hazardCalloutBox(600, 300, 30, 'abc', {CANVAS_W_dw117}, {CANVAS_H_dw117});")
    assert b["placement"] == "above" and b["y"] == 300 - 31.5 - 8 - 28


@needs_node_dw117
def test_box_width_fits_text_estimate():
    b = _node_dw117(f"out = m.hazardCalloutBox(600, 300, 20, 'x'.repeat(40), {CANVAS_W_dw117}, {CANVAS_H_dw117});")
    assert b["width"] == 40 * 0.6 * 12 + 16


@needs_node_dw117
def test_long_name_truncated_to_canvas():
    b = _node_dw117(f"out = m.hazardCalloutBox(600, 300, 20, 'N'.repeat(500), {CANVAS_W_dw117}, {CANVAS_H_dw117});")
    assert b["text"].endswith("\u2026") and len(b["text"]) < 500
    assert 4 <= b["x"] and b["x"] + b["width"] <= CANVAS_W_dw117 - 4


# --- focus state helpers --------------------------------------------------------------------

@needs_node_dw117
def test_focused_hazard_for_only_the_focused_id():
    hz = [_hazard_dw117(hazard_id="A"), _hazard_dw117(hazard_id="B"), _hazard_dw117(hazard_id="C")]
    out = _node_dw117(f"const hz = {json.dumps(hz)};\nout = ["
                "m.focusedHazardFor(hz, 'B', true)?.hazard_id ?? null,"
                "m.focusedHazardFor(hz, 'B', false),"
                "m.focusedHazardFor(hz, null, true),"
                "m.focusedHazardFor(hz, 'GONE', true),"
                "m.focusedHazardFor([], 'B', true)];")
    assert out == ["B", None, None, None, None]


@needs_node_dw117
def test_next_focused_hazard_ignores_stale_blur():
    out = _node_dw117("out = [m.nextFocusedHazard('A','A'), m.nextFocusedHazard('B','A'), m.nextFocusedHazard(null,'A')];")
    assert out == [None, "B", None]


@needs_node_dw117
def test_is_keyboard_focus():
    out = _node_dw117("out = ["
                "m.isKeyboardFocus({matches: (s) => s === ':focus-visible'}),"
                "m.isKeyboardFocus({matches: () => false}),"
                "m.isKeyboardFocus({matches: () => { throw new Error('unsupported'); }}),"
                "m.isKeyboardFocus({}), m.isKeyboardFocus(null)];")
    assert out == [True, False, True, True, True]


# --- JSX wiring (static) --------------------------------------------------------------------

def _src_dw117():
    return _read_dw117(TOPOLOGY_dw117)


def _callout_block():
    # BUG-DW-119: the callout is an HTML overlay after </svg> (inside the SiteGraph fragment)
    t = _src_dw117()
    start = t.index('className="hazard-focus-callout"')
    start = t.rindex("{focusedHazard && calloutFrame && (", 0, start)
    end = t.index("</>", start)
    return t[start:end]


def _marker_open_tag():
    t = _src_dw117()
    i = t.index('className="hazard-overlay-marker"')
    j = t.index("{/* Proximity ring */}", i)
    return t[i:j]


def test_callout_rendered_once_outside_marker_map():
    t = _src_dw117()
    assert t.count('className="hazard-focus-callout"') == 1
    map_start = t.index("overlays.hazard && hazards.map(")
    callout = t.index('className="hazard-focus-callout"')
    sr_only = t.index("BUG-DW-056: sr-only hazard summary")
    # BUG-DW-119: HTML overlay after the SVG closes, so it paints on top of every marker
    assert map_start < sr_only < t.index("</svg>", sr_only) < callout
    assert t.rindex("})}", map_start, callout) > map_start
    assert re.search(r"const focusedHazard = focusedHazardFor\(\s*hazards,\s*focusedHazardId,\s*"
                     r"overlays\.hazard,", t)


def test_callout_is_aria_hidden_and_inert():
    block = _callout_block()
    assert 'aria-hidden="true"' in block
    # BUG-DW-119: HTML overlay; pointer-events: none lives in the .hazard-focus-callout rule
    assert "pointer-events: none" in _rule_dw117(_read_dw117(CSS_dw117), ".hazard-focus-callout")
    for banned in ("tabIndex", "<title", "aria-describedby", "role=", "aria-label", "aria-live"):
        assert banned not in block, banned
    assert "data-hazard-id={focusedHazard.hazard_id}" in block
    assert "hazardCalloutOverlay(\n        focusedHazard," in block and "{box.text}" in block


def test_marker_handlers_wired():
    tag = _marker_open_tag()
    assert "isKeyboardFocus(e.currentTarget)" in tag and "setFocusedHazardId(h.hazard_id)" in tag
    assert "onBlur={() => setFocusedHazardId((cur) => nextFocusedHazard(cur, h.hazard_id))}" in tag
    esc = tag[tag.index("onKeyDown"):]
    assert 'e.key === "Escape" && focusedHazardId === h.hazard_id' in esc
    # 1.4.13: dismissing the callout must not also fire the document Escape (drill-out)
    assert esc.index("e.stopPropagation()") < esc.index("setFocusedHazardId(null)")
    assert "aria-describedby" not in tag


def test_marker_uses_shared_position_and_radius():
    t = _src_dw117()
    assert "const { x: hx, y: hy } = hazardMarkerPos(h.hazard_id, CANVAS_W, CANVAS_H);" in t
    assert "r={hazardRingRadius(h)}" in t
    assert "(hash * 7) % (CANVAS_H - 120)" not in t  # single source now in the lib


def test_dw115_invariants_still_hold():
    t = _src_dw117()
    assert DW115_dw117.focusable_with_child_title(t) == []
    block = t[t.index("overlays.hazard && hazards.map("):t.index("BUG-DW-056: sr-only hazard summary")]
    assert block.count(DW115_dw117.HAZARD_ARIA_LABEL) == 1
    assert DW115_dw117.HAZARD_TITLE_TEXT in block


def test_all_ui_tsx_scanner_clean():
    for p in glob.glob(os.path.join(UI_dw117, "**", "*.tsx"), recursive=True):
        assert DW115_dw117.focusable_with_child_title(_read_dw117(p)) == [], p


# --- CSS ------------------------------------------------------------------------------------

def _rule_dw117(css, selector, forced=False):
    """Body of the first rule for selector, inside or outside @media (forced-colors: active)."""
    blocks, out = [], []
    for m in re.finditer(r"@media \(forced-colors: active\) \{", css):
        depth, i = 1, m.end()
        while depth:
            depth += {"{": 1, "}": -1}.get(css[i], 0)
            i += 1
        blocks.append((m.start(), i))
    for m in re.finditer(r"(?m)^\s*" + re.escape(selector) + r"\s*\{([^}]*)\}", css):
        inside = any(a < m.start() < b for a, b in blocks)
        if inside == forced:
            out.append(m.group(1))
    assert out, (selector, forced)
    return out[0]


def _rel_lum_dw117(hexcol):
    c = [int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def test_css_base_style_matches_spec():
    css = _read_dw117(CSS_dw117)
    # BUG-DW-119: one HTML rule (box + text); font via var(--font-primary), which is Inter
    box = _rule_dw117(css, ".hazard-focus-callout")
    assert "background: #FFFFFF" in box and "border: 1px solid var(--lf-iron, #4D4D4D)" in box
    assert "font-size: 12px" in box and "font-family: var(--font-primary)" in box
    assert "color: var(--lf-iron, #4D4D4D)" in box
    assert re.search(r"--font-primary:\s*'Inter'", css)
    ratio = (1.05) / (_rel_lum_dw117("#4D4D4D") + 0.05)
    assert round(ratio, 2) == 8.45


def test_css_forced_colors():
    css = _read_dw117(CSS_dw117)
    box = _rule_dw117(css, ".hazard-focus-callout", forced=True)
    assert "background: Canvas" in box and "color: CanvasText" in box
    assert "border-color: CanvasText" in box


# --- branding -------------------------------------------------------------------------------

def test_no_legacy_brand_name_in_ui_dw117():
    hits = []
    for p in glob.glob(os.path.join(UI_dw117, "**", "*.*"), recursive=True):
        if os.path.isfile(p) and "lu" "men" in _read_dw117(p).lower():
            hits.append(p)
    assert hits == []


# ============================================================================
# Section DW118 (merged from tests/test_topology_dw118.py, P395/P378)
# ============================================================================

"""BUG-DW-118: /topology trace banner counts hops the map never draws (tier 3 endpoints).

Adds "{drawn} of {total} hops shown on this map" + Info tooltip to the desktop banner,
the mobile diversity summary and the persistent live trace announcement. Omitted when
drawn == total.

Pure helpers are evaluated with Node (TS type stripping); JSX wiring is checked statically.
Project: Lakelink Fiber - Provable Resilience Intelligence
"""



ROOT_dw118 = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
APP_dw118 = os.path.join(ROOT_dw118, "apps", "resilience-scorecard", "src", "resilience_scorecard")
UI_dw118 = os.path.join(APP_dw118, "ui")
_LIB_dw118 = os.path.join(UI_dw118, "lib", "topology-data-state.ts")
NODE_dw118 = shutil.which("node")
needs_node_dw118 = pytest.mark.skipif(NODE_dw118 is None, reason="node not installed")

# BUG-DW-120 superseded the DW-118 copy (undrawn hops are not only tier 3).
TOOLTIP_dw118 = ("This map draws only tier 1 and tier 2 sites in the selected region. Hops to customer "
           "premises, hut sites, or other regions are counted but not drawn.")
SUFFIX_dw118 = ", others go to customer, hut, or other-region sites"


def _read_dw118(*parts):
    with open(os.path.join(UI_dw118, *parts), encoding="utf-8") as f:
        return f.read()


def _node_dw118(body):
    js = (f"import * as m from {json.dumps('file://' + _LIB_dw118)};\nlet out;\n{body}\n"
          "process.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE_dw118, "--input-type=module", "-e", js],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# Fixture: 6 hops, 4 of them on conduits the map renders (C1..C4); C5 has a tier 3
# endpoint (not in the region list) and one hop has no conduit at all.
_FIXTURE = """
const hops = [
  {conduit_id: 'C1', path_type: 'working'}, {conduit_id: 'C2', path_type: 'working'},
  {conduit_id: 'C3', path_type: 'working'}, {conduit_id: 'C5', path_type: 'working'},
  {conduit_id: 'C4', path_type: 'protect'}, {conduit_id: null, path_type: 'protect'},
];
const conduits = [
  {conduit_id: 'C1', site_a_id: 'A', site_z_id: 'B'},
  {conduit_id: 'C2', site_a_id: 'B', site_z_id: 'C'},
  {conduit_id: 'C3', site_a_id: 'C', site_z_id: 'D'},
  {conduit_id: 'C4', site_a_id: 'A', site_z_id: 'D'},
  {conduit_id: 'C9', site_a_id: 'A', site_z_id: 'C'},
];
const sites = new Set(['A', 'B', 'C', 'D']);
"""


# --- known-answer helpers ----------------------------------------------------

@needs_node_dw118
def test_known_answer_4_of_6():
    out = _node_dw118(_FIXTURE + """
const hs = m.countHopsShown(hops, conduits, sites);
out = {hs, line: m.hopsShownLine(hs), spoken: m.hopsShownSpoken(hs), show: m.showHopsShown(hs)};
""")
    assert out["hs"] == {"drawn": 4, "total": 6}
    assert out["line"] == "4 of 6 hops shown on this map"
    assert out["spoken"] == "4 of 6 hops shown on this map" + SUFFIX_dw118
    assert out["show"] is True


@needs_node_dw118
def test_drawn_equals_total_renders_no_line():
    out = _node_dw118(_FIXTURE + """
const all = hops.filter((h) => h.conduit_id && h.conduit_id !== 'C5');
const hs = m.countHopsShown(all, conduits, sites);
out = {hs, line: m.hopsShownLine(hs), spoken: m.hopsShownSpoken(hs), show: m.showHopsShown(hs),
       live: m.traceLiveSummary('SVC-1', 'Fully diverse', 3, 1, hs)};
""")
    assert out["hs"] == {"drawn": 4, "total": 4}
    assert out["line"] is None and out["spoken"] is None and out["show"] is False
    assert "shown on this map" not in out["live"]


@needs_node_dw118
def test_null_and_zero_total_render_no_line():
    out = _node_dw118("""
out = [m.hopsShownLine(null), m.hopsShownLine(undefined), m.hopsShownLine({drawn: 0, total: 0}),
       m.showHopsShown(null), m.showHopsShown({drawn: 0, total: 0})];
""")
    assert out == [None, None, None, False, False]


@needs_node_dw118
def test_zero_of_n_still_has_spoken_reason():
    # BUG-DW-120 item 3: 0-of-N uses 'None of the N hops' wording; spoken form carries the reason.
    out = _node_dw118("out = [m.hopsShownLine({drawn: 0, total: 6}), m.hopsShownSpoken({drawn: 0, total: 6})];")
    assert out[0] == "None of the 6 hops are drawn on this map"
    # BUG-DW-121: 0-of-N suffix says 'they', not 'others'.
    assert out[1] == "None of the 6 hops are drawn on this map, they go to customer, hut, or other-region sites"


@needs_node_dw118
def test_conduit_without_placed_endpoint_is_not_drawn():
    # SiteGraph skips an edge when either endpoint has no position.
    out = _node_dw118(_FIXTURE + """
out = [m.countHopsShown(hops, conduits, new Set(['A', 'B', 'C'])),
       m.countHopsShown(hops, conduits, null)];
""")
    assert out[0] == {"drawn": 2, "total": 6}   # C3 (C-D) and C4 (A-D) lose site D
    assert out[1] == {"drawn": 4, "total": 6}   # no site filter: conduit list only


@needs_node_dw118
def test_counts_use_en_us_grouping_like_formatcount():
    out = _node_dw118("out = m.hopsShownLine({drawn: 33518, total: 54572});")
    assert out == "33,518 of 54,572 hops shown on this map"


@needs_node_dw118
def test_tooltip_copy_verbatim():
    assert _node_dw118("out = m.HOPS_SHOWN_TOOLTIP;") == TOOLTIP_dw118


# --- live announcement (item 4) ----------------------------------------------

@needs_node_dw118
def test_live_summary_includes_sentence_once():
    out = _node_dw118(_FIXTURE + """
const hs = m.countHopsShown(hops, conduits, sites);
out = m.traceStatusText({mode: 'live', serviceId: 'SVC-00001', busy: false, retryFeedback: null,
  diversityLabel: 'Partially diverse', workingHops: 4, protectHops: 2, hopsShown: hs});
""")
    assert out == ("SVC-00001 traced: Partially diverse, 4 working hops, 2 protect hops. "
                   "4 of 6 hops shown on this map" + SUFFIX_dw118 + ".")
    assert out.count("shown on this map") == 1


@needs_node_dw118
def test_live_summary_unchanged_without_hops_shown():
    out = _node_dw118("""
const a = m.traceLiveSummary('SVC-1', 'Fully diverse', 3, 1);
const b = m.traceStatusText({mode: 'live', serviceId: 'SVC-1', busy: false, retryFeedback: null,
  diversityLabel: 'Fully diverse', workingHops: 3, protectHops: 1});
out = [a, b];
""")
    assert out == ["SVC-1 traced: Fully diverse, 3 working hops, 1 protect hop."] * 2


@needs_node_dw118
def test_non_live_modes_never_mention_hops_shown():
    out = _node_dw118("""
const hs = {drawn: 1, total: 6};
out = ['unavailable', 'not_found', 'auth_expired', 'pending'].map((mode) => m.traceStatusText({
  mode, serviceId: 'SVC-1', busy: false, retryFeedback: null, diversityLabel: 'x',
  workingHops: 3, protectHops: 3, hopsShown: hs}));
""")
    assert all("shown on this map" not in s for s in out)


# --- JSX wiring (static) -----------------------------------------------------

def _fn_body(src, name):
    i = src.index(f"function {name}(")
    j = src.find("\nfunction ", i + 1)
    return src[i:j if j != -1 else len(src)]


def test_note_always_renders_info_tooltip_with_spec_copy():
    body = _fn_body(_read_dw118("routes", "topology.tsx"), "HopsShownNote")
    assert "<InfoTooltip label={spoken} text={HOPS_SHOWN_TOOLTIP} />" in body
    assert "{line}" in body and 'className="path-trace-hops-shown"' in body


def test_banner_and_mobile_render_note_only_when_hops_hidden():
    src = _read_dw118("routes", "topology.tsx")
    guard = "{showHopsShown(hopsShown) && <HopsShownNote hopsShown={hopsShown} />}"
    assert guard in _fn_body(src, "PathTraceBanner")
    assert guard in _fn_body(src, "MobileTreeView")
    assert src.count("<HopsShownNote ") == 2


def test_page_passes_one_hops_shown_to_banner_mobile_and_status():
    page = _fn_body(_read_dw118("routes", "topology.tsx"), "TopologyPage")
    assert "countHopsShown(pathHops, visibleConduits, siteIds)" in page
    assert "if (!selectedRegion || loading || pathHops.length === 0) return null;" in page
    assert page.count("hopsShown={hopsShown}") == 2      # PathTraceBanner + MobileTreeView
    status = page[page.index("traceStatusText({"):]
    assert "hopsShown," in status[: status.index("})}")]


def test_css_iron_no_new_colour():
    css = _read_dw118("styles", "lakelink-theme.css")
    m = re.search(r"(?m)^\.path-trace-hops-shown \{([^}]*)\}", css)
    assert m, "missing .path-trace-hops-shown rule"
    rule = m.group(1)
    assert "color: var(--lf-iron, #4D4D4D);" in rule
    assert set(re.findall(r"#[0-9A-Fa-f]{3,6}\b", rule)) == {"#4D4D4D"}


def test_no_retired_brand_name_in_ui_or_backend():
    hits = []
    for base in (UI_dw118, os.path.join(APP_dw118, "backend")):
        for dp, _, fs in os.walk(base):
            for f in fs:
                if f.endswith((".ts", ".tsx", ".css", ".py")):
                    p = os.path.join(dp, f)
                    with open(p, encoding="utf-8", errors="ignore") as fh:
                        if "lu" "men" in fh.read().lower():
                            hits.append(p)
    assert hits == []


# ============================================================================
# Section DW119 (merged from tests/test_topology_dw119.py, P395/P378)
# ============================================================================

"""BUG-DW-119: hazard focus callout holds the 12px floor + no stale callout after overlay toggle.

(1) The callout is an HTML overlay in .topo-canvas-wrap (wrap CSS px), not SVG text in the
    1200x600 viewBox, so its font never scales with the canvas width.
(2) Overlay off -> on without refocus renders no callout (effect clears the id, and the
    render-time guard ignores an id that is not document.activeElement).
(3) No literal 'Inter' in the callout CSS: var(--font-primary).
Pure helpers run with Node (>= 22 strips TS types); JSX/CSS are checked statically.
Project: Lakelink Fiber - Provable Resilience Intelligence
"""



HERE_dw119 = os.path.dirname(__file__)
UI_dw119 = os.path.abspath(os.path.join(
    HERE_dw119, os.pardir, "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui"))
TOPOLOGY_dw119 = os.path.join(UI_dw119, "routes", "topology.tsx")
CSS_dw119 = os.path.join(UI_dw119, "styles", "lakelink-theme.css")
_LIB_dw119 = os.path.join(UI_dw119, "lib", "hazard-callout.ts")
NODE_dw119 = shutil.which("node")
needs_node_dw119 = pytest.mark.skipif(NODE_dw119 is None, reason="node not installed")
VB_W, VB_H = 1200, 600
WRAP_MIN_H = 500  # .topo-canvas-wrap min-height and the SVG minHeight


def _load(name):
    spec = importlib.util.spec_from_file_location(f"_{name}_for_dw119", os.path.join(HERE_dw119, f"{name}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


DW115_dw119 = _DW115_SECTION  # was: path-load of test_topology_dw115.py (merged above)


def _read_dw119(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _node_dw119(body):
    js = (f"import * as m from {json.dumps('file://' + _LIB_dw119)};\nlet out;\n{body}\n"
          "process.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE_dw119, "--input-type=module", "-e", js],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _hazard_dw119(**kw):
    h = dict(hazard_id="HZ-0001", hazard_type="severe_weather", name="Derecho Line",
             severity="high", direct_impact_spans=3, near_impact_spans=12)
    h.update(kw)
    return h


def _meet(w, h):
    """Independent xMidYMid-meet model (python) for the svg box w x h."""
    s = min(w / VB_W, h / VB_H)
    return {"scale": s, "ox": (w - VB_W * s) / 2, "oy": (h - VB_H * s) / 2}


# --- (1) 12px floor -------------------------------------------------------------------------

@needs_node_dw119
@pytest.mark.parametrize("wrap_w", [736, 960, 1200, 1600])
def test_overlay_font_is_12px_at_any_canvas_width(wrap_w):
    wrap_h = max(WRAP_MIN_H, wrap_w / 2)
    out = _node_dw119(f"const map = m.meetViewBoxMap({wrap_w}, {wrap_h}, {VB_W}, {VB_H});\n"
                f"out = m.hazardCalloutOverlay({json.dumps(_hazard_dw119())}, map, {wrap_w}, {wrap_h}, {VB_W}, {VB_H});")
    assert out["fontPx"] == 12
    assert out["height"] == 12 + 2 * 8  # box metrics are CSS px too, never scaled


def test_old_svg_scaled_text_was_below_floor_known_answer():
    # Documents the defect: 12 viewBox units on a 736px-wide canvas.
    assert round(12 * _meet(736, WRAP_MIN_H)["scale"], 1) == 7.4


def test_callout_is_html_after_svg_not_svg_text():
    t = _read_dw119(TOPOLOGY_dw119)
    assert t.count('className="hazard-focus-callout"') == 1
    i = t.index('className="hazard-focus-callout"')
    assert t.rindex("<div", 0, i) > t.rindex("</svg>", 0, i)  # a div, after the svg closes
    for gone in ("hazard-focus-callout-box", "hazard-focus-callout-text", "hazardCalloutBox("):
        assert gone not in t, gone
    block = t[t.rindex("{focusedHazard && calloutFrame && (", 0, i):t.index("</>", i)]
    assert "style={{ left: box.x, top: box.y, width: box.width, height: box.height, fontSize: box.fontPx }}" in block


def test_css_font_is_absolute_12px_and_overlay_positioned():
    css = _read_dw119(CSS_dw119)
    m = re.search(r"(?m)^\.hazard-focus-callout\s*\{([^}]*)\}", css)
    body = m.group(1)
    assert "position: absolute" in body and "font-size: 12px" in body
    assert "font-family: var(--font-primary)" in body
    assert "'Inter'" not in body  # (3) no literal font
    wrap = re.search(r"(?m)^\.topo-canvas-wrap\s*\{([^}]*)\}", css).group(1)
    assert "position: relative" in wrap  # containing block of the overlay


@needs_node_dw119
def test_meet_map_matches_independent_model():
    sizes = [(736, 500), (960, 500), (1200, 600), (1600, 800), (1000, 900)]
    out = _node_dw119(f"out = {json.dumps(sizes)}.map(([w, h]) => m.meetViewBoxMap(w, h, {VB_W}, {VB_H}));")
    for (w, h), got in zip(sizes, out):
        exp = _meet(w, h)
        for k in exp:
            assert got[k] == pytest.approx(exp[k]), (w, h, k)
    # 736x500 letterboxes vertically: percentage-of-wrap placement would be 66px off.
    assert out[0]["oy"] == pytest.approx(66.0)


@needs_node_dw119
def test_view_box_to_wrap_known_answer():
    out = _node_dw119("out = m.viewBoxToWrap({a: 0.5, e: 340, f: 216}, {left: 240, top: 150}, 1, 1);")
    assert out == {"scale": 0.5, "ox": 99, "oy": 65}


@needs_node_dw119
def test_identity_map_reproduces_dw117_geometry():
    hz = [_hazard_dw119(hazard_id=i) for i in ("HZ-0001", "WF-2026-CA-117", "FL-9", "DIG-811-000042")]
    out = _node_dw119(
        f"const hz = {json.dumps(hz)};\nconst id = {{scale: 1, ox: 0, oy: 0}};\n"
        f"out = hz.map((h) => {{ const p = m.hazardMarkerPos(h.hazard_id, {VB_W}, {VB_H});"
        f" const a = m.hazardCalloutBox(p.x, p.y, m.hazardRingRadius(h), m.hazardCalloutText(h), {VB_W}, {VB_H});"
        f" const b = m.hazardCalloutOverlay(h, id, {VB_W}, {VB_H}, {VB_W}, {VB_H});"
        " delete b.fontPx; return [a, b]; });")
    for a, b in out:
        assert a == b


RING_EXTENT_dw119, GAP, STROKE_HALF_dw119, LABEL_BOTTOM_dw119, MARGIN = 4, 4, 1.5, 33, 4


@needs_node_dw119
@pytest.mark.parametrize("wrap_w,wrap_h", [(736, 500), (960, 500), (1200, 600), (1600, 800)])
def test_overlay_clear_of_scaled_marker_and_inside_wrap(wrap_w, wrap_h):
    ids = [f"HZ-{i:04d}" for i in range(0, 400, 7)] + ["WF-2026-CA-117", "x" * 120]
    hz = [_hazard_dw119(hazard_id=i, direct_impact_spans=(n % 2) * 3) for n, i in enumerate(ids)]
    out = _node_dw119(
        f"const map = m.meetViewBoxMap({wrap_w}, {wrap_h}, {VB_W}, {VB_H});\n"
        f"out = {json.dumps(hz)}.map((h) => [m.hazardMarkerPos(h.hazard_id, {VB_W}, {VB_H}),"
        f" m.hazardRingRadius(h), m.hazardCalloutOverlay(h, map, {wrap_w}, {wrap_h}, {VB_W}, {VB_H})]);")
    mp = _meet(wrap_w, wrap_h)
    s = mp["scale"]
    for pos, r, b in out:
        cy = mp["oy"] + pos["y"] * s
        top = cy - (r + STROKE_HALF_dw119) * s - RING_EXTENT_dw119
        bottom = cy + max(r + STROKE_HALF_dw119, LABEL_BOTTOM_dw119) * s + RING_EXTENT_dw119
        assert b["x"] >= MARGIN and b["y"] >= MARGIN
        assert b["x"] + b["width"] <= wrap_w - MARGIN and b["y"] + b["height"] <= wrap_h - MARGIN
        assert b["y"] + b["height"] <= top or b["y"] >= bottom, (pos, r, b)


@needs_node_dw119
def test_overlay_box_clamped_to_narrow_wrap():
    b = _node_dw119(f"const map = m.meetViewBoxMap(736, 500, {VB_W}, {VB_H});\n"
              f"out = m.hazardCalloutOverlay({json.dumps(_hazard_dw119(name='N' * 300))}, map, 736, 500, {VB_W}, {VB_H});")
    assert b["text"].endswith("\u2026")
    assert 4 <= b["x"] and b["x"] + b["width"] <= 736 - 4


# --- (2) stale focus ------------------------------------------------------------------------

@needs_node_dw119
def test_focused_hazard_ignores_id_that_is_not_active_element():
    hz = [_hazard_dw119(hazard_id="A"), _hazard_dw119(hazard_id="B")]
    out = _node_dw119(f"const hz = {json.dumps(hz)};\nout = ["
                "m.focusedHazardFor(hz, 'A', true, 'A')?.hazard_id ?? null,"
                "m.focusedHazardFor(hz, 'A', true, null),"   # focus on <body> after toggle
                "m.focusedHazardFor(hz, 'A', true, 'B'),"
                "m.focusedHazardFor(hz, 'A', true)?.hazard_id ?? null,"  # guard omitted: DW-117 behaviour
                "m.focusedHazardFor(hz, 'A', false, 'A')];")
    assert out == ["A", None, None, "A", None]


@needs_node_dw119
def test_active_hazard_id_of():
    out = _node_dw119("const el = (v) => ({activeElement: {getAttribute: (n) => n === 'data-hazard-id' ? v : 'x'}});\n"
                "out = [m.activeHazardIdOf(el('A')), m.activeHazardIdOf(el(null)),"
                " m.activeHazardIdOf({activeElement: null}), m.activeHazardIdOf({activeElement: {}}),"
                " m.activeHazardIdOf(null)];")
    assert out == ["A", None, None, None, None]


@needs_node_dw119
def test_overlay_off_then_on_without_refocus_renders_no_callout():
    """Simulate: focus A, press 'h' (markers unmount, no blur), press 'h' again (hazards refetched)."""
    hz = [_hazard_dw119(hazard_id="A")]
    out = _node_dw119(
        f"const hz = {json.dumps(hz)};\n"
        "let focusedId = 'A'; let active = 'A'; const r = [];\n"
        "r.push(m.focusedHazardFor(hz, focusedId, true, active)?.hazard_id ?? null);\n"
        "active = null;  /* marker removed, focus falls to <body>, no onBlur */\n"
        "r.push(m.focusedHazardFor([], focusedId, false, active));\n"
        "/* re-enable without the effect clearing the id: the render guard alone suppresses it */\n"
        "r.push(m.focusedHazardFor(hz, focusedId, true, active));\n"
        "/* with the effect (overlay off -> setFocusedHazardId(null)) */\n"
        "focusedId = null; r.push(m.focusedHazardFor(hz, focusedId, true, active));\n"
        "out = r;")
    assert out == ["A", None, None, None]


def test_jsx_wires_guard_and_clear_effect():
    t = _read_dw119(TOPOLOGY_dw119)
    assert re.search(r"focusedHazardFor\(\s*hazards,\s*focusedHazardId,\s*overlays\.hazard,\s*"
                     r"activeHazardIdOf\(typeof document !== \"undefined\" \? document : null\),\s*\)", t)
    assert re.search(r"useEffect\(\(\) => \{\s*if \(!overlays\.hazard\) setFocusedHazardId\(null\);\s*\}, "
                     r"\[overlays\.hazard\]\);", t)
    tag = t[t.index('className="hazard-overlay-marker"'):t.index("{/* Proximity ring */}")]
    assert "data-hazard-id={h.hazard_id}" in tag  # what activeHazardIdOf reads


def test_jsx_measures_with_ctm_and_resize():
    t = _read_dw119(TOPOLOGY_dw119)
    assert "ref={svgRef}" in t and "svg.getScreenCTM()" in t
    assert "viewBoxToWrap(ctm, wr, wrap.clientLeft, wrap.clientTop)" in t
    assert "new ResizeObserver(measure)" in t and "ro?.disconnect()" in t
    assert 'window.removeEventListener("resize", measure)' in t


# --- (c) DW-115 invariants, aria-label byte-identical; (d) branding -------------------------

def test_dw115_scanner_clean_and_aria_label_identical():
    t = _read_dw119(TOPOLOGY_dw119)
    block = t[t.index("overlays.hazard && hazards.map("):t.index("BUG-DW-056: sr-only hazard summary")]
    assert block.count(DW115_dw119.HAZARD_ARIA_LABEL) == 1
    for p in glob.glob(os.path.join(UI_dw119, "**", "*.tsx"), recursive=True):
        assert DW115_dw119.focusable_with_child_title(_read_dw119(p)) == [], p


def test_no_legacy_brand_name_in_ui_dw119():
    hits = [p for p in glob.glob(os.path.join(UI_dw119, "**", "*.*"), recursive=True)
            if os.path.isfile(p) and "lu" "men" in _read_dw119(p).lower()]
    assert hits == []


# ============================================================================
# Section DW120 (merged from tests/test_topology_dw120.py, P395/P378)
# ============================================================================

"""BUG-DW-120: /topology hops-shown copy must not attribute every undrawn hop to tier 3.

Live check (@designer S65): undrawn hops are 39% tier 3, 37% out of region, 24% customer
premise with no tier. Copy now names all three causes; 0-of-N reads 'None of the N hops'.
countHopsShown (the drawn definition) is unchanged.
Project: Lakelink Fiber - Provable Resilience Intelligence
"""



ROOT_dw120 = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
APP_dw120 = os.path.join(ROOT_dw120, "apps", "resilience-scorecard", "src", "resilience_scorecard")
UI_dw120 = os.path.join(APP_dw120, "ui")
_LIB_dw120 = os.path.join(UI_dw120, "lib", "topology-data-state.ts")
NODE_dw120 = shutil.which("node")
needs_node_dw120 = pytest.mark.skipif(NODE_dw120 is None, reason="node not installed")

TOOLTIP_dw120 = ("This map draws only tier 1 and tier 2 sites in the selected region. Hops to customer "
           "premises, hut sites, or other regions are counted but not drawn.")
SUFFIX_dw120 = ", others go to customer, hut, or other-region sites"
# BUG-DW-121: drawn == 0 && total > 1 uses 'they', never 'others'.
NONE_MANY_SUFFIX = ", they go to customer, hut, or other-region sites"


def _node_dw120(body):
    js = (f"import * as m from {json.dumps('file://' + _LIB_dw120)};\nlet out;\n{body}\n"
          "process.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE_dw120, "--input-type=module", "-e", js],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# SVC-00001 on the Central map (designer live check): 6 hops, none drawn.
# hop 1 and 6 end at tier 3 sites, hops 2/3/5 cross into East/West, hop 4 ends at a
# customer premise with no tier. None of those conduits/sites are in the Central render.
_SVC1_CENTRAL = """
const hops = [
  {conduit_id: 'CDT-T3-A'}, {conduit_id: 'CDT-EAST-1'}, {conduit_id: 'CDT-WEST-1'},
  {conduit_id: 'CDT-MT-1039'}, {conduit_id: 'CDT-EAST-2'}, {conduit_id: 'CDT-T3-B'},
];
const conduits = [
  {conduit_id: 'CDT-C-1', site_a_id: 'CO-1', site_z_id: 'CO-2'},
  {conduit_id: 'CDT-C-2', site_a_id: 'CO-2', site_z_id: 'CO-3'},
];
const sites = new Set(['CO-1', 'CO-2', 'CO-3']);
const hs = m.countHopsShown(hops, conduits, sites);
"""


@needs_node_dw120
def test_tooltip_names_all_three_causes():
    tip = _node_dw120("out = m.HOPS_SHOWN_TOOLTIP;")
    assert tip == TOOLTIP_dw120
    for cause in ("customer premises", "hut sites", "other regions"):
        assert cause in tip


@needs_node_dw120
def test_spoken_suffix_exported_and_used():
    out = _node_dw120("out = [m.HOPS_SHOWN_SPOKEN_SUFFIX, m.hopsShownSpoken({drawn: 2, total: 5})];")
    assert out[0] == SUFFIX_dw120
    assert out[1] == "2 of 5 hops shown on this map" + SUFFIX_dw120


@needs_node_dw120
def test_svc00001_central_zero_of_six():
    out = _node_dw120(_SVC1_CENTRAL + """
out = {hs, show: m.showHopsShown(hs), line: m.hopsShownLine(hs), spoken: m.hopsShownSpoken(hs)};
""")
    assert out["hs"] == {"drawn": 0, "total": 6}
    assert out["show"] is True          # the note (and its Info tooltip) still renders
    assert out["line"] == "None of the 6 hops are drawn on this map"
    assert out["spoken"] == "None of the 6 hops are drawn on this map" + NONE_MANY_SUFFIX


@needs_node_dw120
def test_zero_of_n_live_summary_has_sentence_once():
    out = _node_dw120(_SVC1_CENTRAL + """
out = m.traceStatusText({mode: 'live', serviceId: 'SVC-00001', busy: false, retryFeedback: null,
  diversityLabel: 'Partially diverse', workingHops: 4, protectHops: 2, hopsShown: hs});
""")
    assert out == ("SVC-00001 traced: Partially diverse, 4 working hops, 2 protect hops. "
                   "None of the 6 hops are drawn on this map" + NONE_MANY_SUFFIX + ".")
    assert out.count("hops are drawn on this map") == 1
    assert "0 of 6" not in out


@needs_node_dw120
def test_grouping_in_zero_of_n():
    assert _node_dw120("out = m.hopsShownLine({drawn: 0, total: 54572});") == \
        "None of the 54,572 hops are drawn on this map"


@needs_node_dw120
def test_no_copy_attributes_undrawn_hops_to_tier_3_only():
    out = _node_dw120("""
out = [m.HOPS_SHOWN_TOOLTIP, m.hopsShownSpoken({drawn: 4, total: 6}),
       m.hopsShownSpoken({drawn: 0, total: 6})];
""")
    for s in out:
        assert "tier 3" not in s
        assert "pass through" not in s


@needs_node_dw120
def test_count_hops_shown_definition_unchanged():
    # Item 4: drawn = conduit rendered AND both endpoints placed.
    out = _node_dw120("""
const hops = [{conduit_id: 'A'}, {conduit_id: 'B'}, {conduit_id: null}, {conduit_id: 'Z'}];
const conduits = [{conduit_id: 'A', site_a_id: 's1', site_z_id: 's2'},
                  {conduit_id: 'B', site_a_id: 's2', site_z_id: 's9'}];
out = [m.countHopsShown(hops, conduits, new Set(['s1', 's2'])), m.countHopsShown(hops, conduits, null)];
""")
    assert out == [{"drawn": 1, "total": 4}, {"drawn": 2, "total": 4}]


def test_no_retired_brand_name_in_ui():
    hits = []
    for dp, _, fs in os.walk(UI_dw120):
        for f in fs:
            if f.endswith((".ts", ".tsx", ".css")):
                p = os.path.join(dp, f)
                with open(p, encoding="utf-8", errors="ignore") as fh:
                    if "lu" "men" in fh.read().lower():
                        hits.append(p)
    assert hits == []


# ============================================================================
# Section DW121 (merged from tests/test_topology_dw121.py, P395/P378)
# ============================================================================

"""BUG-DW-121: hops-shown copy number agreement and 0-case suffix.

(a) 0 of 1  -> 'The 1 hop is not drawn on this map' + ', it goes to a customer, hut, or other-region site'
(b) 0 of N  -> 'None of the N hops are drawn on this map' + ', they go to customer, hut, or other-region sites'
(c) drawn>0 -> unchanged (', others go to ...')
Tooltip, showHopsShown and countHopsShown are unchanged.
Project: Lakelink Fiber - Provable Resilience Intelligence
"""



ROOT_dw121 = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
UI_dw121 = os.path.join(ROOT_dw121, "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui")
_LIB_dw121 = os.path.join(UI_dw121, "lib", "topology-data-state.ts")
NODE_dw121 = shutil.which("node")
needs_node_dw121 = pytest.mark.skipif(NODE_dw121 is None, reason="node not installed")

OTHERS = ", others go to customer, hut, or other-region sites"
NONE_ONE = ", it goes to a customer, hut, or other-region site"
NONE_MANY = ", they go to customer, hut, or other-region sites"
TOOLTIP_dw121 = ("This map draws only tier 1 and tier 2 sites in the selected region. Hops to customer "
           "premises, hut sites, or other regions are counted but not drawn.")


def _node_dw121(body):
    js = (f"import * as m from {json.dumps('file://' + _LIB_dw121)};\nlet out;\n{body}\n"
          "process.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE_dw121, "--input-type=module", "-e", js],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _case(drawn, total, working, protect):
    return _node_dw121(f"""
const hs = {{drawn: {drawn}, total: {total}}};
out = {{
  line: m.hopsShownLine(hs),
  spoken: m.hopsShownSpoken(hs),
  live: m.traceLiveSummary('SVC-00042', 'Partially diverse', {working}, {protect}, hs),
  status: m.traceStatusText({{mode: 'live', serviceId: 'SVC-00042', busy: false, retryFeedback: null,
    diversityLabel: 'Partially diverse', workingHops: {working}, protectHops: {protect}, hopsShown: hs}}),
}};
""")


def _assert_once_one_period(text, line):
    assert text.count(line) == 1
    assert text.endswith(".") and not text.endswith("..")
    assert " 1 hops" not in text


@needs_node_dw121
def test_suffix_constants_exported():
    out = _node_dw121("out = [m.HOPS_SHOWN_SPOKEN_SUFFIX, m.HOPS_SHOWN_SPOKEN_SUFFIX_NONE_ONE, "
                "m.HOPS_SHOWN_SPOKEN_SUFFIX_NONE_MANY, m.HOPS_SHOWN_TOOLTIP];")
    assert out == [OTHERS, NONE_ONE, NONE_MANY, TOOLTIP_dw121]


@needs_node_dw121
def test_zero_of_one_singular():
    out = _case(0, 1, 1, 0)
    line = "The 1 hop is not drawn on this map"
    assert out["line"] == line
    assert out["spoken"] == line + NONE_ONE
    assert out["live"] == ("SVC-00042 traced: Partially diverse, 1 working hop, no protect path. "
                           + line + NONE_ONE + ".")
    assert out["status"] == out["live"]
    for t in out.values():
        assert "others" not in t
        assert "1 hops" not in t
    _assert_once_one_period(out["live"], line)


@needs_node_dw121
def test_zero_of_six_plural_no_others():
    out = _case(0, 6, 4, 2)
    line = "None of the 6 hops are drawn on this map"
    assert out["line"] == line
    assert out["spoken"] == line + NONE_MANY
    assert out["live"] == ("SVC-00042 traced: Partially diverse, 4 working hops, 2 protect hops. "
                           + line + NONE_MANY + ".")
    assert "others" not in out["spoken"] and "others" not in out["live"]
    _assert_once_one_period(out["live"], line)


@needs_node_dw121
def test_four_of_six_unchanged():
    out = _case(4, 6, 4, 2)
    line = "4 of 6 hops shown on this map"
    assert out["line"] == line
    assert out["spoken"] == line + OTHERS
    assert out["live"].endswith(line + OTHERS + ".")
    _assert_once_one_period(out["live"], line)


@needs_node_dw121
def test_zero_of_1234_formatted():
    out = _case(0, 1234, 1000, 234)
    line = "None of the 1,234 hops are drawn on this map"
    assert out["line"] == line
    assert out["spoken"] == line + NONE_MANY
    assert "1234" not in out["live"]
    _assert_once_one_period(out["live"], line)


@needs_node_dw121
def test_show_and_count_unchanged():
    out = _node_dw121("""
out = [m.showHopsShown({drawn: 0, total: 1}), m.showHopsShown({drawn: 1, total: 1}),
       m.hopsShownLine({drawn: 1, total: 1}), m.hopsShownSpoken({drawn: 0, total: 0}),
       m.countHopsShown([{conduit_id: 'A'}], [{conduit_id: 'B', site_a_id: 'x', site_z_id: 'y'}], null)];
""")
    assert out == [True, False, None, None, {"drawn": 0, "total": 1}]


def test_no_brand_leak_in_ui():
    hits = []
    for p in glob.glob(os.path.join(UI_dw121, "**", "*.*"), recursive=True):
        if os.path.isfile(p) and p.endswith((".ts", ".tsx", ".css")):
            with open(p, encoding="utf-8") as f:
                if re.search("lu" "men", f.read(), re.I):
                    hits.append(p)
    assert hits == []


# ============================================================================
# Section DW132 (merged from tests/test_topology_dw132.py, P395/P378)
# ============================================================================

"""BUG-DW-132: SiteGraph CLLI labels must never overlap after DW-131 counter-scaling.

Known answers (9-char CLLI, 10 px floor, SiteGraph 1200x600 viewBox, wrap height
max(500, width/2), i.e. the designer's scales 0.613 / 0.8 / 1.0):
  736 px  -> scale 0.6133, font 16.30 VB, width 88.0 VB  -> hidden at spacing 60 / 61.1
  960 px  -> scale 0.8,    font 12.5 VB,  width 67.5 VB  -> hidden at spacing 60 / 61.1
  1200 px -> scale 1.0,    font 10 VB,    width 54.0 VB  -> shown  (54 <= 56 and <= 57.1)
"""


ROOT_dw132 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI_dw132 = os.path.join(ROOT_dw132, "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui")
LIB_DIR_dw132 = os.path.join(UI_dw132, "lib")
TOPOLOGY_dw132 = os.path.join(UI_dw132, "routes", "topology.tsx")


def _node_ts_dw132(code: str):
    r = subprocess.run(
        ["node", "--experimental-strip-types", "-e", code],
        capture_output=True, text=True, timeout=20, cwd=LIB_DIR_dw132,
    )
    if r.returncode != 0:
        raise RuntimeError(r.stderr)
    return json.loads(r.stdout.strip().splitlines()[-1])


def _src_dw132():
    with open(TOPOLOGY_dw132, encoding="utf-8") as f:
        return f.read()


def _h(width_px: int) -> float:
    return max(500, width_px / 2)


def _scale(width_px: int) -> float:
    return min(width_px / 1200, _h(width_px) / 600)


def _font(width_px: int) -> float:
    return max(10, 10 / _scale(width_px))


@pytest.mark.parametrize("width,spacing,expected", [
    (736, 60, False), (960, 60, False), (1200, 60, True),
    (736, 1100 / 18, False), (960, 1100 / 18, False), (1200, 1100 / 18, True),
])
def test_show_clli_label_known_answers(width, spacing, expected):
    out = _node_ts_dw132(textwrap.dedent(f"""\
        import {{ showClliLabel, clliLabelWidth, scaledFontSize, svgScale }} from './svg-label-scale.ts';
        const fs = scaledFontSize(10, svgScale({width}, {_h(width)}));
        console.log(JSON.stringify({{ show: showClliLabel(9, fs, {spacing}), w: clliLabelWidth(9, fs), fs }}));
    """))
    assert out["show"] is expected
    assert out["fs"] == pytest.approx(_font(width))
    assert out["w"] == pytest.approx(9 * 0.6 * _font(width))
    assert out["fs"] * _scale(width) >= 10 - 1e-9  # 10 px floor kept


def _row_ids(width, n, priority):
    return _node_ts_dw132(textwrap.dedent(f"""\
        import {{ clliLabelIds, clliLabelWidth, scaledFontSize, svgScale, CLLI_LABEL_GAP }} from './svg-label-scale.ts';
        import {{ rowSpacing }} from './site-graph-layout.ts';
        const n = {n};
        const sp = rowSpacing(n, 'tier_1');
        const row = [];
        for (let i = 0; i < n; i++) row.push({{ id: 'S' + i, x: 50 + i * sp + sp / 2, len: 9 }});
        const fs = scaledFontSize(10, svgScale({width}, {_h(width)}));
        const ids = [...clliLabelIds(row, fs, sp, {json.dumps(priority)})];
        const shown = row.filter((s) => ids.includes(s.id));
        let overlaps = 0;
        for (let a = 0; a < shown.length; a++) for (let b = a + 1; b < shown.length; b++) {{
          const min = clliLabelWidth(9, fs) + CLLI_LABEL_GAP;
          if (Math.abs(shown[a].x - shown[b].x) < min) overlaps++;
        }}
        console.log(JSON.stringify({{ ids: shown.map((s) => s.id), overlaps, sp }}));
    """))


@pytest.mark.parametrize("width", [736, 960, 1200])
@pytest.mark.parametrize("priority", [[], ["S3", "S4", "S5"], ["S0", "S1", "S2", "S3", "S17"]])
def test_no_rendered_pair_overlaps(width, priority):
    out = _row_ids(width, 18, priority)
    assert out["overlaps"] == 0
    assert out["sp"] == pytest.approx(1100 / 18)


def test_wide_canvas_shows_every_label():
    assert len(_row_ids(1200, 18, [])["ids"]) == 18


def test_letterboxed_1200x500_hides_labels():
    # 1200x500 wrap -> scale 0.833, font 12 VB, width 64.8 > 57.1: labels would overlap
    out = _node_ts_dw132(
        "import { showClliLabel, scaledFontSize, svgScale } from './svg-label-scale.ts';\n"
        "console.log(JSON.stringify(showClliLabel(9, scaledFontSize(10, svgScale(1200, 500)), 1100 / 18)));"
    )
    assert out is False


@pytest.mark.parametrize("width", [736, 960])
def test_narrow_canvas_only_priority_labels(width):
    assert _row_ids(width, 18, [])["ids"] == []
    # selected first: always drawn; adjacent on-path S4 would overlap S3 so is skipped; S5 fits
    out = _row_ids(width, 18, ["S3", "S4", "S5"])
    assert "S3" in out["ids"] and "S4" not in out["ids"]
    assert out["ids"] == ["S3", "S5"]


def test_selected_wins_over_neighbour():
    out = _row_ids(736, 18, ["S4", "S3"])
    assert "S4" in out["ids"] and "S3" not in out["ids"]


def test_ignores_unknown_and_null_priority_ids():
    out = _row_ids(736, 18, [None, "ZZ", "S2", "S2"])
    assert out["ids"] == ["S2"]


def test_topology_wires_clli_helper():
    s = _src_dw132()
    assert "clliLabelIds," in s and "rowSpacing," in s
    assert 'rowSpacing(row.length, "tier_1")' in s
    assert "[selectedSiteId, focusedSiteId, ...onPath]" in s
    assert "const clliFontSize = scaledFontSize(10, canvasScale);" in s  # floor kept
    assert "isT1 && clliShown.has(s.site_id) && (" in s
    assert "onFocus={() => setFocusedSiteId(s.site_id)}" in s


def test_clli_kept_in_title_and_name():
    s = _src_dw132()
    i = s.index('className={`topo-site-node')
    head = s[s.rfind("return (", 0, i):i]
    assert '<g key={s.site_id} role="none">' in head
    assert "<title>{`${s.site_name} (${clliText})`}</title>" in head
    assert "${clliSpoken})" in s
    # the focusable button itself still carries no child <title> (DW-100 / DW-115 rule)
    btn = s[i:s.index("</g>", i)]
    assert "<title" not in btn


def test_no_brand_regression():
    lib = open(os.path.join(LIB_DIR_dw132, "svg-label-scale.ts"), encoding="utf-8").read()
    assert not re.search("lu" "men", lib + _src_dw132(), re.I)


# ============================================================================
# Section DW133 (merged from tests/test_topology_dw133.py, P395/P378)
# ============================================================================

"""
BUG-DW-133: SiteGraph drill-in clipped most T1/T2 sites off the 1200 viewBox while they
stayed keyboard-focusable.

Fix (designer option 2): per-tier cap (T1 18, T2 22) with pinned sites first, then
conduit_count desc; hidden sites are not rendered; visible 'Showing N of M' note plus a
'Show all sites' list.

Acceptance:
  (a) fixture 171 T1 + 76 T2: every rendered position inside [r, 1200 - r] (and y in [r, 600 - r])
  (b) tab-order count (rendered focusable nodes) == visible count == positions placed
  (c) live region sizes (Central/East/Southeast/West) all fit
  (d) pinned sites always drawn when the row can hold them; most connected first otherwise
  (e) visible copy + svg name reflect what is drawn; unchanged wording when nothing is hidden
  (f) source wiring: SiteGraph renders siteCap.visible only; old layoutSites removed
  (g) no 'lu""" """men' in new/changed files
"""


PROJECT = "/Workspace/Users/stephen.hage@databricks.com/provable-resilience-intelligence"
UI_DIR = os.path.join(PROJECT, "apps/resilience-scorecard/src/resilience_scorecard/ui")
LIB_DIR_dw133 = os.path.join(UI_DIR, "lib")
LAYOUT_PATH = os.path.join(LIB_DIR_dw133, "site-graph-layout.ts")
TOPOLOGY_PATH = os.path.join(UI_DIR, "routes/topology.tsx")
CSS_PATH = os.path.join(UI_DIR, "styles/lakelink-theme.css")

CANVAS_W_dw133, CANVAS_H_dw133 = 1200, 600
R_T1, R_T2 = 20, 14


def _read_dw133(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def _node_ts_dw133(code: str):
    r = subprocess.run(
        ["node", "--experimental-strip-types", "-e", code],
        capture_output=True, text=True, timeout=20, cwd=LIB_DIR_dw133,
    )
    if r.returncode != 0:
        raise RuntimeError(r.stderr)
    return json.loads(r.stdout.strip().splitlines()[-1])


def _fixture_js(n1: int, n2: int) -> str:
    # deterministic conduit counts: T1 i -> (i * 7) % 23, T2 i -> (i * 5) % 11
    return textwrap.dedent(f"""\
        const sites = [];
        for (let i = 0; i < {n1}; i++) sites.push({{ site_id: 'T1-' + String(i).padStart(3, '0'), tier: 'tier_1', conduit_count: (i * 7) % 23 }});
        for (let i = 0; i < {n2}; i++) sites.push({{ site_id: 'T2-' + String(i).padStart(3, '0'), tier: 'tier_2', conduit_count: (i * 5) % 11 }});
        sites.push({{ site_id: 'X-1', tier: null, conduit_count: 99 }});
    """)


def _run_cap(n1, n2, pinned=()):
    pinned_js = json.dumps(list(pinned))
    return _node_ts_dw133(
        "import { capSites, layoutVisibleSites, siteCapNote, siteGraphAriaLabel } from './site-graph-layout.ts';\n"
        + _fixture_js(n1, n2)
        + textwrap.dedent(f"""\
            const cap = capSites(sites, new Set({pinned_js}));
            const pos = layoutVisibleSites(cap.visible);
            const out = [];
            for (const s of cap.visible) {{ const p = pos.get(s.site_id); out.push({{ id: s.site_id, tier: s.tier, cc: s.conduit_count, x: p ? p.x : null, y: p ? p.y : null }}); }}
            console.log(JSON.stringify({{
              t1: cap.t1, t2: cap.t2, hidden: cap.hidden.length, pinnedNotShown: cap.pinnedNotShown,
              placed: pos.size, visible: out, note: siteCapNote(cap),
              aria: siteGraphAriaLabel('Southeast', cap, sites.length, 40, 300),
              hiddenIds: cap.hidden.map((s) => s.site_id),
            }}));
        """)
    )


# ── (a)(b) the mandated fixture ─────────────────────────────────────────

class TestFixture171x76:
    def setup_method(self):
        self.d = _run_cap(171, 76)

    def test_caps(self):
        assert self.d["t1"] == {"shown": 18, "total": 171}
        assert self.d["t2"] == {"shown": 22, "total": 76}
        assert self.d["hidden"] == (171 - 18) + (76 - 22)

    def test_every_position_inside_viewbox(self):
        for v in self.d["visible"]:
            r = R_T1 if v["tier"] == "tier_1" else R_T2
            assert v["x"] is not None, v
            assert r <= v["x"] <= CANVAS_W_dw133 - r, v
            assert r <= v["y"] <= CANVAS_H_dw133 - r, v

    def test_tab_order_count_equals_visible_count(self):
        # Each visible site renders exactly one <g tabIndex=0>; hidden sites render nothing.
        assert self.d["placed"] == len(self.d["visible"]) == 40

    def test_no_overlap_min_spacing(self):
        for tier, min_sp in (("tier_1", 60), ("tier_2", 50)):
            xs = sorted(v["x"] for v in self.d["visible"] if v["tier"] == tier)
            gaps = [b - a for a, b in zip(xs, xs[1:])]
            assert min(gaps) >= min_sp - 1e-9

    def test_untiered_site_excluded(self):
        ids = {v["id"] for v in self.d["visible"]}
        assert "X-1" not in ids and "X-1" not in self.d["hiddenIds"]

    def test_most_connected_first(self):
        t1_cc = sorted((v["cc"] for v in self.d["visible"] if v["tier"] == "tier_1"), reverse=True)
        # 171 sites with (i*7)%23 -> values 0..22, each ~7-8 times; top 18 are all 22 or 21 or 20
        assert min(t1_cc) >= 20

    def test_note_copy(self):
        assert self.d["note"] == "Showing 18 of 171 backbone sites and 22 of 76 regional sites, most connected first."

    def test_aria_label_states_what_is_drawn(self):
        a = self.d["aria"]
        assert a.startswith("Southeast topology: showing 40 of 248 sites")
        assert "(18 of 171 backbone, 22 of 76 regional)" in a
        assert "40 of 300 conduits drawn" in a


def test_old_layout_clipped_documented():
    """Known answer for the bug: the old one-row formula only kept 19 T1 / 23 T2 inside 0-1200."""
    def inside(n, min_sp):
        sp = max(min_sp, 1100 / n)
        return sum(1 for i in range(n) if 50 + i * sp + sp / 2 <= 1200)
    assert inside(171, 60) == 19
    assert inside(76, 50) == 23


# ── (c) live region sizes ──────────────────────────────────────────────

@pytest.mark.parametrize("region,n1,n2", [
    ("Central", 112, 61), ("East", 104, 65), ("Southeast", 171, 75), ("West", 170, 76),
    ("small", 10, 5), ("edge", 18, 22), ("edge+1", 19, 23), ("one", 1, 1),
])
def test_live_and_edge_sizes_fit(region, n1, n2):
    d = _run_cap(n1, n2)
    assert d["t1"]["shown"] == min(n1, 18)
    assert d["t2"]["shown"] == min(n2, 22)
    assert d["placed"] == len(d["visible"])
    for v in d["visible"]:
        r = R_T1 if v["tier"] == "tier_1" else R_T2
        assert r <= v["x"] <= CANVAS_W_dw133 - r


def test_nothing_hidden_keeps_original_copy():
    d = _run_cap(10, 5)
    assert d["note"] is None
    assert d["hidden"] == 0
    assert d["aria"] == "Southeast topology: 16 sites (10 backbone, 5 regional), 300 conduits"


# ── (d) pinning ────────────────────────────────────────────────────────

def test_pinned_low_connectivity_sites_are_drawn():
    # T1-000 has conduit_count 0 and T2-000 has 0: never in the top N without a pin
    d = _run_cap(171, 76, pinned=["T1-000", "T2-000"])
    ids = {v["id"] for v in d["visible"]}
    assert {"T1-000", "T2-000"} <= ids
    assert d["t1"]["shown"] == 18 and d["t2"]["shown"] == 22
    assert d["pinnedNotShown"] == 0
    unpinned = _run_cap(171, 76)
    assert "T1-000" not in {v["id"] for v in unpinned["visible"]}


def test_pins_beyond_capacity_are_counted():
    pins = [f"T1-{i:03d}" for i in range(25)]
    d = _run_cap(171, 76, pinned=pins)
    t1_ids = {v["id"] for v in d["visible"] if v["tier"] == "tier_1"}
    assert t1_ids <= set(pins) and len(t1_ids) == 18
    assert d["pinnedNotShown"] == 7


def test_visible_keeps_api_order():
    d = _run_cap(171, 76)
    t1 = [v["id"] for v in d["visible"] if v["tier"] == "tier_1"]
    assert t1 == sorted(t1)
    xs = [v["x"] for v in d["visible"] if v["tier"] == "tier_1"]
    assert xs == sorted(xs)


# ── (f) source wiring ──────────────────────────────────────────────────

def _site_graph_block(src: str) -> str:
    start = src.index("function SiteGraph(")
    end = src.index("\nfunction ", start + 10)
    return src[start:end]


def test_old_layout_removed():
    src = _read_dw133(TOPOLOGY_PATH)
    assert "function layoutSites(" not in src
    assert "t1Spacing" not in src and "t2Spacing" not in src


def test_site_graph_renders_capped_sites_only():
    block = _site_graph_block(_read_dw133(TOPOLOGY_PATH))
    assert "siteCap.visible.map((s) =>" in block
    assert "{sites.map(" not in block
    assert "layoutVisibleSites(siteCap.visible)" in block
    assert "aria-label={siteGraphAriaLabel(" in block


def test_page_wires_cap_and_hops_shown():
    src = _read_dw133(TOPOLOGY_PATH)
    assert "capSites(sites, pinnedSiteIds)" in src
    assert "siteCap={siteCap}" in src
    assert "isMobile ? sites : siteCap.visible" in src
    pinned = src[src.index("const pinnedSiteIds = useMemo"):]
    pinned = pinned[: pinned.index("}, [")]
    for needle in ("selectedSite.site_id", "span_site_a_id", "span_site_z_id",
                   "selectedConduit.site_a_id", "selectedConduit.site_z_id"):
        assert needle in pinned


def test_site_cap_bar_disclosure_semantics():
    src = _read_dw133(TOPOLOGY_PATH)
    bar = src[src.index("function SiteCapBar("):src.index("function SiteGraph(")]
    assert 'aria-expanded={open}' in bar
    assert 'aria-controls="site-cap-list"' in bar
    assert 'id="site-cap-list"' in bar
    assert 'aria-pressed={isSelected}' in bar
    assert 'type="button"' in bar
    assert "tabIndex" not in bar  # native buttons only
    assert "[...cap.visible, ...cap.hidden]" in bar  # Show all = every tiered site
    assert not re.search(r"\\u[0-9A-Fa-f]{4}", bar)  # no literal escapes in JSX text


def test_bar_rendered_outside_canvas_wrap():
    src = _read_dw133(TOPOLOGY_PATH)
    i_bar = src.index("<SiteCapBar")
    i_wrap = src.index('<div className="topo-canvas-wrap">', i_bar)
    assert i_wrap > i_bar
    assert "hasHiddenSites(siteCap)" in src[i_bar - 200:i_bar]


# ── CSS ────────────────────────────────────────────────────────────────

def _rule_dw133(css: str, sel: str) -> str:
    m = re.search(r"(?m)^" + re.escape(sel) + r"\s*\{([^}]*)\}", css)
    assert m, sel
    return m.group(1)


def test_css_note_and_targets():
    css = _read_dw133(CSS_PATH)
    note = _rule_dw133(css, ".site-cap-note")
    assert "font-size: 12px" in note and "var(--lf-iron)" in note
    assert "min-height: 44px" in _rule_dw133(css, ".site-cap-toggle")
    assert "min-height: 44px" in _rule_dw133(css, ".site-cap-item")
    assert "overflow-y: auto" in _rule_dw133(css, ".site-cap-list")


def _rel_lum_dw133(hex_):
    h = hex_.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast(a, b):
    la, lb = sorted((_rel_lum_dw133(a), _rel_lum_dw133(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


@pytest.mark.parametrize("fg,bg,minimum", [
    ("#4D4D4D", "#FFFFFF", 4.5),  # note / meta on white
    ("#4D4D4D", "#E8E8E8", 4.5),  # meta on hover/pressed platinum
    ("#006272", "#E8E8E8", 4.5),  # name on pressed platinum
    ("#006272", "#FFFFFF", 4.5),  # toggle text
])
def test_contrast(fg, bg, minimum):
    assert _contrast(fg, bg) >= minimum


# ── (g) branding ──────────────────────────────────────────────────────

def test_no_legacy_brand_in_changed_files():
    for p in (LAYOUT_PATH, TOPOLOGY_PATH, CSS_PATH):
        assert "lu" "men" not in _read_dw133(p).lower(), p


# ============================================================================
# Section DW134 (merged from tests/test_topology_dw134.py, P395/P378)
# ============================================================================

"""BUG-DW-134: conduit panel SRLG list state is announced (WCAG 4.1.3 Status Messages).

One persistent role=status container wraps the list-state area in EdgeDetailPanel.
It announces the loading copy, then the unavailable copy or a sr-only
'M shared risk groups loaded' that uses the true M (srlgTotal), never the 25 shown.
The rows are not live. Visible copy and the .panel-srlg-status style are unchanged.
"""


ROOT_dw134 = os.path.join(os.path.dirname(__file__), "..")
UI_dw134 = os.path.join(ROOT_dw134, "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui")
LIB = os.path.join(UI_dw134, "lib", "srlg-summary.ts")
TOPO_dw134 = os.path.join(UI_dw134, "routes", "topology.tsx")
CSS_dw134 = os.path.join(UI_dw134, "styles", "lakelink-theme.css")
NODE_dw134 = shutil.which("node")
needs_node_dw134 = pytest.mark.skipif(NODE_dw134 is None, reason="node not available")


def _node_dw134(expr):
    script = f"import * as m from {json.dumps(LIB)}; console.log(JSON.stringify({expr}));"
    out = subprocess.run([NODE_dw134, "--experimental-strip-types", "--no-warnings", "--input-type=module", "-e", script],
                         capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout.strip().splitlines()[-1])


def _read_dw134(p):
    with open(p) as f:
        return f.read()


def _panel():
    """EdgeDetailPanel body, with JSX {/* */} comments stripped."""
    src = _read_dw134(TOPO_dw134)
    start = src.index("function EdgeDetailPanel(")
    end = src.index("\nfunction ", start + 10)
    return re.sub(r"\{/\*.*?\*/\}", "", src[start:end], flags=re.S)


def _live_block(panel):
    """The text of the panel-srlg-live container up to its matching </div>."""
    i = panel.index('className="panel-srlg-live"')
    open_at = panel.rindex("<div", 0, i)
    depth, j = 0, open_at
    for m in re.finditer(r"<div\b|</div>", panel[open_at:]):
        depth += 1 if m.group(0) == "<div" else -1
        if depth == 0:
            j = open_at + m.end()
            break
    assert depth == 0, "unbalanced div around panel-srlg-live"
    return panel[open_at:j], open_at


@needs_node_dw134
def test_loaded_spoken_uses_count_and_plural():
    assert _node_dw134("m.srlgListLoadedSpoken(134)") == "134 shared risk groups loaded"
    assert _node_dw134("m.srlgListLoadedSpoken(1)") == "1 shared risk group loaded"
    assert _node_dw134("m.srlgListLoadedSpoken(1340)") == "1,340 shared risk groups loaded"
    assert _node_dw134("m.srlgListLoadedSpoken(2.4)") == "2 shared risk groups loaded"


def test_single_persistent_status_container_in_panel():
    panel = _panel()
    assert panel.count('className="panel-srlg-live"') == 1
    block, at = _live_block(panel)
    opener = block[: block.index(">") + 1]
    assert 'role="status"' in opener and 'aria-live="polite"' in opener
    # Persistent: not gated on srlgListMode (only on the section itself), so it is in the
    # DOM before the fetch effect runs and before the state changes.
    before = panel[max(0, at - 80):at]
    assert "srlgListMode" not in before, before


def test_loading_and_unavailable_copy_inside_live_region():
    block, _ = _live_block(_panel())
    assert '<p className="panel-srlg-status">{SRLG_LIST_LOADING_MSG}</p>' in block
    assert "srlgUnavailableMsg(conduit.conduit_id, srlgListState)" in block
    assert block.count('className="panel-srlg-status"') == 2


def test_loaded_announcement_uses_true_m_not_rows_shown():
    block, _ = _live_block(_panel())
    assert '<span className="sr-only">{srlgListLoadedSpoken(srlgTotal)}</span>' in block
    for wrong in ("srlgRows.length", "srlgGroups.length", "PANEL_SRLG_INITIAL"):
        assert wrong not in block


def test_rows_and_cap_note_are_not_live():
    panel = _panel()
    block, at = _live_block(panel)
    assert "srlgRows.map" not in block and "{srlgListId}" not in block and "site-cap-note" not in block
    # rows container comes after the live region and carries no live semantics
    rows_at = panel.index("<div id={srlgListId}>")
    assert rows_at > at + len(block)
    # exactly one live region in the panel
    assert len(re.findall(r'role="status"', panel)) == 1
    assert "aria-live" not in panel[rows_at:]


def test_visible_style_unchanged_and_branding():
    css = _read_dw134(CSS_dw134)
    assert re.search(r"(?m)^\.panel-srlg-status \{[^}]*color: var\(--lf-iron\)", css)
    assert "panel-srlg-live" not in css  # no new visual styling
    for p in (TOPO_dw134, LIB):
        assert "lu" "men" not in _read_dw134(p).lower()


# ============================================================================
# Section DW149 (merged from tests/test_topology_dw149.py, P395/P378)
# ============================================================================

"""BUG-DW-149: one Escape has exactly one effect on /topology; skip-link target is focusable.

Behavioral checks extract the real keydown handlers from routes/topology.tsx (useFocusTrap
and the page-level shortcut handler), strip their few type annotations, and run them in
Node against a fake DOM that dispatches to listeners in registration order. Listeners on
the panel (target phase) run before listeners on document (bubble), as in a browser.
Project: Lakelink Fiber - Provable Resilience Intelligence
"""



UI_dw149 = os.path.abspath(os.path.join(
    os.path.dirname(__file__), os.pardir, "apps", "resilience-scorecard", "src",
    "resilience_scorecard", "ui"))
_LIB_dw149 = os.path.join(UI_dw149, "lib", "topology-data-state.ts")
NODE_dw149 = shutil.which("node")
needs_node_dw149 = pytest.mark.skipif(NODE_dw149 is None, reason="node not installed")


def _read_dw149(*parts):
    with open(os.path.join(UI_dw149, *parts), encoding="utf-8") as f:
        return f.read()


def _block(src, start):
    """Source of the arrow function starting at `start`, up to its matching close brace."""
    i = src.index(start)
    j = src.index("{", i + len(start) - 1)
    depth = 0
    for k in range(j, len(src)):
        if src[k] == "{":
            depth += 1
        elif src[k] == "}":
            depth -= 1
            if depth == 0:
                return src[i:k + 1]
    raise ValueError(start)


def _strip_types(js):
    js = js.replace("(e: KeyboardEvent)", "(e)")
    js = js.replace(" as HTMLElement | null", "")
    js = js.replace("<HTMLElement>", "")
    return js


def _parts(src):
    """(trap handler js, trap has panel listener, page handler js) from topology.tsx source."""
    hook = _block(src, "function useFocusTrap(")
    trap = _strip_types(_block(hook, "const handleKeyDown = (e: KeyboardEvent) => {"))
    on_panel = 'el.addEventListener("keydown", handleKeyDown)' in hook
    on_doc = 'document.addEventListener("keydown", handleKeyDown)' in hook
    i = src.index("// Keyboard shortcuts (\u00a77.1)")
    page = _strip_types(_block(src[i:], "const handler = (e: KeyboardEvent) => {"))
    return trap, on_panel, on_doc, page


def _simulate(src, scenario):
    trap, on_panel, on_doc, page = _parts(src)
    js = f"""
import * as m from {json.dumps('file://' + _LIB_dw149)};
const S = {json.dumps(scenario)};
const log = {{ onClose: 0, setSelectedConduit: [], setSelectedSite: [], setSelectedRegion: [],
  overlays: 0, focused: [] }};
const panel = S.panel ? {{
  id: 'panel', tagName: 'DIV',
  getAttribute: (n) => (n === 'aria-modal' ? (S.panel.modal ? 'true' : null) : null),
  contains: (t) => !!t && t.inPanel === true,
  closest: (sel) => (sel.includes('dialog') ? panel : null),
  querySelectorAll: () => kids,
  querySelector: () => kids[0],
}} : null;
const mk = (name, inPanel) => ({{ name, inPanel, tagName: 'BUTTON',
  hasAttribute: () => false,
  focus() {{ log.focused.push(name); globalThis.document.activeElement = this; }},
  closest: (sel) => (inPanel && panel && sel.includes('dialog') ? panel
    : (!inPanel && sel.includes('topo-canvas-wrap') ? {{}} : null)),
}});
const kids = [mk('close', true), mk('last', true)];
const graph = mk('graph', false);
const body = {{ name: 'body', tagName: 'BODY', closest: () => null }};
const target = S.focus === 'close' ? kids[0] : S.focus === 'last' ? kids[1]
  : S.focus === 'graph' ? graph : body;
const docListeners = [];
globalThis.document = {{
  activeElement: target,
  addEventListener: (t, fn) => docListeners.push(fn),
  querySelector: (sel) => (panel && S.panel.modal && sel.includes('aria-modal') ? panel : null),
}};
// --- trap factory (real handler source) ---
const FOCUSABLE_SELECTOR = 'button';
const trapShouldHandleEscape = m.trapShouldHandleEscape;
function makeTrap(el, onClose) {{ {trap}; return handleKeyDown; }}
// --- page factory (real handler source) ---
const pageEscapeShouldYield = m.pageEscapeShouldYield;
const overlayShortcutFor = m.overlayShortcutFor;
const SHORTCUT_SCOPE_SELECTOR = m.SHORTCUT_SCOPE_SELECTOR;
function makePage(selectedConduit, selectedSite, selectedRegion) {{
  const setSelectedConduit = (v) => log.setSelectedConduit.push(v);
  const setSelectedSite = (v) => log.setSelectedSite.push(v);
  const setSelectedRegion = (v) => log.setSelectedRegion.push(v);
  const setOverlays = () => {{ log.overlays += 1; }};
  {page};
  return handler;
}}
const pageFn = makePage(S.conduit, S.site, S.region);
const panelListeners = [];
if (panel) {{
  const trapFn = makeTrap(panel, () => {{ log.onClose += 1; }});
  if ({json.dumps(on_panel)}) panelListeners.push(trapFn);
  if ({json.dumps(on_doc)}) {{
    if (S.order === 'trap_first') {{ docListeners.push(trapFn); docListeners.push(pageFn); }}
    else {{ docListeners.push(pageFn); docListeners.push(trapFn); }}
  }} else docListeners.push(pageFn);
}} else docListeners.push(pageFn);
const ev = {{ key: S.key, shiftKey: false, ctrlKey: false, metaKey: false, altKey: false,
  target, defaultPrevented: false, propagationStopped: false,
  preventDefault() {{ this.defaultPrevented = true; }},
  stopPropagation() {{ this.propagationStopped = true; }} }};
if (target.inPanel) for (const fn of panelListeners) fn(ev);
// stopPropagation on the panel stops the bubble to document; on document it does not
// stop the other document listeners (only stopImmediatePropagation would).
if (!(target.inPanel && ev.propagationStopped && panelListeners.length)) {{
  for (const fn of docListeners) fn(ev);
}}
process.stdout.write(JSON.stringify(log));
"""
    r = subprocess.run([NODE_dw149, "--input-type=module", "-e", js],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


_ORDERS = ("trap_first", "page_first")


def _src_dw149():
    return _read_dw149("routes", "topology.tsx")


# --- behavioral: designer's two required scenarios, both listener orders ---------------

@needs_node_dw149
@pytest.mark.parametrize("order", _ORDERS)
def test_dw149_mobile_modal_one_escape_closes_once_and_keeps_region(order):
    log = _simulate(_src_dw149(), {"key": "Escape", "panel": {"modal": True}, "focus": "close",
                             "conduit": None, "site": None, "region": "West", "order": order})
    assert log["onClose"] == 1, log
    assert log["setSelectedRegion"] == [] and log["setSelectedSite"] == [], log
    assert log["setSelectedConduit"] == [], log


@needs_node_dw149
@pytest.mark.parametrize("order", _ORDERS)
def test_dw149_desktop_site_panel_escape_clears_only_the_site(order):
    # Desktop site panel onClose is () => setSelectedSite(null) (route wiring); the page
    # handler must not also act, so region stays selected.
    log = _simulate(_src_dw149(), {"key": "Escape", "panel": {"modal": False}, "focus": "close",
                             "conduit": None, "site": "SITE-1", "region": "West",
                             "order": order})
    assert log["onClose"] == 1, log
    assert log["setSelectedRegion"] == [] and log["setSelectedSite"] == [], log


@needs_node_dw149
@pytest.mark.parametrize("order", _ORDERS)
def test_dw149_modal_escape_with_focus_on_body_still_closes_once(order):
    log = _simulate(_src_dw149(), {"key": "Escape", "panel": {"modal": True}, "focus": "body",
                             "conduit": None, "site": None, "region": "West", "order": order})
    assert log["onClose"] == 1, log
    assert log["setSelectedRegion"] == [], log


@needs_node_dw149
@pytest.mark.parametrize("order", _ORDERS)
def test_dw149_desktop_panel_escape_from_graph_drills_out_one_level(order):
    # Focus outside a non-modal panel: the page handler keeps its conduit > site > region
    # order and the trap stays out, so exactly one level closes.
    log = _simulate(_src_dw149(), {"key": "Escape", "panel": {"modal": False}, "focus": "graph",
                             "conduit": None, "site": "SITE-1", "region": "West",
                             "order": order})
    assert log["onClose"] == 0, log
    assert log["setSelectedSite"] == [None], log
    assert log["setSelectedRegion"] == [], log


@needs_node_dw149
def test_dw149_no_dialog_escape_behavior_unchanged():
    log = _simulate(_src_dw149(), {"key": "Escape", "panel": None, "focus": "graph",
                             "conduit": "CDT-1", "site": "SITE-1", "region": "West",
                             "order": "trap_first"})
    assert log["setSelectedConduit"] == [None], log
    assert log["setSelectedSite"] == [] and log["setSelectedRegion"] == [], log


@needs_node_dw149
@pytest.mark.parametrize("order", _ORDERS)
def test_dw149_tab_wrap_runs_once(order):
    log = _simulate(_src_dw149(), {"key": "Tab", "panel": {"modal": True}, "focus": "last",
                             "conduit": None, "site": None, "region": "West", "order": order})
    assert log["focused"] == ["close"], log
    assert log["onClose"] == 0 and log["overlays"] == 0, log


# --- pure helpers --------------------------------------------------------------------

def _node_dw149(body):
    js = (f"import * as m from {json.dumps('file://' + _LIB_dw149)};\nlet out;\n{body}\n"
          "process.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE_dw149, "--input-type=module", "-e", js],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@needs_node_dw149
def test_dw149_helper_truth_tables():
    out = _node_dw149("""
const inside = { inPanel: true };
const outside = { inPanel: false };
const panel = (modal) => ({ getAttribute: (n) => (n === 'aria-modal' && modal ? 'true' : null),
  contains: (t) => !!t && t.inPanel === true });
const esc = (dp = false) => ({ key: 'Escape', defaultPrevented: dp });
const inDialog = { closest: (s) => (s === m.DIALOG_SELECTOR ? {} : null) };
const notInDialog = { closest: () => null };
const modalDoc = { querySelector: (s) => (s === m.MODAL_DIALOG_SELECTOR ? {} : null) };
const emptyDoc = { querySelector: () => null };
out = {
  trapInside: m.trapShouldHandleEscape(esc(), inside, panel(false)),
  trapOutsideNonModal: m.trapShouldHandleEscape(esc(), outside, panel(false)),
  trapOutsideModal: m.trapShouldHandleEscape(esc(), outside, panel(true)),
  trapHandled: m.trapShouldHandleEscape(esc(true), inside, panel(true)),
  trapTab: m.trapShouldHandleEscape({ key: 'Tab' }, inside, panel(true)),
  trapNoPanel: m.trapShouldHandleEscape(esc(), inside, null),
  yieldPrevented: m.pageEscapeShouldYield(esc(true), notInDialog, emptyDoc),
  yieldInDialog: m.pageEscapeShouldYield(esc(), inDialog, emptyDoc),
  yieldModalOpen: m.pageEscapeShouldYield(esc(), notInDialog, modalDoc),
  yieldNone: m.pageEscapeShouldYield(esc(), notInDialog, emptyDoc),
  yieldNullTarget: m.pageEscapeShouldYield(esc(), null, null),
};""")
    assert out == {
        "trapInside": True, "trapOutsideNonModal": False, "trapOutsideModal": True,
        "trapHandled": False, "trapTab": False, "trapNoPanel": False,
        "yieldPrevented": True, "yieldInDialog": True, "yieldModalOpen": True,
        "yieldNone": False, "yieldNullTarget": False,
    }


# --- static wiring -------------------------------------------------------------------

def test_dw149_focus_trap_registers_a_single_listener():
    hook = _block(_src_dw149(), "function useFocusTrap(")
    assert hook.count("addEventListener(") == 1
    assert 'document.addEventListener("keydown", handleKeyDown)' in hook
    assert "el.addEventListener" not in hook
    assert hook.count("removeEventListener(") == 1


def test_dw149_trap_marks_escape_handled():
    trap = _block(_block(_src_dw149(), "function useFocusTrap("),
                  "const handleKeyDown = (e: KeyboardEvent) => {")
    i = trap.index("trapShouldHandleEscape(e, e.target, el)")
    assert trap.index("e.preventDefault()", i) < trap.index("onClose()", i)
    assert "e.stopPropagation()" in trap


def test_dw149_page_escape_yields_first():
    src = _src_dw149()
    i = src.index("// Keyboard shortcuts (\u00a77.1)")
    page = _block(src[i:], "const handler = (e: KeyboardEvent) => {")
    y = page.index("pageEscapeShouldYield(e, target, document)")
    assert y < page.index("setSelectedConduit(null)")
    assert y < page.index('target?.tagName === "INPUT"')


def test_dw149_skip_link_target_is_programmatically_focusable():
    root = _read_dw149("routes", "__root.tsx")
    m = re.search(r"<main\b[^>]*>", root)
    assert m and 'id="main-content"' in m.group(0)
    assert "tabIndex={-1}" in m.group(0)
    assert '<a href="#main-content" className="skip-nav">' in root


def test_dw149_main_focus_outline_scoped_to_main_only():
    css = re.sub(r"/\*.*?\*/", "", _read_dw149("styles", "lakelink-theme.css"), flags=re.S)
    rules = {m.group(1).strip(): m.group(2) for m in
             re.finditer(r"([^{}]+)\{([^{}]*)\}", css)}
    assert "outline: none" in rules.get("#main-content:focus", "")
    # The global ring for controls is untouched.
    ring = [b for s, b in rules.items() if "[tabindex]:focus-visible" in s]
    assert ring and "outline: 2px solid var(--lf-dark-teal)" in ring[0]
    # No rule removes outlines from main via :focus-visible.
    assert not any("main" in s and ":focus-visible" in s and "outline: none" in b
                   for s, b in rules.items())


def test_dw149_brand_clean():
    for parts in (("routes", "topology.tsx"), ("routes", "__root.tsx"),
                  ("lib", "topology-data-state.ts"), ("styles", "lakelink-theme.css")):
        assert "lu" "men" not in _read_dw149(*parts).lower(), parts


# ============================================================================
# Section DW162 (merged from tests/test_topology_dw162.py, P395/P378)
# ============================================================================

"""BUG-DW-162: topology side-panel icons are Lucide (aria-hidden) with a visible hazard type label.

WCAG 1.1.1 / 1.3.1 / 1.4.11 (designer FINDING-08). Source-level checks on routes/topology.tsx,
components/hazards/hazard-type-cell.tsx and styles/lakelink-theme.css.
Project: Lakelink Fiber - Provable Resilience Intelligence
"""


UI_dw162 = os.path.abspath(os.path.join(
    os.path.dirname(__file__), os.pardir, "apps", "resilience-scorecard", "src",
    "resilience_scorecard", "ui"))

EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F]")


def _read_dw162(*parts):
    with open(os.path.join(UI_dw162, *parts), encoding="utf-8") as f:
        return f.read()


def _strip_comments_dw162(src):
    src = re.sub(r"\{/\*.*?\*/\}", "", src, flags=re.S)
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return re.sub(r"(?m)^\s*//.*$", "", src)


def _panels():
    """SiteDetailPanel + EdgeDetailPanel source (up to the next section separator)."""
    src = _read_dw162("routes", "topology.tsx")
    start = src.index("function SiteDetailPanel(")
    edge = src.index("function EdgeDetailPanel(")
    end = src.index("// -------", edge)
    return _strip_comments_dw162(src[start:end])


def _css_dw162():
    return _read_dw162("styles", "lakelink-theme.css")


def test_panel_jsx_has_no_emoji():
    # Glyphs inside an aria-hidden span are decorative and allowed (e.g. the close button X).
    visible = re.sub(r'<span aria-hidden="true">[^<]*</span>', "", _panels())
    hits = EMOJI.findall(visible)
    assert hits == [], f"emoji left in side-panel JSX: {hits}"


def test_panel_has_no_emoji_fallback():
    assert '?? "\u26a0' not in _panels()
    assert "SRLG_ICONS[" not in _panels()
    assert "HAZARD_ICONS[" not in _panels()


def test_hazard_rows_use_hazard_type_cell_with_alert_triangle_fallback():
    p = _panels()
    assert "<HazardTypeCell type={h.hazard_type} fallbackIcon={AlertTriangle} />" in p
    src = _read_dw162("routes", "topology.tsx")
    # BUG-DW-174 widened this import to also pull the Lucide HAZARD_ICONS map.
    assert re.search(r'import \{ HazardTypeCell\b[^}]*\} from "@/components/hazards/hazard-type-cell"', src)


def test_hazard_type_cell_renders_visible_label_and_hidden_icon():
    cell = _read_dw162("components", "hazards", "hazard-type-cell.tsx")
    assert '"aria-hidden": true' in cell
    assert "fallbackIcon?: LucideIcon" in cell
    assert "HAZARD_ICONS[type] ?? fallbackIcon ?? HelpCircle" in cell
    # visible text label is rendered next to the icon
    assert re.search(r"/>\s*\{label\}", cell)


def test_srlg_rows_use_lucide_icon_component():
    p = _panels()
    assert "<SrlgPanelIcon type={s.srlg_type} />" in p
    src = _read_dw162("routes", "topology.tsx")
    m = re.search(r"const SRLG_PANEL_ICONS: Record<string, LucideIcon> = \{(.*?)\};", src, re.S)
    assert m, "SRLG_PANEL_ICONS map missing"
    keys = set(re.findall(r"(\w+):", m.group(1)))
    labels = re.search(r"const SRLG_LABELS: Record<string, string> = \{(.*?)\};", src, re.S)
    assert keys == set(re.findall(r"(\w+):", labels.group(1)))
    assert "SRLG_PANEL_ICONS[type] ?? AlertTriangle" in src
    props = re.search(r"const PANEL_ICON_PROPS = \{(.*?)\}", src).group(1)
    assert "size: 16" in props and "strokeWidth: 1.5" in props and '"aria-hidden": true' in props


def test_lucide_imports_are_named_imports():
    src = _read_dw162("routes", "topology.tsx")
    imp = re.search(r'import \{([^}]*)\} from "lucide-react";', src).group(1)
    names = {n.strip() for n in imp.split(",")}
    assert {"AlertTriangle", "Building2", "Landmark", "Link2", "Mountain", "TrainFront", "Zap"} <= names
    # Lucide 'Link' would shadow the router Link; panel uses Link2
    assert "Link" not in names


def test_panel_icon_color_iron_and_forced_colors():
    css = _css_dw162()
    base = re.search(r"\.panel-conduit-item \.panel-type-icon,\s*\.panel-conduit-item \.hazard-type-cell svg \{([^}]*)\}", css)
    assert base and "color: var(--lf-iron)" in base.group(1)
    fc = re.search(r"@media \(forced-colors: active\) \{\s*\.panel-conduit-item \.panel-type-icon,\s*\.panel-conduit-item \.hazard-type-cell svg \{\s*color: CanvasText;", css)
    assert fc, "forced-colors CanvasText rule missing for panel icons"


def _lum_dw162(hexc):
    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hexc[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def test_iron_contrast_meets_non_text_minimum():
    iron = _lum_dw162("#4D4D4D")
    for bg in ("#FFFFFF", "#E8E8E8"):
        ratio = (_lum_dw162(bg) + 0.05) / (iron + 0.05)
        assert ratio >= 3.0, (bg, ratio)


def test_no_legacy_brand_in_touched_files_dw162():
    for parts in (("routes", "topology.tsx"), ("components", "hazards", "hazard-type-cell.tsx"),
                  ("styles", "lakelink-theme.css")):
        assert "lu" "men" not in _read_dw162(*parts).lower(), parts


# ============================================================================
# Section DW173 (merged from tests/test_topology_empty_states_dw173.py, P395/P378)
# ============================================================================

"""BUG-DW-173 regression tests: /topology empty states (WCAG 1.4.3, brand icons, UX copy).

Acceptance (from @designer S117):
  1. Theme has a `.topo-canvas-wrap .empty-state` rule with color var(--lf-iron) (6.90:1 on platinum).
  2. No emoji characters inside any .empty-state block in ui/.
  3. No 'Gold tables' or 'pipeline' text in ui/ empty-hint copy.
  4. grep lu""" """men = 0 in touched files.
These tests fail on HEAD e876744 (and 6cdc0f2) and pass after the fix.
"""

_ROOT_dw173 = pathlib.Path(__file__).resolve().parent.parent
_UI_dw173 = _ROOT_dw173 / "apps/resilience-scorecard/src/resilience_scorecard/ui"
_CSS = _UI_dw173 / "styles/lakelink-theme.css"
_TOPO_dw173 = _UI_dw173 / "routes/topology.tsx"
_CROSSWALK = _UI_dw173 / "components/hazards/hazard-crosswalk-table.tsx"

_EMOJI_dw173 = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")


def _read_dw173(p: pathlib.Path) -> str:
    return p.read_text(encoding="utf-8")


def _lum_dw173(hex_: str) -> float:
    out = []
    for i in (1, 3, 5):
        c = int(hex_[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]


def _ratio(a: str, b: str) -> float:
    hi, lo = sorted((_lum_dw173(a), _lum_dw173(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _var(src: str, name: str) -> str:
    m = re.search(rf"{re.escape(name)}\s*:\s*(#[0-9A-Fa-f]{{6}})", src)
    assert m, f"{name} not defined"
    return m.group(1).upper()


def _empty_state_blocks(src: str) -> list[str]:
    """Return the JSX text from each className="empty-state" opening to its matching </div>."""
    blocks = []
    for m in re.finditer(r'<div className="empty-state"', src):
        depth = 0
        tag = re.compile(r"<div\b|</div>")
        for t in tag.finditer(src, m.start()):
            depth += 1 if t.group(0) == "<div" else -1
            if depth == 0:
                blocks.append(src[m.start():t.end()])
                break
    return blocks


def _ui_files():
    return [p for p in _UI_dw173.rglob("*.tsx") if "node_modules" not in p.parts]


def test_topo_canvas_empty_state_rule_uses_iron():
    m = re.search(r"(?m)^\.topo-canvas-wrap \.empty-state\s*\{([^}]*)\}", _read_dw173(_CSS))
    assert m, ".topo-canvas-wrap .empty-state rule missing"
    assert re.search(r"color\s*:\s*var\(--lf-iron\)", m.group(1))


def test_iron_on_platinum_meets_aa():
    css = _read_dw173(_CSS)
    assert _ratio(_var(css, "--lf-iron"), _var(css, "--lf-platinum")) >= 4.5


def test_topo_canvas_wrap_is_platinum():
    m = re.search(r"(?m)^\.topo-canvas-wrap\s*\{([^}]*)\}", _read_dw173(_CSS))
    assert m and "var(--lf-platinum)" in m.group(1)


def test_default_empty_state_color_not_lowered():
    m = re.search(r"(?m)^\.empty-state\s*\{([^}]*)\}", _read_dw173(_CSS))
    assert m and "rgba(77, 77, 77, 0.8)" in m.group(1)


def test_topology_has_three_empty_states():
    assert len(_empty_state_blocks(_read_dw173(_TOPO_dw173))) == 3


def test_no_emoji_in_any_empty_state():
    offenders = []
    for p in _ui_files():
        for b in _empty_state_blocks(_read_dw173(p)):
            if _EMOJI_dw173.search(b):
                offenders.append(p.name)
    assert not offenders, offenders


def test_topology_empty_states_use_lucide_icons():
    src = _read_dw173(_TOPO_dw173)
    blocks = _empty_state_blocks(src)
    assert sum("<Network " in b for b in blocks) == 2
    assert sum("<MapPinOff " in b for b in blocks) == 1
    for b in blocks:
        assert re.search(r"size=\{32\}\s+strokeWidth=\{1\.5\}\s+aria-hidden=\"true\"", b)
    imp = re.search(r'import \{([^}]*)\} from "lucide-react";', src)
    assert imp and "Network" in imp.group(1) and "MapPinOff" in imp.group(1)


def test_no_jargon_in_empty_hints():
    offenders = []
    for p in _ui_files():
        for hint in re.findall(r'className="empty-hint">([^<]*)<', _read_dw173(p)):
            if re.search(r"gold tables|pipeline", hint, re.I):
                offenders.append((p.name, hint))
    assert not offenders, offenders


def test_topology_new_copy_present_twice():
    assert _read_dw173(_TOPO_dw173).count("Topology data is not available yet. Try again shortly.") == 2


def test_crosswalk_new_copy():
    src = _read_dw173(_CROSSWALK)
    assert "Hazard exposure data is not available yet." in src
    assert "intersection pipeline" not in src


def test_no_legacy_brand_in_touched_files_dw173():
    for p in (_CSS, _TOPO_dw173, _CROSSWALK):
        assert "lu" "men" not in _read_dw173(p).lower(), p.name


# ============================================================================
# Section DW174 (merged from tests/test_topology_icons_dw174.py, P395/P378)
# ============================================================================

"""BUG-DW-174 regression tests: /topology legend + canvas hazard markers use Lucide, not emoji.

Acceptance (from @designer S123, BRAND-GUIDE §6, forced-colors):
  1. No emoji code points (U+1F300-1FAFF, U+2600-27BF) anywhere in ui/routes/topology.tsx.
  2. The SRLG legend renders SRLG_PANEL_ICONS (via SrlgPanelIcon); the emoji SRLG_ICONS map is gone.
  3. Canvas hazard markers render a Lucide icon from HazardTypeCell's HAZARD_ICONS map; no emoji map.
  4. hazard-type-cell.tsx JSDoc no longer shows an emoji.
  5. grep lu""" """men = 0 in touched files.
These tests fail on HEAD f6b756f (and 9bba952) and pass after the fix.
"""

_ROOT_dw174 = pathlib.Path(__file__).resolve().parent.parent
_UI_dw174 = _ROOT_dw174 / "apps/resilience-scorecard/src/resilience_scorecard/ui"
_TOPO_dw174 = _UI_dw174 / "routes/topology.tsx"
_HTC = _UI_dw174 / "components/hazards/hazard-type-cell.tsx"

_EMOJI_dw174 = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")


def _read_dw174(p: pathlib.Path) -> str:
    return p.read_text(encoding="utf-8")


def _legend_srlg_section(src: str) -> str:
    start = src.index("Shared Risk Groups (edge badge)")
    end = src.index("Double ring = critical severity", start)
    return src[start:end]


def test_no_emoji_code_points_in_topology():
    src = _read_dw174(_TOPO_dw174)
    hits = [(src.count("\n", 0, m.start()) + 1, m.group()) for m in _EMOJI_dw174.finditer(src)]
    assert hits == [], f"emoji code points in topology.tsx: {hits}"


def test_no_variation_selector_or_info_emoji():
    src = _read_dw174(_TOPO_dw174)
    assert "\ufe0f" not in src
    assert "\u2139" not in src


def test_emoji_srlg_icons_map_removed():
    assert re.search(r"\bSRLG_ICONS\b", _read_dw174(_TOPO_dw174)) is None


def test_legend_uses_srlg_panel_icons():
    legend = _legend_srlg_section(_read_dw174(_TOPO_dw174))
    assert "<SrlgPanelIcon type={k} />" in legend
    src = _read_dw174(_TOPO_dw174)
    m = re.search(r"function SrlgPanelIcon[\s\S]*?SRLG_PANEL_ICONS\[type\]", src)
    assert m, "SrlgPanelIcon must resolve icons from SRLG_PANEL_ICONS"


def test_panel_icon_props_decorative():
    src = _read_dw174(_TOPO_dw174)
    m = re.search(r"const PANEL_ICON_PROPS = \{([^}]*)\}", src)
    assert m
    props = m.group(1)
    for needle in ("size: 16", "strokeWidth: 1.5", '"aria-hidden": true', 'focusable: "false"'):
        assert needle in props


def test_emoji_hazard_icons_map_removed_from_topology():
    src = _read_dw174(_TOPO_dw174)
    assert re.search(r"const HAZARD_ICONS\s*:", src) is None
    assert "HAZARD_ICONS[h.hazard_type]" not in src


def test_topology_imports_lucide_hazard_map():
    src = _read_dw174(_TOPO_dw174)
    assert re.search(
        r'import \{[^}]*HAZARD_ICONS as HAZARD_TYPE_ICONS[^}]*\} from "@/components/hazards/hazard-type-cell"',
        src,
    )


def test_hazard_marker_uses_lucide_component():
    src = _read_dw174(_TOPO_dw174)
    m = re.search(r"function HazardMarkerIcon\([\s\S]*?\n\}\n", src)
    assert m, "HazardMarkerIcon helper missing"
    body = m.group(0)
    assert "HAZARD_TYPE_ICONS[type] ?? AlertTriangle" in body
    for needle in ('aria-hidden="true"', 'focusable="false"', "strokeWidth={1.5}", "color={color}"):
        assert needle in body
    assert "<HazardMarkerIcon type={h.hazard_type} cx={hx} cy={hy} color={hazColor} />" in src


def test_hazard_marker_icon_size_in_range():
    m = re.search(r"const HAZARD_MARKER_ICON_SIZE = (\d+);", _read_dw174(_TOPO_dw174))
    assert m and 14 <= int(m.group(1)) <= 16


def test_hazard_marker_keeps_name_label():
    src = _read_dw174(_TOPO_dw174)
    marker = src.index("<HazardMarkerIcon type={h.hazard_type}")
    assert "{h.name.slice(0, 20)}" in src[marker:marker + 1200]


def test_hazard_type_cell_lucide_map_and_doc():
    src = _read_dw174(_HTC)
    assert _EMOJI_dw174.search(src) is None
    assert "Renders: Lucide Flame icon" in src
    assert re.search(r"export \{[^}]*HAZARD_ICONS", src)


def test_legacy_brand_absent_in_touched_files():
    for p in (_TOPO_dw174, _HTC):
        assert "lu" "men" not in _read_dw174(p).lower(), p


# ============================================================================
# Section DW177 (merged from tests/test_topology_svg_group_dw177.py, P395/P378)
# ============================================================================

"""BUG-DW-177: an <svg role="img"> must not contain interactive descendants.

ARIA 1.2 role=img has presentational children, so focusable role=button nodes inside it
can be pruned from the accessibility tree (WCAG 4.1.2). The two /topology canvases
(RegionGraph and the site graph) now use role="group" with the same aria-label text.

Negative check: these tests fail on a8b522c.
"""

REPO = Path(os.environ.get("PRI_REPO", Path(__file__).resolve().parents[1]))
UI_dw177 = REPO / "apps/resilience-scorecard/src/resilience_scorecard/ui"
TOPOLOGY_dw177 = UI_dw177 / "routes/topology.tsx"

REGION_LABEL = (
    "aria-label={`Network topology overview: ${formatCount(totalSites)} sites, "
    "${formatCount(totalConduits)} conduits across ${sorted.length} regions`"
)
SITE_LABEL = "aria-label={siteGraphAriaLabel(regionName, siteCap, totalSites, drawnConduits, conduits.length)}"

# Opening/closing tags; attribute values may hold nested {...} (3 levels) and quoted strings.
TAG_RE = re.compile(
    r"<(/?)([A-Za-z][\w.]*)"
    r"((?:[^<>\"'{}]|\"[^\"]*\"|'[^']*'|\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\})*?)"
    r"(/?)>",
    re.S,
)
INTERACTIVE_RE = re.compile(r'tabIndex=\{0\}|tabIndex="0"|role="button"|role="link"|\bonClick=')


def strip_comments(src: str) -> str:
    def blank(m):
        return re.sub(r"[^\n]", " ", m.group(0))

    src = re.sub(r"\{/\*.*?\*/\}", blank, src, flags=re.S)
    src = re.sub(r"/\*.*?\*/", blank, src, flags=re.S)
    src = re.sub(r"(?<![:\w\"'])//[^\n]*", blank, src)
    return src


def img_svgs_with_interactive_children(src: str):
    """Return (line, attrs) for every <svg role=img> whose subtree has an interactive element."""
    src = strip_comments(src)
    bad = []
    stack = []  # entries: [attrs, is_img, start_pos, has_interactive]
    for m in TAG_RE.finditer(src):
        closing, name, attrs, selfclose = m.groups()
        if not closing and INTERACTIVE_RE.search(attrs or ""):
            for entry in stack:
                if entry[1]:
                    entry[3] = True
        if name != "svg" or selfclose:
            continue
        if closing:
            if stack:
                attrs0, is_img, start, hit = stack.pop()
                if is_img and hit:
                    bad.append((src.count("\n", 0, start) + 1, attrs0.strip()[:80]))
        else:
            stack.append([attrs, 'role="img"' in attrs, m.start(), False])
    return bad


def _topology():
    return TOPOLOGY_dw177.read_text(encoding="utf-8")


def _svg_open_tag_containing(src: str, needle: str) -> str:
    i = src.index(needle)
    start = src.rfind("<svg", 0, i)
    end = src.index(">\n", i)
    return src[start:end]


# --- scanner self-tests -------------------------------------------------------------

def test_scanner_flags_known_bad_snippet():
    bad = (
        '<svg role="img" aria-label="map">\n'
        '  <g tabIndex={0} role="button" aria-label={`x ${a}`} onClick={() => go("a")}>\n'
        '    <text>x</text>\n'
        '  </g>\n'
        '</svg>\n'
    )
    assert len(img_svgs_with_interactive_children(bad)) == 1


def test_scanner_ignores_group_and_leaf_img():
    ok = (
        '<svg role="group" aria-label="map">\n'
        '  <g role="img" tabIndex={0} aria-label="hazard"><circle /></g>\n'
        '  <g role="button" tabIndex={0} aria-label="node"><svg width="4" aria-hidden="true"><path /></svg></g>\n'
        '</svg>\n'
        '<svg role="img" aria-label="static"><line /><title>t</title></svg>\n'
    )
    assert img_svgs_with_interactive_children(ok) == []


def test_scanner_ignores_comments():
    src = '<svg role="img" aria-label="m">{/* <g tabIndex={0} role="button"> */}<line /></svg>'
    assert img_svgs_with_interactive_children(src) == []


# --- repo-wide rule -------------------------------------------------------------------

def test_no_img_svg_has_interactive_descendants_repo_wide():
    offenders = []
    for f in sorted(UI_dw177.rglob("*.tsx")):
        if "node_modules" in f.parts:
            continue
        for line, attrs in img_svgs_with_interactive_children(f.read_text(encoding="utf-8")):
            offenders.append(f"{f.relative_to(UI_dw177)}:{line} {attrs}")
    assert offenders == [], "svg role=img with focusable/clickable children: " + "; ".join(offenders)


# --- topology canvases ----------------------------------------------------------------

def test_region_graph_svg_is_group_with_verbatim_label():
    src = _topology()
    assert src.count(REGION_LABEL) == 1
    tag = _svg_open_tag_containing(src, REGION_LABEL)
    assert 'role="group"' in tag and 'role="img"' not in tag


def test_site_graph_svg_is_group_with_verbatim_label():
    src = _topology()
    assert src.count(SITE_LABEL) == 1
    tag = _svg_open_tag_containing(src, SITE_LABEL)
    assert 'role="group"' in tag and 'role="img"' not in tag


def test_interactive_children_unchanged():
    src = _topology()
    # region nodes, conduit edges and site nodes remain focusable named buttons
    assert "Press Enter to drill in.`}" in src
    assert "aria-label={conduitEdgeName(" in src
    assert "Press Enter for details.`}" in src
    assert src.count('role="button"') >= 3
    # hazard marker stays a focusable leaf role=img inside the group
    marker = src[src.index('className="hazard-overlay-marker"'):]
    marker = marker[: marker.index(">")]
    assert 'role="img"' in marker and "tabIndex={0}" in marker


def _text_open_tag_before(src: str, content_needle: str) -> str:
    i = src.index(content_needle)
    start = src.rfind("<text", 0, i)
    # the <text ...> opening tag (attributes span lines up to the content)
    return src[start:i]


def test_duplicate_visible_labels_are_aria_hidden():
    src = _topology()
    region_name = _text_open_tag_before(src, "{r.region}\n            </text>")
    hint = _text_open_tag_before(src, "Click to explore")
    site_abbr = _text_open_tag_before(src, '{s.site_type === "data_center" ? "DC" : "CO"}')
    for label, tag in (("region name", region_name), ("drill-in hint", hint), ("site DC/CO", site_abbr)):
        assert 'aria-hidden="true"' in tag, f"{label} <text> duplicates the button name; must be aria-hidden"


def test_no_competitor_brand_in_topology():
    banned = "lu" + "men"  # split so this test file itself stays grep-clean
    assert banned not in _topology().lower()
