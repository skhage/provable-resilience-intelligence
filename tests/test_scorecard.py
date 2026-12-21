"""Consolidated tests: scorecard (P379). Merged from 4 modules: test_scorecard_dw126.py, test_scorecard_dw127.py, test_scorecard_dw129.py, test_scorecard_header_alert_dw170.py."""


# ======================================================================
# Section: test_scorecard_dw126.py
# ======================================================================
"""BUG-DW-126: Medium Risk KPI uses formatKpiCount under the v4 flag (2635 -> '2,635').

Acceptance (designer S72):
(a) flag on: value and aria-label read 'Medium Risk: 2,635'.
(b) flag off: the false branch is the raw v3 field, so rendered output is unchanged.
(c) every count kpi-card in the risk band (Critical, High, Medium) goes through
    formatKpiCount under v4Kpis, so the next card cannot drift.
(d) grep 'lumen' in ui/ = 0.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI = os.path.join(ROOT, "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui")
HEADER = os.path.join(UI, "components", "dashboard", "scorecard-header.tsx")
FMT_TS = os.path.join(UI, "lib", "v4-delta-format.ts")

# label -> summary field for every count card that must format under the flag.
# P363: the risk cards are keyed by governed level and use riskCardAria(level, var, cuts).
RISK_KEYS = ("critical", "at_risk", "moderate", "healthy")
COUNT_CARDS = {
    "critical": "critical_count",
    "at_risk": "at_risk_count",
    "moderate": "moderate_count",
}


def _src():
    s = open(HEADER, encoding="utf-8").read()
    s = re.sub(r"\{/\*.*?\*/\}", "", s, flags=re.S)
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    return re.sub(r"(?m)^\s*//.*$", "", s)


def _card_block(src, label):
    """Text of the kpi-card whose aria-label starts with `label:` up to the next kpi-card."""
    if label in RISK_KEYS:
        aria = r'aria-label=\{riskCardAria\("' + re.escape(label) + r'", '
    else:
        aria = r"aria-label=\{`" + re.escape(label) + r": "
    m = re.search(r'<div className="kpi-card[^"]*"\s+role="group" ' + aria, src)
    assert m, f"no kpi-card for {label}"
    nxt = src.find('<div className="kpi-card', m.end())
    return src[m.start(): nxt if nxt != -1 else len(src)]


def _node_ts(ts_path, expr):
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


def _aria_var(block, label):
    """Variable the card aria-label interpolates (template literal or riskCardAria arg)."""
    if label in RISK_KEYS:
        m = re.search(r'aria-label=\{riskCardAria\("' + re.escape(label) + r'", (\w+), cuts\)\}', block)
    else:
        m = re.search(r"aria-label=\{`" + re.escape(label) + r": \$\{(\w+)\}`\}", block)
    assert m, f"{label}: aria-label must interpolate a single variable"
    return m.group(1)


@pytest.mark.parametrize("label,field", list(COUNT_CARDS.items()))
def test_count_card_value_and_aria_use_flag_gated_formatter(label, field):
    src = _src()
    block = _card_block(src, label)
    var = _aria_var(block, label)
    vals = re.findall(r'<div className="kpi-value">\{(\w+)\}</div>', block)
    assert vals == [var], f"{label}: kpi-value must render {var}, got {vals}"
    decl = re.search(r"const " + var + r" = (.+?);", src)
    assert decl, f"{var} not declared"
    assert decl.group(1).strip() == (
        f"v4Kpis ? formatKpiCount(summary.{field}) : summary.{field}"
    ), f"{label}: {decl.group(1)}"


def test_medium_raw_field_not_rendered_directly():
    src = _src()
    body = src[src.index("return (", src.index("function ScorecardHeaderContent")):]
    assert "summary.moderate_count" not in body


def test_formatter_known_answers():
    d = _node_ts(FMT_TS, "[M.formatKpiCount(2635), M.formatKpiCount(2932), M.formatKpiCount(848), M.formatKpiCount(0)]")
    assert d == ["2,635", "2,932", "848", "0"]


def test_flag_on_aria_reads_spec_string():
    # Simulate the template with the real formatter output.
    v = _node_ts(FMT_TS, "M.formatKpiCount(2635)")
    assert f"Moderate: {v}" == "Moderate: 2,635"


def test_no_lumen_in_ui():
    hits = []
    for dp, _, fs in os.walk(UI):
        if "node_modules" in dp:
            continue
        for fn in fs:
            if fn.endswith((".ts", ".tsx", ".css", ".html", ".json")):
                p = os.path.join(dp, fn)
                if "lumen" in open(p, encoding="utf-8", errors="ignore").read().lower():
                    hits.append(p)
    assert hits == []



# ======================================================================
# Section: test_scorecard_dw127.py
# ======================================================================
"""BUG-DW-127: every count KPI card formats under the v4 flag (value + aria-label).

Acceptance (designer S74):
(a) Low Risk, Single-Point Failures and Monitored Services use
    `v4Kpis ? formatKpiCount(summary.X) : summary.X` for both value and aria-label.
(b) Flag off: the false branch is the raw v3 field (unchanged output).
(c) SRLG Groups: under the flag the card is SrlgGroupsV4Card, which formats via
    formatCount for value and aria; the raw v3 card is reachable only when v4Kpis is false.
(d) No count card in the row renders a raw summary.* count field directly.
"""
import os
import re

import pytest

# (merged) names from test_scorecard_dw126 defined above in this file
DISCLOSURE_TS = os.path.join(UI, "lib", "bb-srlg-disclosure.ts")

ALL_COUNT_CARDS = {
    # P363: governed risk cards (keys) use riskCardAria(level, var, cuts).
    "critical": "critical_count",
    "at_risk": "at_risk_count",
    "moderate": "moderate_count",
    "healthy": "healthy_count",
    "Single-Point Failures": "total_single_point_failures",
    "Monitored Services": "total_services",
}


@pytest.mark.parametrize("label,field", list(ALL_COUNT_CARDS.items()))
def test_count_card_flag_gated(label, field):
    src = _src()
    block = _card_block(src, label)
    var = _aria_var(block, label)
    vals = re.findall(r'<div className="kpi-value">\{(\w+)\}</div>', block)
    assert vals == [var], f"{label}: kpi-value must render {var}, got {vals}"
    decl = re.search(r"const " + var + r" = (.+?);", src)
    assert decl, f"{var} not declared"
    assert decl.group(1).strip() == f"v4Kpis ? formatKpiCount(summary.{field}) : summary.{field}"


def test_no_raw_count_field_rendered_in_row():
    src = _src()
    body = src[src.index("return (", src.index("function ScorecardHeaderContent")):]
    for field in ALL_COUNT_CARDS.values():
        assert f"summary.{field}" not in body, field


def test_srlg_v3_card_only_on_flag_off_branch():
    src = _src()
    body = src[src.index("return (", src.index("function ScorecardHeaderContent")):]
    m = re.search(r"\{v4Kpis \? \(\s*<SrlgGroupsV4Card(.*?)\) : \((.*?)\)\}", body, re.S)
    assert m, "SRLG card must be a v4Kpis ternary with SrlgGroupsV4Card on the true branch"
    assert "total={summary.total_srlg_groups}" in m.group(1)
    assert "aria-label={`SRLG Groups: ${summary.total_srlg_groups}`}" in m.group(2)
    assert body.count("summary.total_srlg_groups") == 3  # v4 prop + v3 aria + v3 value


def test_srlg_v4_card_formats_value_and_aria():
    src = _src()
    fn = src[src.index("function SrlgGroupsV4Card"):src.index("function ScorecardHeaderContent")]
    assert "const n = formatCount(total);" in fn
    assert "`SRLG Groups: ${n}, metro and access spans only`" in fn
    assert re.search(r'<div className="kpi-value">\s*\{n\}', fn)
    assert "{total}" not in fn


def test_formatter_known_answers_live_values():
    d = _node_ts(FMT_TS, "[M.formatKpiCount(1585), M.formatKpiCount(8000), M.formatKpiCount(312), M.formatKpiCount(0)]")
    assert d == ["1,585", "8,000", "312", "0"]
    # SRLG card uses a different helper; it must agree for integers so the row is uniform.
    e = _node_ts(DISCLOSURE_TS, "[M.formatCount(1585), M.formatCount(8000), M.formatCount(312)]")
    assert e == d[:3]


# ---------------------------------------------------------------------------
# BUG-DW-137 (designer S98 / P122): raw counts >= 1,000 outside the scorecard header.
# Appended here (not a new file) per @repo-pruner's file-cap request.
# ---------------------------------------------------------------------------
AQ_TSX = os.path.join(UI, "components", "actions", "action-queue-table.tsx")
ST_TSX = os.path.join(UI, "components", "dashboard", "service-table.tsx")
TOPO_TSX = os.path.join(UI, "routes", "topology.tsx")

ACTION_CARDS = {
    "Critical Pending": "critical_pending",
    "Total Pending": "pending_count",
    "In Progress": "in_progress_count",
    "Completed": "completed_count",
}


def _read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def _action_cards_fn():
    src = _read(AQ_TSX)
    start = src.index("function ActionSummaryCards")
    return src[start:src.index("const PAGE_SIZES", start)]


@pytest.mark.parametrize("label,field", list(ACTION_CARDS.items()))
def test_dw137_action_card_value_and_aria_formatted(label, field):
    fn = _action_cards_fn()
    aria = re.search(r"aria-label=\{`" + re.escape(label) + r": \$\{(\w+)\}`\}", fn)
    assert aria, f"{label}: aria-label must interpolate a single variable"
    var = aria.group(1)
    card_end = fn.index("</div>\n      </div>", aria.end()) + len("</div>")
    card = fn[aria.end():card_end]
    vals = re.findall(r'<div className="kpi-value">\{(\w+)\}</div>', card)
    assert vals == [var], f"{label}: kpi-value must render {var}, got {vals}"
    assert f"const {var} = formatCount(summary.{field});" in fn


def test_dw137_action_cards_no_raw_summary_counts():
    fn = _action_cards_fn()
    assert not re.search(r"\{summary\.\w+\}", fn)
    assert not re.search(r"\$\{summary\.\w+\}", fn)
    assert 'import { formatCount } from "@/lib/bb-srlg-disclosure";' in _read(AQ_TSX)


def test_dw137_service_table_pagination_formatted():
    src = _read(ST_TSX)
    nav = src[src.index('aria-label="Service table pagination"'):]
    nav = nav[:nav.index("</span>")]
    assert "of {formatCount(scores.length)}" in nav
    assert "Showing {formatCount((safeCurrentPage - 1) * pageSize + 1)}" in nav
    assert "{formatCount(Math.min(safeCurrentPage * pageSize, scores.length))}" in nav
    assert "of {scores.length}" not in nav
    assert re.search(r"import \{[^}]*\bformatCount\b[^}]*\} from \"@/lib/bb-srlg-disclosure\"", src)


@pytest.mark.parametrize("raw", [
    "${totalSites} sites", "${totalConduits} conduits",
    "${r.site_count} sites", "${r.conduit_count} conduits",
    "{r.site_count} sites", "{r.co_count} COs", "{r.dc_count} DCs",
    "{r.conduit_count} conduits", "{r.span_count} spans",
    "${region.site_count} sites", "${region.conduit_count} conduits",
    "{region.site_count} sites",
])
def test_dw137_topology_region_counts_not_raw(raw):
    assert raw not in _read(TOPO_TSX), f"raw count still rendered: {raw}"


def test_dw137_topology_region_counts_formatted():
    src = _read(TOPO_TSX)
    for s in (
        "${formatCount(totalSites)} sites, ${formatCount(totalConduits)} conduits",
        "${r.region} region: ${formatCount(r.site_count)} sites, ${formatCount(r.conduit_count)} conduits.",
        "{formatCount(r.conduit_count)} conduits \u00b7 {formatCount(r.span_count)} spans",
        "{formatCount(r.site_count)} sites \u00b7 {formatCount(r.co_count)} COs",
        "${region.region} region, ${formatCount(region.site_count)} sites",
        "{formatCount(region.site_count)} sites\n",
    ):
        assert s in src, s


def test_dw137_known_answers_live_values():
    # Live values from designer P122: 3159/6181 pending/completed, 480 critical, 8000 services,
    # 3152/2610 region spans, 2969 overview sites.
    d = _node_ts(DISCLOSURE_TS, "[3159,6181,480,8000,3152,2610,2969,999,1000,0].map(M.formatCount)")
    assert d == ["3,159", "6,181", "480", "8,000", "3,152", "2,610", "2,969", "999", "1,000", "0"]
    # Uniform with the header formatter used beside it under the v4 flag.
    k = _node_ts(FMT_TS, "[3159,6181,8000,3152].map(M.formatKpiCount)")
    assert k == d[:2] + [d[3], d[4]]


# --- BUG-DW-147: APG sortable table headers (WCAG 4.1.2 / 2.1.1) ---------------
HX_TSX = os.path.join(UI, "components", "hazards", "hazard-crosswalk-table.tsx")
HS_TSX = os.path.join(UI, "components", "hazards", "hazard-summary-table.tsx")
THEME_CSS = os.path.join(UI, "styles", "lakelink-theme.css")
DW147_FILES = {ST_TSX: 1, HX_TSX: 4, HS_TSX: 3}  # expected sortable headers per file


def _th_open_tags(src):
    return re.findall(r"<th\b[^>]*>", src)


def _sort_fn_body(src, name):
    m = re.search(r"const " + name + r" = \(field: SortField[^)]*\) => \(\{?(.*?)\n  \}?\);", src, re.S)
    return m.group(1) if m else ""


@pytest.mark.parametrize("path", list(DW147_FILES))
def test_dw147_no_focusable_or_role_th(path):
    src = _read(path)
    for tag in _th_open_tags(src):
        assert "tabIndex" not in tag, tag
        assert "onKeyDown" not in tag and "onClick" not in tag, tag
        assert "role=" not in tag, tag
    assert 'role="columnheader"' not in src and 'role: "columnheader"' not in src
    # sortProps spreads onto the th, so it must carry aria-sort only.
    body = _sort_fn_body(src, "sortProps")
    if body:
        for bad in ("tabIndex", "onKeyDown", "onClick", "role", "cursor"):
            assert bad not in body, f"sortProps still has {bad}"
        assert '"aria-sort"' in body


@pytest.mark.parametrize("path,count", list(DW147_FILES.items()))
def test_dw147_each_sortable_th_has_one_button(path, count):
    src = _read(path)
    cells = re.findall(r"<th\b([^>]*)>(.*?)</th>", src, re.S)
    sortable = [(a, body) for a, body in cells if "aria-sort" in a or "sortProps" in a]
    assert len(sortable) == count, (path, len(sortable))
    for a, body in sortable:
        n_btn = body.count("<button") + body.count("sortButton(")
        assert n_btn == 1, body
    if "sortButton(" in src:
        fn = _sort_fn_body(src, "sortButton")
        assert fn.count("<button") == 1 and 'type="button"' in fn and 'className="th-sort-button"' in fn
        assert '<span aria-hidden="true">{sortIndicator(field)}</span>' in fn
    else:
        btn = re.search(r"<button[^>]*th-sort-button[^>]*>(.*?)</button>", src, re.S).group(1)
        assert '<span aria-hidden="true">' in btn and "▲" in btn


@pytest.mark.parametrize("path", list(DW147_FILES))
def test_dw147_glyphs_only_inside_aria_hidden(path):
    src = _read(path)
    # Every sort glyph literal in JSX/expressions must sit in the indicator helper or an aria-hidden span.
    for line in src.splitlines():
        if ("▲" in line or "▼" in line) and "sortIndicator = " not in line:
            stripped = line.strip()
            if stripped.startswith("sortField ==="):
                continue  # body of the sortIndicator arrow
            assert 'aria-hidden="true"' in line, line


def test_dw147_css_button_rules():
    css = _read(THEME_CSS)
    base = re.search(r"(?m)^\.th-sort-button \{(.*?)\}", css, re.S).group(1)
    for decl in ("font: inherit", "color: inherit", "background: none", "border: 0", "width: 100%", "cursor: pointer"):
        assert decl in base, decl
    ring = re.search(r"(?m)^\.data-table th \.th-sort-button:focus-visible \{(.*?)\}", css, re.S).group(1)
    assert "var(--lf-white)" in ring  # dark-teal global ring would be 1:1 on the dark-teal th
    assert re.search(r"@media \(max-width: 767px\) \{\s*\.th-sort-button \{ min-height: 44px; \}", css)
    # The old focusable-th rule is gone (th is no longer focusable).
    assert "th[aria-sort]:focus-visible" not in css


def test_dw147_brand():
    for p in list(DW147_FILES) + [THEME_CSS]:
        assert "lumen" not in _read(p).lower(), p


# --- BUG-DW-150: table-scroll keyboard region on ALL 5 populated data tables ---
CONDUITS_TSX = os.path.join(UI, "routes", "conduits.tsx")
DW150_FILES = [AQ_TSX, CONDUITS_TSX, ST_TSX, HS_TSX, HX_TSX]
DW150_LABELS = {
    AQ_TSX: "Action queue table, scrolls horizontally",
    CONDUITS_TSX: "Conduit table, scrolls horizontally",
    # BUG-DW-154: house wording ', scrolls horizontally' (matches /actions and /conduits).
    ST_TSX: "Service resilience scores, scrolls horizontally",
    HS_TSX: "Active hazard summary, scrolls horizontally",
    HX_TSX: "Hazard span crosswalk matrix, scrolls horizontally",
}


@pytest.mark.parametrize("path", DW150_FILES)
def test_dw150_populated_table_has_scroll_region(path):
    """Every populated data table uses className='data-table table-scroll' +
    tabIndex={0} + role='region' + a static aria-label."""
    src = _read(path)
    assert '"data-table table-scroll"' in src, f"{path}: missing table-scroll class"
    # tabIndex={0} on the scroll wrapper
    m = re.search(r'className="data-table table-scroll"[^>]*tabIndex=\{0\}', src, re.S)
    if not m:
        m = re.search(r'tabIndex=\{0\}[^>]*className="data-table table-scroll"', src, re.S)
    assert m, f"{path}: table-scroll wrapper missing tabIndex={{0}}"


@pytest.mark.parametrize("path", DW150_FILES)
def test_dw150_scroll_wrapper_role_and_label(path):
    """The scroll wrapper has role='region' and a static aria-label."""
    src = _read(path)
    # Find the scroll wrapper opening tag
    idx = src.index('"data-table table-scroll"')
    tag_end = src.index(">", idx)
    tag = src[idx:tag_end]
    assert 'role="region"' in tag, f"{path}: missing role=region"
    expected_label = DW150_LABELS[path]
    assert f'aria-label="{expected_label}"' in tag, f"{path}: missing or wrong aria-label"


@pytest.mark.parametrize("path", DW150_FILES)
def test_dw150_scroll_hint_present(path):
    """Each file has the aria-hidden scroll hint before the table."""
    src = _read(path)
    assert 'className="text-caption table-scroll-hint"' in src, f"{path}: missing scroll hint"
    assert 'aria-hidden="true"' in src
    assert "Scroll for more columns" in src


def test_dw150_empty_and_error_wrappers_no_scroll():
    """Empty-state and error-fallback wrappers must NOT use table-scroll."""
    for path in [ST_TSX, HS_TSX, HX_TSX]:
        src = _read(path)
        for m in re.finditer(r'className="data-table[^"]*"', src):
            classes = m.group(0)
            # Check what follows this div — if it contains empty-state or error-fallback
            snippet = src[m.start():m.start() + 300]
            if "empty-state" in snippet or "error-fallback" in snippet:
                assert "table-scroll" not in classes, (
                    f"{path}: empty/error wrapper must not have table-scroll: {classes}"
                )


def test_dw150_brand():
    for p in DW150_FILES:
        assert "lumen" not in _read(p).lower(), p


# --- BUG-DW-154: detached pagination card + house aria-label wording ---
DW154_NAV_FILES = [ST_TSX, HS_TSX]


def _nav_classes(src):
    return re.findall(r'<nav\s+className="([^"]*pagination-bar[^"]*)"', src)


@pytest.mark.parametrize("path", DW154_NAV_FILES)
def test_dw154_pagination_nav_is_detached(path):
    """Pagination sits outside the white table card (DW-150), so it must use the
    BUG-DW-103 detached card pattern like /actions."""
    navs = _nav_classes(_read(path))
    assert navs, f"{path}: no pagination nav found"
    for cls in navs:
        assert "pagination-bar-detached" in cls.split(), f"{path}: {cls}"


def test_dw154_actions_reference_pattern_unchanged():
    assert "pagination-bar-detached" in " ".join(_nav_classes(_read(AQ_TSX)))


@pytest.mark.parametrize("path", DW150_FILES)
def test_dw154_region_label_house_wording(path):
    """Every table scroll region label ends with ', scrolls horizontally'."""
    src = _read(path)
    labels = re.findall(r'role="region"\s+aria-label="([^"]+)"', src)
    assert labels, f"{path}: no region label"
    assert all(lbl.endswith(", scrolls horizontally") for lbl in labels), labels
    assert ", scrollable" not in src


def test_dw154_detached_css_rule_exists():
    assert re.search(r"\.pagination-bar-detached\s*\{", _read(THEME_CSS))


def test_dw154_brand():
    for p in DW150_FILES:
        assert "lumen" not in _read(p).lower(), p



# ======================================================================
# Section: test_scorecard_dw129.py
# ======================================================================
"""BUG-DW-129 + BUG-DW-097: SRLG Groups v4 card '(metro/access)' qualifier.

DW-129 / DW-097 item 2: the visual slash qualifier is aria-hidden; speech comes only from the
card role=group aria-label ('metro and access'), with no sr-only duplicate.
DW-097 item 1: v4-only .kpi-sub--disclosure modifier = solid iron #4D4D4D; v3 .kpi-sub unchanged.
DW-097 item 3: .mobile-tree-diversity-summary wraps (already shipped in BUG-DW-106; pinned here).
"""
import glob
import hashlib
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
UI_dw129 = os.path.join(HERE, "..", "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui")
HEADER_dw129 = os.path.join(UI_dw129, "components", "dashboard", "scorecard-header.tsx")
CSS = os.path.join(UI_dw129, "styles", "lakelink-theme.css")

# sha256 of the flag-off (v3) SRLG card branch and the base .kpi-sub rule at HEAD 430e05a.
V3_SRLG_BRANCH_SHA = "bb907dca76000fddfa2ee3920b2a47ceb7e2d1ef1d817e51313bf99ba7bfedbe"
KPI_SUB_RULE_SHA = "9be55cdc3f1b77e70049ec74ed786ecbc38783b622b40abd94f0cf41a4ad100e"


def _read_dw129(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def _strip_jsx_comments(src):
    return re.sub(r"\{/\*.*?\*/\}", "", src, flags=re.S)


def _v4_card(src):
    return src[src.index("function SrlgGroupsV4Card"):src.index("function ScorecardHeaderContent")]


def _enclosing_open_tags(src, pos):
    """Open JSX tags enclosing pos (simple stack scan; ignores self-closing and {..} bodies)."""
    stack = []
    for m in re.finditer(r"<(/?)([A-Za-z][\w.]*)((?:[^<>{}]|\{[^{}]*\})*?)(/?)>", src[:pos]):
        closing, name, attrs, selfclose = m.group(1), m.group(2), m.group(3), m.group(4)
        if selfclose:
            continue
        if closing:
            while stack and stack[-1][0] != name:
                stack.pop()
            if stack:
                stack.pop()
        else:
            stack.append((name, attrs))
    return stack


def test_every_metro_access_render_in_ui_is_aria_hidden():
    """(a) ui/-wide: every JSX render of ${METRO_ACCESS} is inside an aria-hidden element."""
    files = glob.glob(os.path.join(UI_dw129, "**", "*.tsx"), recursive=True)
    assert files
    hits = 0
    for f in files:
        src = _strip_jsx_comments(_read_dw129(f))
        for m in re.finditer(r"\$\{METRO_ACCESS\}", src):
            hits += 1
            tags = _enclosing_open_tags(src, m.start())
            assert any('aria-hidden="true"' in attrs for _, attrs in tags), (
                os.path.relpath(f, UI_dw129), src[src.rfind("\n", 0, m.start()) + 1: src.find("\n", m.end())].strip())
    # scorecard-header (1) + service-table (1) + topology (2)
    assert hits >= 4, hits


def test_v4_card_qualifier_aria_hidden_no_sr_only_duplicate():
    card = _strip_jsx_comments(_v4_card(_read_dw129(HEADER_dw129)))
    assert ('{partial && <span className="kpi-sub kpi-sub--disclosure" aria-hidden="true">'
            '{`\\u00A0${METRO_ACCESS}`}</span>}') in card
    # spoken form comes only from the group aria-label: no sr-only span, no METRO_ACCESS_SPOKEN
    assert "sr-only" not in card
    assert "METRO_ACCESS_SPOKEN" not in card


def test_v4_card_aria_label_spoken_form_never_slash():
    """(b) aria-label contains 'metro and access' while partial, never '/'."""
    card = _v4_card(_read_dw129(HEADER_dw129))
    m = re.search(r"const aria = partial\s*\?\s*`([^`]*)`\s*:\s*`([^`]*)`;", card)
    assert m, "aria ternary not found"
    partial_lbl, full_lbl = m.group(1), m.group(2)
    assert "metro and access" in partial_lbl
    assert "/" not in partial_lbl and "/" not in full_lbl
    assert 'role="group" aria-label={aria}' in card


def test_comment_corrected():
    card = _v4_card(_read_dw129(HEADER_dw129))
    assert "speech comes from the card aria-label */" not in card
    assert "does NOT hide its children" in card and "aria-hidden" in card


def test_flag_off_v3_srlg_card_byte_identical():
    """(c) v3 SRLG branch unchanged vs HEAD 430e05a."""
    src = _read_dw129(HEADER_dw129)
    m = re.search(r"\{v4Kpis \? \(\s*<SrlgGroupsV4Card(.*?)\) : \((.*?)\)\}", src, re.S)
    assert m
    assert hashlib.sha256(m.group(2).encode()).hexdigest() == V3_SRLG_BRANCH_SHA
    assert "kpi-sub--disclosure" not in m.group(2)


def test_base_kpi_sub_rule_byte_identical():
    css = _read_dw129(CSS)
    rule = re.search(r"(?m)^\.kpi-sub \{[^}]*\}", css).group(0)
    assert hashlib.sha256(rule.encode()).hexdigest() == KPI_SUB_RULE_SHA


def _rel_lum(hex_):
    h = hex_.lstrip("#")
    def ch(c):
        c = int(c, 16) / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(h[i:i + 2]) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def test_disclosure_modifier_solid_iron():
    """DW-097 item 1: solid #4D4D4D, more specific than .kpi-sub, contrast >= 7:1 on white."""
    css = re.sub(r"/\*.*?\*/", "", _read_dw129(CSS), flags=re.S)
    m = re.search(r"(?m)^\.kpi-sub\.kpi-sub--disclosure \{([^}]*)\}", css)
    assert m, "modifier rule missing"
    color = re.search(r"color:\s*(#[0-9A-Fa-f]{6})\s*;", m.group(1)).group(1)
    assert color.upper() == "#4D4D4D"
    ratio = (1.0 + 0.05) / (_rel_lum(color) + 0.05)
    assert ratio >= 7.0, ratio
    assert "rgba" not in m.group(1)


def test_mobile_diversity_summary_wraps():
    """DW-097 item 3 (closed by BUG-DW-106): pinned so it cannot regress."""
    css = re.sub(r"/\*.*?\*/", "", _read_dw129(CSS), flags=re.S)
    m = re.search(r"(?m)^\.mobile-tree-diversity-summary \{([^}]*)\}", css)
    assert m and re.search(r"flex-wrap:\s*wrap", m.group(1))


def test_no_lumen_in_ui_dw129():
    """(d) branding mandate."""
    for f in glob.glob(os.path.join(UI_dw129, "**", "*"), recursive=True):
        if os.path.isfile(f) and f.endswith((".tsx", ".ts", ".css")):
            assert "lumen" not in _read_dw129(f).lower(), f



# ======================================================================
# Section: test_scorecard_header_alert_dw170.py
# ======================================================================
"""BUG-DW-170 regression tests: ScorecardHeader ErrorBoundary fallback announces failure (WCAG 4.1.3).

Acceptance (from @designer S116):
  * scorecard-header.tsx fallbackRender outer container carries role="alert".
  * Message text, kpi-row/kpi-card classes and the real Retry <button> wired to
    resetErrorBoundary are unchanged.
  * Every fallbackRender in ui/ now has role="alert" on its first rendered element
    (ScorecardHeader was the last one without it).
  * grep lumen = 0 in the touched component.
The TSX is parsed as text because serverless has no JSX transpiler.
These tests fail on HEAD b5dba6b and pass after the fix.
"""
import pathlib
import re

_UI = pathlib.Path(__file__).resolve().parent.parent / (
    "apps/resilience-scorecard/src/resilience_scorecard/ui"
)
_HEADER = _UI / "components/dashboard/scorecard-header.tsx"
_MESSAGE = "Failed to load summary"
_ALLOWED_ROLE = re.compile(r'role="alert"|role=\{announce \? "alert" : undefined\}')
# BUG-DW-178: fallbacks moved from <ErrorBoundary fallbackRender> to <RetryBoundary fallback>.
_FALLBACK = "fallback={(retryButton) =>"
_END = "</RetryBoundary>"
_SHARED = _UI / "components/ui/retry-boundary.tsx"


def _src_dw170() -> str:
    return _HEADER.read_text(encoding="utf-8")


def _fallback_body(src: str, start: int) -> str:
    """Text of a fallbackRender arrow from its '=>' up to the first JSX tag close."""
    arrow = src.find("=>", start)
    lt = src.find("<", arrow)
    gt = src.find(">", lt)
    return src[lt : gt + 1]


def test_header_fallback_outer_has_role_alert():
    src = _src_dw170()
    i = src.find(_FALLBACK)
    assert i >= 0
    tag = _fallback_body(src, i)
    assert 'className="kpi-row"' in tag, tag
    assert 'role="alert"' in tag, tag


def test_header_fallback_keeps_message_and_kpi_card():
    src = _src_dw170()
    i = src.find(_FALLBACK)
    assert i >= 0
    block = src[i : src.find(_END, i)]
    assert _MESSAGE in block
    assert 'className="kpi-card"' in block


def test_header_retry_is_real_button_wired_to_reset():
    src = _src_dw170()
    i = src.find(_MESSAGE)
    block = src[i : src.find("</div>", i)]
    assert "{retryButton}" in block, block
    assert 'role="button"' not in block
    shared = _SHARED.read_text(encoding="utf-8")
    assert re.search(r"<RetryButton[^>]*onRetry=\{resetErrorBoundary\}", shared)
    assert re.search(r'<button\s+ref=\{buttonRef\}\s+type="button"', shared)
    assert re.search(r">\s*Retry\s*</button>", shared)


def test_header_has_single_alert_not_nested():
    src = _src_dw170()
    i = src.find(_FALLBACK)
    assert i >= 0
    block = src[i : src.find(_END, i)]
    assert block.count('role="alert"') == 1


def test_every_fallback_render_in_ui_has_alert_role():
    missing = []
    for p in sorted(_UI.rglob("*.tsx")):
        if p == _SHARED:  # delegates to the caller's fallback; it renders no container itself
            continue
        src = p.read_text(encoding="utf-8")
        for m in re.finditer(r"fallbackRender=\{|fallback=\{(?=\(retryButton\) =>)", src):
            tag = _fallback_body(src, m.end())
            if not _ALLOWED_ROLE.search(tag):
                line = src.count("\n", 0, m.start()) + 1
                missing.append(f"{p.relative_to(_UI)}:{line} {tag}")
    assert missing == [], missing


def test_no_lumen_in_header():
    assert "lumen" not in _src_dw170().lower()
