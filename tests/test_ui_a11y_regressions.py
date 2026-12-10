"""UI / accessibility regression tests (consolidated per-ticket modules).

Merged by @devops P395 (for @qa P378) from 13 per-ticket modules:
  - test_amber_nontext_contrast_dw193.py
  - test_arrow_glyph_aria_dw175.py
  - test_disabled_focus_ring_dw187.py
  - test_error_fallback_role_dw168.py
  - test_hamburger_lucide_dw181.py
  - test_info_tooltip_clamp_dw180.py
  - test_mobile_coverage_filter_p62.py
  - test_revenue_card_null_dw190.py
  - test_root_focus_dw160.py
  - test_score_band_dw189.py
  - test_service_table_dw125.py
  - test_srlg_severity_contrast_dw136.py
  - test_svg_label_scale_dw131.py
Each section keeps its source module code verbatim; module-level names that
collided across modules carry the section suffix (e.g. _read_dw088).
"""
import json
import os
import pathlib
import pytest
import re
import shutil
import subprocess
import tempfile
import textwrap
from pathlib import Path


# ============================================================================
# Section DW193 (merged from tests/test_amber_nontext_contrast_dw193.py, P395/P378)
# ============================================================================

"""BUG-DW-193: Medium Risk KPI stripe and fair score gauge used amber #F9A825 (1.97:1 white, 1.61:1 platinum).

Binding @designer S146 (WCAG 1.4.11 non-text contrast, 1.4.1 use of colour).
Fix: new --lf-risk-amber-strong #B45309 (5.02:1 white / 4.10:1 platinum) for .kpi-card.warning
and --score-fair; #F9A825 kept only for decorative dots. The gauge meter exposes its band label as
aria-valuetext. Static CSS resolver + WCAG contrast maths, no npm needed.
Project: Lakelink Fiber - Provable Resilience Intelligence
"""



ROOT_dw193 = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
UI_dw193 = os.path.join(ROOT_dw193, "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui")
CSS_dw193 = os.path.join(UI_dw193, "styles", "lakelink-theme.css")
TABLE_dw193 = os.path.join(UI_dw193, "components", "dashboard", "service-table.tsx")
BAND_TS_dw193 = os.path.join(UI_dw193, "lib", "score-band.ts")
BANNED_dw193 = "lu" + "men"
WHITE_dw193 = "#FFFFFF"
PLATINUM_dw193 = "#E8E8E8"
# @designer (c): orange brand stripe is out of scope. It passes on the white card interior (3.15:1)
# but is 2.57:1 against the platinum page; reported, not changed.
PLATINUM_EXEMPT_STRIPES = {"high"}


def _read_dw193(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def _strip_comments_dw193(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def _root_vars_dw193(css):
    css = _strip_comments_dw193(css)
    m = re.search(r":root\s*\{(.*?)\n\}", css, flags=re.S)
    assert m, ":root block not found"
    return dict(re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", m.group(1)))


def _resolve_dw193(value, vars_, depth=0):
    value = value.strip()
    assert depth < 10, "var() cycle: " + value
    m = re.fullmatch(r"var\((--[\w-]+)(?:\s*,\s*([^)]+))?\)", value)
    if m:
        # var(--x, fallback): the fallback only applies when --x is undefined
        name, fallback = m.group(1), m.group(2)
        return _resolve_dw193(vars_[name] if name in vars_ else fallback, vars_, depth + 1)
    assert re.fullmatch(r"#[0-9A-Fa-f]{6}", value), "unresolvable colour: " + value
    return value.upper()


def _lum_dw193(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _cr(a, b):
    la, lb = _lum_dw193(a), _lum_dw193(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _top_level_rules_dw193(css, selector_regex, prop):
    """Return {modifier: value} for top-level (non-@media) rules."""
    css = _strip_comments_dw193(css)
    out = {}
    depth = 0
    # walk braces so @media / @supports nested rules are skipped
    top = []
    buf = ""
    for ch in css:
        if ch == "{":
            depth += 1
        buf += ch
        if ch == "}":
            depth -= 1
            if depth == 0:
                top.append(buf)
                buf = ""
    for block in top:
        if block.lstrip().startswith("@"):
            continue
        sel, _, body = block.partition("{")
        for s in sel.split(","):
            m = re.fullmatch(selector_regex, s.strip())
            if m:
                pm = re.search(prop + r"\s*:\s*([^;]+);", body)
                if pm:
                    out[m.group(1)] = pm.group(1).strip()
    return out


@pytest.fixture(scope="module")
def css():
    return _read_dw193(CSS_dw193)


@pytest.fixture(scope="module")
def vars_(css):
    return _root_vars_dw193(css)


# --- known-answer checks on the contrast helper (WCAG reference values) ---
def test_contrast_helper_known_answers_dw193():
    assert round(_cr("#000000", "#FFFFFF"), 2) == 21.0
    assert round(_cr("#F9A825", WHITE_dw193), 2) == 1.97
    assert round(_cr("#F9A825", PLATINUM_dw193), 2) == 1.61
    assert round(_cr("#B45309", WHITE_dw193), 2) == 5.02
    assert round(_cr("#B45309", PLATINUM_dw193), 2) == 4.10


# --- (a) token ---
def test_strong_amber_token_defined(vars_):
    assert _resolve_dw193("var(--lf-risk-amber-strong)", vars_) == "#B45309"


def test_decorative_amber_kept(vars_):
    assert _resolve_dw193("var(--lf-risk-amber)", vars_) == "#F9A825"


def test_warning_stripe_uses_strong_amber(css):
    stripes = _top_level_rules_dw193(css, r"\.kpi-card\.([\w-]+)", "border-left-color")
    assert stripes.get("warning") == "var(--lf-risk-amber-strong)"


def test_score_fair_uses_strong_amber(vars_):
    assert vars_["--score-fair"].strip() == "var(--lf-risk-amber-strong)"


# --- every stripe >= 3:1 on white card interior; >= 3:1 on platinum page (orange exempt) ---
def test_every_kpi_stripe_contrast(css, vars_):
    stripes = _top_level_rules_dw193(css, r"\.kpi-card\.([\w-]+)", "border-left-color")
    assert {"critical", "high", "warning", "success"} <= set(stripes), stripes
    bad = []
    for mod, val in stripes.items():
        col = _resolve_dw193(val, vars_)
        if _cr(col, WHITE_dw193) < 3.0:
            bad.append((mod, col, "white", round(_cr(col, WHITE_dw193), 2)))
        if mod not in PLATINUM_EXEMPT_STRIPES and _cr(col, PLATINUM_dw193) < 3.0:
            bad.append((mod, col, "platinum", round(_cr(col, PLATINUM_dw193), 2)))
    assert not bad, bad


# --- every gauge-fill band >= 3:1 on the white gauge interior (DW-145) and fair also on platinum ---
def test_every_gauge_fill_contrast(css, vars_):
    fills = _top_level_rules_dw193(css, r"\.score-gauge \.gauge-fill\.([\w-]+)", "background")
    # P363 §8.2: gauge keys are the governed levels; moderate reuses --score-fair (strong amber).
    assert set(fills) == {"healthy", "moderate", "at_risk", "critical"}, fills
    bad = [(k, _resolve_dw193(v, vars_), round(_cr(_resolve_dw193(v, vars_), WHITE_dw193), 2))
           for k, v in fills.items() if _cr(_resolve_dw193(v, vars_), WHITE_dw193) < 3.0]
    assert not bad, bad
    fair = _resolve_dw193(fills["moderate"], vars_)
    assert _cr(fair, PLATINUM_dw193) >= 3.0


def test_gauge_interior_is_white(css):
    bars = _top_level_rules_dw193(css, r"(\.score-gauge \.gauge-bar)", "background")
    assert bars.get(".score-gauge .gauge-bar") == "var(--lf-white)"


def test_no_nontext_use_of_pale_amber(css):
    """#F9A825 may only colour decorative dots; never a stripe, gauge fill or score token."""
    body = _strip_comments_dw193(css)
    uses = re.findall(r"([^{}]*)\{[^{}]*var\(--lf-risk-amber\)[^{}]*\}", body)
    sels = [u.strip() for u in uses]
    for s in sels:
        assert "kpi-card" not in s and "gauge-fill" not in s, s
    assert "--score-fair: var(--lf-risk-amber)" not in body


# --- (b) every band has a text label (WCAG 1.4.1) ---
def test_every_band_has_label():
    ts = _read_dw193(BAND_TS_dw193)
    # P363: governed labels (V4-KPI-COPY-SPEC §8.1).
    for key, label in [("critical", "Critical"), ("at_risk", "At Risk"), ("moderate", "Moderate"), ("healthy", "Healthy")]:
        assert f'{key}: "{label}",' in ts


def test_gauge_exposes_band_label():
    src = _read_dw193(TABLE_dw193)
    gauge = src[src.index("function ScoreGauge"):src.index("const PAGE_SIZES")]
    assert "const band = scoreBand(score);" in gauge
    assert "aria-valuetext={`${score.toFixed(1)} out of 100, ${band.label}`}" in gauge
    assert "gauge-fill ${band.key}" in gauge


# --- BUG-DW-194: regression guard, pale amber only via --lf-risk-amber on the mock-badge dot ---
PALE_AMBER = "#F9A825"
PALE_AMBER_TOKEN = "--lf-risk-amber"
PALE_AMBER_CONSUMERS = {".data-source-badge.mock .dot"}


def test_only_decorative_token_resolves_to_pale_amber(vars_):
    offenders = []
    for name, val in vars_.items():
        if name == PALE_AMBER_TOKEN:
            continue
        try:
            col = _resolve_dw193(val, vars_)
        except AssertionError:
            continue  # non-colour token (sizes, fonts, shadows)
        if col == PALE_AMBER:
            offenders.append(name)
    assert not offenders, offenders


def test_dead_rating_tokens_removed(vars_):
    assert not [n for n in vars_ if n.startswith("--rating-")], "dead --rating-* tokens are back"


def test_pale_amber_consumer_allowlist(css):
    body = _strip_comments_dw193(css)
    sels = set()
    for m in re.finditer(r"([^{}]*)\{([^{}]*)\}", body):
        if re.search(r"var\(" + re.escape(PALE_AMBER_TOKEN) + r"\)", m.group(2)) or PALE_AMBER.lower() in m.group(2).lower():
            sel = m.group(1).strip()
            if not sel.startswith(":root"):
                sels.add(sel)
    assert sels <= PALE_AMBER_CONSUMERS, sels - PALE_AMBER_CONSUMERS


def test_no_ts_consumer_of_rating_or_pale_amber():
    hits = []
    for d, _, files in os.walk(UI_dw193):
        if "node_modules" in d:
            continue
        for f in files:
            if f.endswith((".ts", ".tsx")):
                src = _read_dw193(os.path.join(d, f))
                if "--rating-" in src or PALE_AMBER.lower() in src.lower():
                    hits.append(f)
    assert not hits, hits


def test_gauge_band_announced_once():
    """title on the role=meter span doubles the band as an accessible description."""
    src = _read_dw193(TABLE_dw193)
    gauge = src[src.index("function ScoreGauge"):src.index("const PAGE_SIZES")]
    meter_open = gauge[gauge.index('role="meter"'):gauge.index(">", gauge.index("aria-label="))]
    assert "title=" not in meter_open
    assert '<span className="gauge-bar" aria-hidden="true" title={band.label}>' in gauge


# --- branding ---
def test_brand_grep_zero():
    for p in (CSS_dw193, TABLE_dw193, __file__):
        assert BANNED_dw193 not in _read_dw193(p).lower(), p


# ============================================================================
# Section DW175 (merged from tests/test_arrow_glyph_aria_dw175.py, P395/P378)
# ============================================================================

"""BUG-DW-175: decorative U+2192 arrows in visible JSX text must not be spoken.

Every U+2192 that appears in JSX text in ui/**/*.tsx (comments excluded) must sit
inside an element with aria-hidden="true" or an element that carries an aria-label
(which replaces the computed name). Conduit endpoints must expose "to" to AT.

Negative check: these tests fail on e47f230.
"""


REPO = Path(os.environ.get("PRI_REPO", Path(__file__).resolve().parents[1]))
UI_dw175 = REPO / "apps/resilience-scorecard/src/resilience_scorecard/ui"
TOPOLOGY = UI_dw175 / "routes/topology.tsx"
ARROW = "\u2192"

TAG_RE = re.compile(
    r"<(/?)([A-Za-z][\w.]*)"
    r"((?:[^<>\"'{}]|\"[^\"]*\"|'[^']*'|\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\})*?)"
    r"(/?)>",
    re.S,
)


def strip_comments(src: str) -> str:
    """Blank out comments (keep offsets) so arrows in comments are ignored."""
    def blank(m):
        return re.sub(r"[^\n]", " ", m.group(0))

    src = re.sub(r"\{/\*.*?\*/\}", blank, src, flags=re.S)
    src = re.sub(r"/\*.*?\*/", blank, src, flags=re.S)
    src = re.sub(r"(?<![:\w\"'])//[^\n]*", blank, src)
    return src


def ancestors_at(src: str, pos: int):
    """Return the open-element stack (name, attrs) enclosing offset pos."""
    stack = []
    for m in TAG_RE.finditer(src, 0, pos):
        closing, name, attrs, selfclose = m.groups()
        if selfclose:
            continue
        if closing:
            for i in range(len(stack) - 1, -1, -1):
                if stack[i][0] == name:
                    del stack[i:]
                    break
        else:
            stack.append((name, attrs))
    return stack


NAME_FROM_LABEL_TAGS = {"a", "Link", "button", "Button"}


def is_silenced(stack) -> bool:
    """aria-hidden on any ancestor silences; aria-label only replaces the content name
    on link/button-like elements (a dialog/region aria-label does NOT hide its text)."""
    for name, attrs in stack:
        if re.search(r'aria-hidden=("true"|\{true\})', attrs):
            return True
        if "aria-label" in attrs and (
            name in NAME_FROM_LABEL_TAGS or re.search(r'role="(button|link)"', attrs)
        ):
            return True
    return False


def unsilenced_arrows():
    bad = []
    for f in sorted(UI_dw175.rglob("*.tsx")):
        if "node_modules" in f.parts:
            continue
        src = strip_comments(f.read_text(encoding="utf-8"))
        for m in re.finditer(ARROW, src):
            # Only JSX text: skip arrows inside JS string literals on the same line
            line_start = src.rfind("\n", 0, m.start()) + 1
            prefix = src[line_start:m.start()]
            if prefix.count('"') % 2 == 1 or prefix.count("`") % 2 == 1:
                continue
            if not is_silenced(ancestors_at(src, m.start())):
                line = src.count("\n", 0, m.start()) + 1
                bad.append(f"{f.relative_to(UI_dw175)}:{line}")
    return bad


def test_ui_dir_exists():
    assert TOPOLOGY.is_file()


def test_no_unsilenced_arrow_in_jsx_text():
    bad = unsilenced_arrows()
    assert bad == [], f"U+2192 spoken by screen readers at: {bad}"


def test_scanner_detects_unsilenced_arrow():
    sample = '<p className="x">\n  <a href="/">Next \u2192</a>\n</p>'
    pos = sample.index(ARROW)
    assert not is_silenced(ancestors_at(sample, pos))


def test_scanner_region_label_does_not_silence():
    s = '<div role="dialog" aria-label="Details">\n  <dd>A \u2192 B</dd>\n</div>'
    assert not is_silenced(ancestors_at(s, s.index(ARROW)))


def test_scanner_accepts_aria_hidden_and_label():
    hidden = '<p aria-hidden="true">Scroll \u2192</p>'
    labelled = '<Link to="/a" search={{ x: 1 }} aria-label={`Open ${id}`}>Open \u2192</Link>'
    for s in (hidden, labelled):
        assert is_silenced(ancestors_at(s, s.index(ARROW)))


def test_scanner_ignores_comments():
    s = strip_comments("// a \u2192 b\n{/* c \u2192 d */}\nconst u = 'https://x';")
    assert ARROW not in s
    assert "https://x" in s


def test_service_table_link_uses_lucide_arrow():
    src = TOPOLOGY.read_text(encoding="utf-8")
    assert "View in Service Table \u2192" not in src
    assert re.search(r"import \{[^}]*\bArrowRight\b[^}]*\} from \"lucide-react\"", src)
    m = re.search(r'className="path-trace-link"\s*>(.*?)</Link>', src, re.S)
    assert m, "path-trace-link not found"
    body = m.group(1)
    assert "View in Service Table" in body
    assert re.search(r'<ArrowRight[^>]*aria-hidden="true"[^>]*focusable="false"', body)
    assert 'size={14}' in body and 'strokeWidth={1.5}' in body


def test_region_drill_hint_arrow_hidden():
    src = TOPOLOGY.read_text(encoding="utf-8")
    assert "Click to explore \u2192\n" not in src
    assert 'Click to explore <tspan aria-hidden="true">\u2192</tspan>' in src


def test_endpoints_expose_to_for_at():
    src = TOPOLOGY.read_text(encoding="utf-8")
    assert "{detailConduit.site_a_id} \u2192 {detailConduit.site_z_id}" not in src
    m = re.search(r"<dt>Endpoints</dt>\s*<dd>(.*?)</dd>", src, re.S)
    assert m, "Endpoints <dd> not found"
    dd = strip_comments(m.group(1))
    assert '<span aria-hidden="true">\u2192</span>' in dd
    assert '<span className="sr-only">to</span>' in dd
    assert dd.index("site_a_id") < dd.index("sr-only") < dd.index("site_z_id")


@pytest.mark.parametrize("rel", [
    "routes/conduits.tsx",
    "components/dashboard/service-table.tsx",
    "components/actions/action-queue-table.tsx",
    "components/hazards/hazard-crosswalk-table.tsx",
    "components/hazards/hazard-summary-table.tsx",
])
def test_scroll_hints_remain_aria_hidden(rel):
    src = (UI_dw175 / rel).read_text(encoding="utf-8")
    assert re.search(r'aria-hidden="true"[^>]*>\s*Scroll for more columns \u2192', src)


def test_open_action_link_keeps_aria_label():
    src = TOPOLOGY.read_text(encoding="utf-8")
    m = re.search(r'className="panel-action-link"\s*aria-label=\{`Open actions for SRLG \$\{s\.srlg_id\}`\}\s*>\s*Open action \u2192', src)
    assert m


def test_no_legacy_brand_in_ui():
    hits = [str(f.relative_to(UI_dw175)) for f in UI_dw175.rglob("*.tsx")
            if "node_modules" not in f.parts and re.search(r"lu" r"men", f.read_text(encoding="utf-8"), re.I)]
    assert hits == []


# ============================================================================
# Section DW187 (merged from tests/test_disabled_focus_ring_dw187.py, P395/P378)
# ============================================================================

"""BUG-DW-187: dimmed (aria-disabled) pagination and path-trace Retry buttons keep a full-strength focus ring.

`opacity` on an element also dims its outline. Boundary Prev/Next (DW-109/DW-184) and the in-flight
path-trace Retry (DW-105) stay in the tab order while dimmed, so on :focus-visible the opacity must be
restored to 1 (or the dim must not use opacity at all). Source-parses lakelink-theme.css (no browser here)
and checks the cascade outcome: last matching top-level rule with the higher specificity wins.
"""


CSS_dw187 = (Path(__file__).resolve().parent.parent
       / "apps/resilience-scorecard/src/resilience_scorecard/ui/styles/lakelink-theme.css")

TEAL = (0x00, 0x62, 0x72)
WHITE_dw187 = (0xFF, 0xFF, 0xFF)
PLATINUM_dw187 = (0xE8, 0xE8, 0xE8)

# (dimmed selector as written in the theme, its focus-visible variant)
TARGETS = {
    "pagination": ('.pagination-bar button[aria-disabled="true"]',
                   '.pagination-bar button[aria-disabled="true"]:focus-visible'),
    "path_trace_retry": (".path-trace-retry[aria-disabled]",
                         ".path-trace-retry[aria-disabled]:focus-visible"),
}


def _rules_dw187(css):
    """Return [(media_or_None, [selectors], {prop: value}, order)] with comments stripped."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    out, order = [], 0

    def parse_block(text, media):
        nonlocal order
        pos = 0
        while True:
            ob = text.find("{", pos)
            if ob == -1:
                return
            head = text[pos:ob].strip()
            depth, j = 1, ob + 1
            while depth and j < len(text):
                depth += {"{": 1, "}": -1}.get(text[j], 0)
                j += 1
            body = text[ob + 1:j - 1]
            if head.startswith("@media") or head.startswith("@supports"):
                parse_block(body, head)
            elif not head.startswith("@"):
                props = {}
                for decl in body.split(";"):
                    if ":" in decl:
                        k, v = decl.split(":", 1)
                        props[k.strip().lower()] = v.strip()
                sels = [re.sub(r"\s+", " ", s.strip()) for s in head.split(",")]
                out.append((media, sels, props, order))
                order += 1
            pos = j

    parse_block(css, None)
    return out


def _norm(sel):
    return re.sub(r"\s+", " ", sel.strip())


@pytest.fixture(scope="module")
def rules():
    return _rules_dw187(CSS_dw187.read_text(encoding="utf-8"))


def _top_level_with(rules, selector, prop):
    return [r for r in rules if r[0] is None and _norm(selector) in r[1] and prop in r[2]]


def _float(v):
    return float(v.replace("!important", "").strip())


def _lum_dw187(rgb):
    def ch(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contrast_dw187(a, b):
    la, lb = sorted((_lum_dw187(a), _lum_dw187(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _blend(fg, bg, alpha):
    return tuple(round(alpha * f + (1 - alpha) * g) for f, g in zip(fg, bg))


def _effective_focus_opacity(rules, key):
    """Opacity a focused dimmed button ends up with (outside forced-colors)."""
    dim_sel, focus_sel = TARGETS[key]
    dim = _top_level_with(rules, dim_sel, "opacity")
    focus = _top_level_with(rules, focus_sel, "opacity")
    if not dim:
        return 1.0  # dim does not use opacity at all (acceptable alternative)
    if focus:
        # focus variant has strictly higher specificity (+1 pseudo-class), so it wins regardless of order
        return _float(focus[-1][2]["opacity"])
    return _float(dim[-1][2]["opacity"])


def test_contrast_helper_matches_designer_numbers():
    # Known answers from the DW-187 report: teal ring at 0.4 on white ~ #99C0C7 = 1.96:1; full = 7.02:1.
    assert _blend(TEAL, WHITE_dw187, 0.4) == (0x99, 0xC0, 0xC7)
    assert round(_contrast_dw187(_blend(TEAL, WHITE_dw187, 0.4), WHITE_dw187), 2) == 1.96
    assert round(_contrast_dw187(TEAL, WHITE_dw187), 2) == 7.02


@pytest.mark.parametrize("key", list(TARGETS))
def test_focus_visible_rule_restores_opacity(rules, key):
    dim_sel, focus_sel = TARGETS[key]
    dim = _top_level_with(rules, dim_sel, "opacity")
    if not dim:
        return  # alternative fix: no opacity on the dimmed selector
    focus = _top_level_with(rules, focus_sel, "opacity")
    assert focus, f"missing top-level '{focus_sel} {{ opacity: 1 }}' rule"
    assert _float(focus[-1][2]["opacity"]) == 1.0


@pytest.mark.parametrize("key", list(TARGETS))
@pytest.mark.parametrize("bg", [WHITE_dw187, PLATINUM_dw187], ids=["white", "platinum"])
def test_focused_ring_meets_3_to_1(rules, key, bg):
    alpha = _effective_focus_opacity(rules, key)
    ring = _blend(TEAL, bg, alpha)
    assert _contrast_dw187(ring, bg) >= 3.0, f"{key} ring {ring} at opacity {alpha} on {bg}"


@pytest.mark.parametrize("key", list(TARGETS))
def test_resting_dim_preserved(rules, key):
    # Keep the dimmed resting visual (designer: keep resting state, cursor, forced-colors rules).
    dim_sel, _ = TARGETS[key]
    dim = [r for r in rules if r[0] is None and dim_sel in r[1]]
    assert dim, f"{dim_sel} rule missing"
    props = {k: v for r in dim for k, v in r[2].items()}
    assert props.get("cursor") == "default"
    assert "opacity" in props and _float(props["opacity"]) < 1.0


def test_forced_colors_graytext_kept(rules):
    fc = [r for r in rules if r[0] and "forced-colors" in r[0]]
    pag = [r for r in fc if TARGETS["pagination"][0] in r[1]]
    ret = [r for r in fc if TARGETS["path_trace_retry"][0] in r[1]]
    assert pag and pag[0][2].get("color") == "GrayText"
    assert ret and ret[0][2].get("color") == "GrayText"


def test_hover_exclusion_kept(rules):
    sel = '.pagination-bar button:not(:disabled):not([aria-disabled="true"]):hover'
    assert any(r[0] is None and sel in r[1] for r in rules)


def test_focus_ring_outline_unchanged(rules):
    for sel in (".pagination-bar button:focus-visible", ".path-trace-retry:focus-visible"):
        r = [x for x in rules if x[0] is None and sel in x[1] and "outline" in x[2]]
        assert r, sel
        assert r[-1][2]["outline"].startswith("2px solid")


# ============================================================================
# Section DW168 (merged from tests/test_error_fallback_role_dw168.py, P395/P378)
# ============================================================================

"""BUG-DW-168 regression tests: ErrorBoundary fallbacks announce failures (WCAG 4.1.3).

Acceptance (from @designer S122, P191):
  * Every `error-fallback` element in ui/ has role="alert" (or the conduits.tsx
    announce-guard `role={announce ? "alert" : undefined}`).
  * product-catalog.tsx and service-table.tsx fallbacks each carry role="alert",
    keep their message text, and keep Retry as a real <button> wired to
    resetErrorBoundary.
  * grep lu""" """men = 0 in the touched components.
The TSX is parsed as text because serverless has no JSX transpiler.
These tests fail on HEAD 61e5f2c and pass after the fix.
"""


_UI_dw168 = pathlib.Path(__file__).resolve().parent.parent / (
    "apps/resilience-scorecard/src/resilience_scorecard/ui"
)
_DASH = _UI_dw168 / "components/dashboard"

COMPONENTS = {
    "product-catalog.tsx": "Failed to load product catalog",
    "service-table.tsx": "Failed to load service scores",
}

_ALLOWED_ROLE = re.compile(
    r'role="alert"|role=\{announce \? "alert" : undefined\}'
)


def _read_dw168(p: pathlib.Path) -> str:
    return p.read_text(encoding="utf-8")


def _fallback_open_tag(src: str, message: str) -> str:
    i = src.find(message)
    assert i >= 0, f"fallback message {message!r} not found"
    j = src.rfind("<div", 0, i)
    assert j >= 0
    tag = src[j : src.find(">", j) + 1]
    assert "error-fallback" in tag, tag
    return tag


def _fallback_block(src: str, message: str) -> str:
    i = src.find(message)
    j = src.rfind("<div", 0, i)
    k = src.find("</div>", i)
    return src[j:k]


def test_every_error_fallback_in_ui_has_alert_role():
    missing = []
    for p in _UI_dw168.rglob("*.tsx"):
        for n, line in enumerate(_read_dw168(p).splitlines(), 1):
            if 'className="' in line and "error-fallback" in line and "<" in line:
                if not _ALLOWED_ROLE.search(line):
                    missing.append(f"{p.relative_to(_UI_dw168)}:{n}")
    assert missing == [], missing


@pytest.mark.parametrize("fname,message", COMPONENTS.items())
def test_fallback_has_role_alert(fname, message):
    tag = _fallback_open_tag(_read_dw168(_DASH / fname), message)
    assert 'role="alert"' in tag, tag


@pytest.mark.parametrize("fname,message", COMPONENTS.items())
def test_fallback_keeps_class_names(fname, message):
    tag = _fallback_open_tag(_read_dw168(_DASH / fname), message)
    assert 'className="data-table error-fallback"' in tag, tag


@pytest.mark.parametrize("fname,message", COMPONENTS.items())
def test_retry_is_real_button_wired_to_reset(fname, message):
    # BUG-DW-178: Retry is now the shared RetryBoundary button (still a real <button> that
    # calls resetErrorBoundary), injected into the fallback as {retryButton}.
    block = _fallback_block(_read_dw168(_DASH / fname), message)
    assert "{retryButton}" in block, block
    assert 'role="button"' not in block
    shared = _read_dw168(_UI_dw168 / "components/ui/retry-boundary.tsx")
    assert re.search(r"<RetryButton[^>]*onRetry=\{resetErrorBoundary\}", shared)
    assert re.search(r'<button\s+ref=\{buttonRef\}\s+type="button"', shared)
    assert re.search(r">\s*Retry\s*</button>", shared)


@pytest.mark.parametrize("fname", COMPONENTS)
def test_no_legacy_brand_in_component(fname):
    assert "lu" "men" not in _read_dw168(_DASH / fname).lower()


# ============================================================================
# Section DW181 (merged from tests/test_hamburger_lucide_dw181.py, P395/P378)
# ============================================================================

"""BUG-DW-181 regression tests: header hamburger toggle uses Lucide Menu/X, not Unicode glyphs.

Acceptance (from @designer S131, BRAND-GUIDE section 6):
  1. routes/__root.tsx has no U+2630 / U+2715 (escaped or literal) and no emoji/dingbat code points.
  2. Menu and X are imported from lucide-react and rendered at size 24, strokeWidth 1.5, aria-hidden.
  3. The button keeps aria-label toggle, aria-expanded, aria-controls="main-nav" and the ref.
  4. CSS keeps the 44px min target, the white focus ring and the HC (transparent 1px) border.
  5. lucide-react is a declared dependency; no banned brand string in the touched files.
These tests fail on HEAD 615cf93 and pass after the fix.
"""

_ROOT = pathlib.Path(__file__).resolve().parent.parent
_APP = _ROOT / "apps/resilience-scorecard"
_UI_dw181 = _APP / "src/resilience_scorecard/ui"
_ROOT_TSX = _UI_dw181 / "routes/__root.tsx"
_CSS = _UI_dw181 / "styles/lakelink-theme.css"
_PKG = _APP / "package.json"

_GLYPHS = re.compile("[\u2600-\u27BF\U0001F300-\U0001FAFF\u2630\u2715]")
_BANNED = "lu" + "men"


def _read_dw181(p: pathlib.Path) -> str:
    return p.read_text(encoding="utf-8")


def _hamburger_button(src: str) -> str:
    start = src.index('className="nav-hamburger"')
    start = src.rindex("<button", 0, start)
    end = src.index("</button>", start)
    return src[start:end]


def _css_block(css: str, selector: str) -> str:
    m = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", css)
    assert m, f"missing CSS block {selector}"
    return m.group(1)


def test_no_escaped_hamburger_glyphs():
    src = _read_dw181(_ROOT_TSX).lower()
    assert "u2630" not in src
    assert "u2715" not in src


def test_no_literal_icon_glyphs():
    src = _read_dw181(_ROOT_TSX)
    hits = [(src.count("\n", 0, m.start()) + 1, hex(ord(m.group()))) for m in _GLYPHS.finditer(src)]
    assert hits == [], f"icon glyph code points in __root.tsx: {hits}"


def test_lucide_menu_x_imported():
    src = _read_dw181(_ROOT_TSX)
    m = re.search(r'import\s*\{([^}]*)\}\s*from\s*"lucide-react"', src)
    assert m, "lucide-react import missing"
    names = {n.strip() for n in m.group(1).split(",") if n.strip()}
    assert {"Menu", "X"} <= names


def test_button_renders_menu_and_x():
    btn = _hamburger_button(_read_dw181(_ROOT_TSX))
    assert re.search(r"navOpen\s*\?\s*\(\s*<X\b", btn), "open state must render <X>"
    assert re.search(r":\s*\(\s*<Menu\b", btn), "closed state must render <Menu>"


def test_icon_props_size_stroke_decorative():
    btn = _hamburger_button(_read_dw181(_ROOT_TSX))
    icons = re.findall(r"<(?:Menu|X)\b[^>]*/>", btn)
    assert len(icons) == 2
    for tag in icons:
        assert "size={24}" in tag, tag
        assert "strokeWidth={1.5}" in tag, tag
        assert re.search(r'aria-hidden=(\{true\}|"true")', tag), tag


def test_button_has_no_text_children():
    btn = _hamburger_button(_read_dw181(_ROOT_TSX))
    body = btn[btn.index(">", btn.index("aria-label")) + 1:]
    stripped = re.sub(r"<(?:Menu|X)\b[^>]*/>", "", body)
    stripped = re.sub(r"[{}()?:\s]|navOpen", "", stripped)
    assert stripped == "", f"unexpected text children: {stripped!r}"


def test_button_a11y_attributes_preserved():
    btn = _hamburger_button(_read_dw181(_ROOT_TSX))
    assert "ref={hamburgerRef}" in btn
    assert "aria-expanded={navOpen}" in btn
    assert 'aria-controls="main-nav"' in btn
    assert '"Close navigation menu"' in btn and '"Open navigation menu"' in btn


def test_css_target_size_and_hc_border_preserved():
    block = _css_block(_read_dw181(_CSS), ".nav-hamburger")
    assert "min-width: 44px" in block
    assert "min-height: 44px" in block
    assert "border: 1px solid transparent" in block
    assert "color: var(--lf-white)" in block


def test_css_white_focus_ring_preserved():
    block = _css_block(_read_dw181(_CSS), ".nav-hamburger:focus-visible")
    assert "outline: 2px solid var(--lf-white)" in block


def test_lucide_dependency_declared():
    deps = json.loads(_read_dw181(_PKG)).get("dependencies", {})
    assert "lucide-react" in deps


def test_no_banned_brand_string_dw181():
    for p in (_ROOT_TSX, pathlib.Path(__file__)):
        assert _BANNED not in _read_dw181(p).lower(), p


# ============================================================================
# Section DW180 (merged from tests/test_info_tooltip_clamp_dw180.py, P395/P378)
# ============================================================================

"""BUG-DW-180 regression tests: the default .info-tooltip stays inside the viewport (WCAG 1.4.10).

Acceptance (from @designer S131 / P215):
  * The global .info-tooltip max-width contains calc(100vw (min(260px, calc(100vw - 32px))).
  * .info-tooltip--align-start / --align-end exist (left:0 or right:0, transform:none).
  * InfoTooltip measures getBoundingClientRect() on open and applies the modifier.
  * BUG-DW-092 hover bridge, BUG-DW-093 z-index 150 and the colour tokens are unchanged.
Beyond the spec: when neither edge anchor fits (260px tooltip, trigger at x=100 in a 320px
viewport), the centred tooltip is clamped with --info-tooltip-shift. The placement helper is run
with `node --experimental-strip-types` over a sweep of trigger positions at 320px, 375px,
640px (1280px at 200% zoom) and 1280px, and every final box must sit inside the 16px margins
and overlap the trigger horizontally (so the hover bridge still connects).
The runtime 320px / 200% browser check stays in P84.
"""


ROOT_dw180 = pathlib.Path(__file__).resolve().parents[1]
UI_dw180 = ROOT_dw180 / "apps" / "resilience-scorecard" / "src" / "resilience_scorecard" / "ui"
CSS_PATH_dw180 = UI_dw180 / "styles" / "lakelink-theme.css"
TSX_PATH_dw180 = UI_dw180 / "components" / "ui" / "info-tooltip.tsx"
CSS_dw180 = CSS_PATH_dw180.read_text(encoding="utf-8")
TSX_dw180 = TSX_PATH_dw180.read_text(encoding="utf-8")
_NODE = shutil.which("node")
needs_node_dw180 = pytest.mark.skipif(_NODE is None, reason="node not available")
MARGIN = 16


def _strip_comments_dw180(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def _top_level_rules_dw180(css: str):
    css = _strip_comments_dw180(css)
    depth, start, head, body_start = 0, 0, None, 0
    for i, ch in enumerate(css):
        if ch == "{":
            if depth == 0:
                head = css[start:i].strip()
                body_start = i + 1
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                if head is not None and not head.startswith("@"):
                    yield [s.strip() for s in head.split(",")], css[body_start:i]
                start = i + 1
                head = None


def _decls_dw180(selector: str) -> dict:
    out = {}
    for sels, body in _top_level_rules_dw180(CSS_dw180):
        if selector in sels:
            for d in body.split(";"):
                if ":" in d:
                    k, v = d.split(":", 1)
                    out[k.strip()] = re.sub(r"\s+", " ", v.strip())
    return out


# ---------------------------------------------------------------- CSS

def test_global_tooltip_width_clamped_to_viewport():
    mw = _decls_dw180(".info-tooltip").get("max-width", "")
    assert "calc(100vw" in mw
    m = re.fullmatch(r"min\((\d+)px, calc\(100vw - (\d+)px\)\)", mw)
    assert m, mw
    cap, gutter = int(m.group(1)), int(m.group(2))
    assert cap == 260
    assert gutter >= 2 * MARGIN
    assert min(cap, 320 - gutter) <= 320 - 2 * MARGIN


def test_align_start_modifier():
    d = _decls_dw180(".info-tooltip.info-tooltip--align-start")
    assert d == {"left": "0", "right": "auto", "transform": "none"}


def test_align_end_modifier():
    d = _decls_dw180(".info-tooltip.info-tooltip--align-end")
    assert d == {"left": "auto", "right": "0", "transform": "none"}


def test_default_tooltip_centred_with_zero_default_shift():
    d = _decls_dw180(".info-tooltip")
    assert d["left"] == "50%"
    assert d["transform"] == "translateX(calc(-50% + var(--info-tooltip-shift, 0px)))"
    assert d["bottom"] == "calc(100% + 6px)"


def test_dw092_bridge_dw093_zindex_and_tokens_unchanged():
    d = _decls_dw180(".info-tooltip")
    assert d["z-index"] == "150"
    assert d["border"] == "1px solid #4D4D4D"
    assert d["background"] == "#FFFFFF"
    assert d["color"] == "#4D4D4D"
    b = _decls_dw180(".info-tooltip::after")
    assert b == {
        "content": '""', "position": "absolute", "left": "0", "right": "0",
        "top": "100%", "height": "8px", "background": "transparent",
    }


def test_caption_variant_stays_left_anchored_over_modifiers():
    # Same specificity (0,2,0); the caption rule must come later and reset right.
    flat = _strip_comments_dw180(CSS_dw180)
    assert flat.index(".service-table-caption .info-tooltip {") > flat.index(".info-tooltip.info-tooltip--align-end")
    d = _decls_dw180(".service-table-caption .info-tooltip")
    assert d["left"] == "0" and d["right"] == "auto" and d["transform"] == "none"


# ---------------------------------------------------------------- TSX source

def test_component_measures_on_open_and_applies_modifier():
    assert "useLayoutEffect" in TSX_dw180
    assert TSX_dw180.count("getBoundingClientRect()") >= 2  # trigger + tooltip
    assert '"info-tooltip info-tooltip--align-start"' in TSX_dw180
    assert '"info-tooltip info-tooltip--align-end"' in TSX_dw180
    assert "className={ALIGN_CLASS[placement.align]}" in TSX_dw180
    assert '"--info-tooltip-shift"' in TSX_dw180
    assert 'window.addEventListener("resize", place)' in TSX_dw180
    assert 'window.removeEventListener("resize", place)' in TSX_dw180


def test_component_a11y_contract_unchanged():
    assert 'role="tooltip"' in TSX_dw180
    assert "aria-describedby={tipId}" in TSX_dw180
    assert "hidden={!open}" in TSX_dw180
    assert 'e.key === "Escape"' in TSX_dw180
    assert "HOVER_CLOSE_DELAY_MS = 150" in TSX_dw180


def test_no_banned_brand_string_dw180():
    banned = "lu" + "men"
    assert banned not in TSX_dw180.lower()


# ---------------------------------------------------------------- placement helper (node)

def _run_dw180(expr: str):
    block = TSX_dw180[TSX_dw180.index("export const TOOLTIP_VIEWPORT_MARGIN_PX"):TSX_dw180.index("const ALIGN_CLASS")]
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "h.mts"
        p.write_text(block + f"\nconsole.log(JSON.stringify({expr}));\n", encoding="utf-8")
        out = subprocess.run(
            [_NODE, "--experimental-strip-types", "--no-warnings", str(p)],
            capture_output=True, text=True, timeout=60,
        )
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout.strip().splitlines()[-1])


def _box(tl, tw, w, placement):
    a, s = placement["align"], placement["shift"]
    if a == "start":
        left = tl
    elif a == "end":
        left = tl + tw - w
    else:
        left = tl + tw / 2 - w / 2 + s
    return left, left + w


@needs_node_dw180
@pytest.mark.parametrize(
    "tl,w,vw,align,shift",
    [
        (600, 260, 1280, "center", 0),   # desktop KPI card: unchanged
        (134, 260, 320, "center", 0),    # centred left = 146 - 130 = 16, exactly on the margin
        (133, 260, 320, "center", 1),    # 1px past the margin; start (133) > 44 does not fit -> +1px
        (20, 260, 320, "start", 0),      # first KPI card at 320px
        (260, 260, 320, "end", 0),       # trigger near the right edge
        (100, 260, 320, "center", 34),   # centred left -18; start 100 > 44, so clamp to 16 (+34)
        (200, 260, 320, "center", -38),  # centred left 82 > 44; end -36 < 16, so clamp to 44 (-38)
        (100, 260, 640, "start", 0),     # 1280px at 200% zoom
    ],
)
def test_placement_cases(tl, w, vw, align, shift):
    got = _run_dw180(f"computeTooltipPlacement({tl}, 24, {w}, {vw})")
    assert got == {"align": align, "shift": shift}


@needs_node_dw180
def test_sweep_every_box_inside_margins_and_touching_trigger():
    expr = (
        "(() => { const r = []; for (const vw of [320, 375, 640, 1280]) {"
        " for (const w of [Math.min(260, vw - 32), 120, 200]) {"
        " for (let tl = 16; tl <= vw - 16 - 24; tl += 1) {"
        " r.push([vw, w, tl, computeTooltipPlacement(tl, 24, w, vw)]); } } } return r; })()"
    )
    rows = _run_dw180(expr)
    assert len(rows) > 5000
    seen = set()
    for vw, w, tl, p in rows:
        left, right = _box(tl, 24, w, p)
        seen.add(p["align"])
        assert left >= MARGIN - 0.5, (vw, w, tl, p, left)
        assert right <= vw - MARGIN + 0.5, (vw, w, tl, p, right)
        assert left < tl + 24 and right > tl, (vw, w, tl, p)  # overlaps trigger (DW-092 bridge)
    assert seen == {"center", "start", "end"}


# ============================================================================
# Section P62 (merged from tests/test_mobile_coverage_filter_p62.py, P395/P378)
# ============================================================================

"""P62-APP-MOBILE-COVERAGE-FILTER: mobile topology tree (<768px) applies the Conduits coverage filter
and shows 'Inventory only: no span geometry' under PRI_V4_KPIS (V4-KPI-COPY-SPEC §3).

* Pure helpers (ui/lib/conduit-coverage-filter.ts) run in Node with type stripping (known answers).
* JSX / CSS wiring is checked statically (no npm on serverless).
Project: Lakelink Fiber - Provable Resilience Intelligence
"""



ROOT_p62 = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
UI_p62 = os.path.join(ROOT_p62, "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui")
_LIB_p62 = os.path.join(UI_p62, "lib", "conduit-coverage-filter.ts")
NODE_p62 = shutil.which("node")
needs_node_p62 = pytest.mark.skipif(NODE_p62 is None, reason="node not installed")
INV_TEXT = "Inventory only: no span geometry"


def _read_p62(*parts):
    with open(os.path.join(UI_p62, *parts), encoding="utf-8") as f:
        return f.read()


def _node_p62(body):
    js = ("import * as m from " + json.dumps("file://" + _LIB_p62) + ";\nlet out;\n" + body + "\n"
          "process.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE_p62, "--experimental-strip-types", "--no-warnings", "--input-type=module", "-e", js],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _topology():
    return _read_p62("routes", "topology.tsx")


def _mobile_block():
    src = _topology()
    start = src.index("function MobileTreeView(")
    end = src.index("// Main TopologyPage", start)
    return src[start:end]


def _page_block():
    src = _topology()
    return src[src.index("// Main TopologyPage"):]


# ---------- pure helpers (known answers) ----------

@needs_node_p62
def test_inventory_only_suffix_known_answers():
    out = _node_p62(
        "out = [m.inventoryOnlySuffix({span_coverage_class:'INVENTORY_ONLY'}),"
        " m.inventoryOnlySuffix({span_coverage_class:'REAL_SEGMENTED'}),"
        " m.inventoryOnlySuffix({span_coverage_class:'BB_SEGMENTED'}),"
        " m.inventoryOnlySuffix({span_coverage_class:null}), m.inventoryOnlySuffix({})];"
    )
    assert out == [" (" + INV_TEXT + ")", "", "", "", ""]


@needs_node_p62
def test_loaded_conduits_scopes_to_given_regions():
    out = _node_p62(
        "const d = {A:{conduits:[1,2]}, B:{conduits:[3]}, C: undefined};"
        "out = [m.loadedConduits(d), m.loadedConduits(d, new Set(['B'])),"
        " m.loadedConduits(d, new Set(['Z'])), m.loadedConduits(d, new Set(['C'])), m.loadedConduits({})];"
    )
    assert out == [[1, 2, 3], [3], [], [], []]


@needs_node_p62
def test_mobile_scope_counts_and_visible_known_answer():
    # Two expanded regions + one collapsed. Default selection hides inventory-only unless pinned.
    out = _node_p62(
        "const d = {"
        " East:{conduits:[{conduit_id:'a',span_coverage_class:'REAL_SEGMENTED'},"
        "                {conduit_id:'b',span_coverage_class:'INVENTORY_ONLY'},"
        "                {conduit_id:'c',span_coverage_class:'INVENTORY_ONLY'}]},"
        " West:{conduits:[{conduit_id:'d',span_coverage_class:'BB_SEGMENTED'},"
        "                {conduit_id:'e',span_coverage_class:null}]},"
        " South:{conduits:[{conduit_id:'f',span_coverage_class:'INVENTORY_ONLY'}]}};"
        "const scope = m.loadedConduits(d, new Set(['East','West']));"
        "const pinned = new Set(['c']);"
        "const vis = m.filterConduits(scope, m.DEFAULT_COVERAGE_SELECTION, pinned).map(x=>x.conduit_id);"
        "const all = m.filterConduits(scope, {segmented:true,backbone:true,inventory:true}, null).length;"
        "out = {counts: m.countByChip(scope), vis, status: m.coverageFilterStatus(vis.length, scope.length),"
        " all, gate: m.hasCoverageClasses(m.loadedConduits(d))};"
    )
    assert out["counts"] == {"segmented": 1, "backbone": 1, "inventory": 2}
    assert out["vis"] == ["a", "c", "d", "e"]  # b hidden; c pinned (traced hop); e unknown class kept
    assert out["status"] == "Showing 4 of 5 conduits."
    assert out["all"] == 5
    assert out["gate"] is True


@needs_node_p62
def test_flag_off_rows_never_gate_chips():
    out = _node_p62(
        "const d = {East:{conduits:[{conduit_id:'a',span_coverage_class:null},{conduit_id:'b'}]}};"
        "out = m.hasCoverageClasses(m.loadedConduits(d));"
    )
    assert out is False


# ---------- MobileTreeView wiring ----------

def test_mobile_chips_are_labelled_checkbox_group_gated_on_classes():
    blk = _mobile_block()
    assert "hasCoverageClasses(loadedConduits(regionData))" in blk
    assert "!!onToggleCoverage &&" in blk
    m = re.search(r'<div className="topo-coverage-chips mobile-tree-coverage" role="group" '
                  r'aria-labelledby="mobile-coverage-label">', blk)
    assert m, "mobile chip group missing"
    chips = blk[m.start():blk.index("</div>", m.start())]
    assert 'id="mobile-coverage-label"' in chips and "{COVERAGE_GROUP_LABEL}" in chips
    assert 'role="checkbox"' in chips and "aria-checked={coverageSelection[chip]}" in chips
    assert "chipLabel(chip, coverageCounts[chip])" in chips
    assert 'type="button"' in chips
    # chips render before the tree, after the search
    # (the tree is anchored on its aria-label: a code comment above also mentions role="tree")
    assert blk.index("mobile-tree-search-input") < m.start() < blk.index('aria-label="Network topology tree"')


def test_mobile_status_region_persistent_and_counts_expanded_scope():
    blk = _mobile_block()
    assert "loadedConduits(regionData, expandedRegions)" in blk
    i = blk.index("coverageFilterStatus(coverageVisibleCount, coverageScope.length)")
    pre = blk[blk.rfind("{showCoverage && (", 0, i):i]
    assert 'className="sr-only" role="status" aria-live="polite" aria-atomic="true"' in pre
    assert "filterConduits(coverageScope, coverageSelection, pinnedConduitIds).length" in blk


def test_tree_conduits_filtered_with_pins_only_when_chips_shown():
    blk = _mobile_block()
    fn = blk[blk.index("const conduitsForSite = useCallback("):]
    fn = fn[:fn.index("\n  );") + 5]  # the hook's closing paren, not the inner .filter(...)
    assert "showCoverage ? filterConduits(forSite, coverageSelection, pinnedConduitIds) : forSite" in fn
    assert "[regionData, showCoverage, coverageSelection, pinnedConduitIds]" in fn


def test_inventory_only_conduit_spoken_visible_and_in_modal():
    blk = _mobile_block()
    assert "${conduit.span_count} spans${inventoryOnlySuffix(conduit)}`}" in blk
    m = re.search(r'\{isInventoryOnly\(conduit\) && \(\s*<span className="mobile-tree-inv" aria-hidden="true">'
                  r'\s*\{INVENTORY_ONLY_TEXT\}\s*</span>', blk)
    assert m, "visible inventory-only cue missing"
    m2 = re.search(r"\{isInventoryOnly\(detailConduit\) && \(\s*<>\s*<dt>Coverage</dt>\s*"
                   r"<dd>\{INVENTORY_ONLY_TEXT\}</dd>", blk)
    assert m2, "modal coverage row missing"


def test_page_passes_shared_state_and_desktop_chips_off_on_mobile():
    page = _page_block()
    assert re.search(r"coverage=\{\s*showCoverage && selectedRegion && !isMobile", page)
    assert "{showCoverage && selectedRegion && !isMobile && (" in page
    mt = page[page.index("<MobileTreeView"):]
    mt = mt[:mt.index("/>")]
    for prop in ("coverageSelection={coverageSel}", "onToggleCoverage={handleToggleChip}",
                 "pinnedConduitIds={pinnedConduitIds}"):
        assert prop in mt
    # the desktop graph still receives the filtered list (P36 unchanged)
    assert "conduits={visibleConduits}" in page


def test_mobile_tree_props_declared_optional():
    src = _topology()
    props = src[src.index("interface MobileTreeProps {"):]
    props = props[:props.index("\n}\n")]
    assert "coverageSelection?: CoverageSelection;" in props
    assert "onToggleCoverage?: (chip: CoverageChip) => void;" in props
    assert "pinnedConduitIds?: ReadonlySet<string> | null;" in props


# ---------- CSS ----------

def _rule(css, selector):
    m = re.search(r"(?m)^" + re.escape(selector) + r" \{([^}]*)\}", css)
    assert m, selector
    return m.group(1)


def _rel_lum(hexc):
    rgb = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast_p62(a, b):
    la, lb = sorted((_rel_lum(a), _rel_lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def test_mobile_chip_css_target_and_colours():
    css = _read_p62("styles", "lakelink-theme.css")
    base = _rule(css, ".mobile-tree-coverage .topo-chip")
    assert "min-height: 44px;" in base
    assert "border: 1px solid var(--lf-dark-teal);" in base and "color: var(--lf-dark-teal);" in base
    sel = _rule(css, '.mobile-tree-coverage .topo-chip[aria-checked="true"]')
    assert "background: var(--lf-dark-teal);" in sel and "color: var(--lf-white);" in sel
    focus = _rule(css, ".mobile-tree-coverage .topo-chip:focus-visible")
    assert "outline: 2px solid var(--lf-dark-teal);" in focus and "box-shadow: 0 0 0 2px var(--lf-white);" in focus
    assert re.search(r"\.mobile-tree-coverage \.topo-chip:focus-visible \{\s*outline-color: CanvasText;", css)
    # desktop chip rule untouched by P62
    desk = _rule(css, ".topo-toolbar .topo-chip")
    assert "min-height" not in desk and "padding: 6px 12px;" in desk


def test_inventory_cue_contrast_with_row_opacity():
    css = _read_p62("styles", "lakelink-theme.css")
    inv = _rule(css, ".mobile-tree-inv")
    assert "color: var(--lf-iron);" in inv and "opacity" not in inv
    # conduit rows carry opacity 0.85: iron #4D4D4D composited on white
    row = re.findall(r"(?m)^\.mobile-tree-row--conduit \{([^}]*)\}", css)
    op = 1.0
    for body in row:
        mo = re.search(r"opacity:\s*([0-9.]+)", body)
        if mo:
            op = float(mo.group(1))
    ch = round(0x4D * op + 0xFF * (1 - op))
    eff = "#" + ("%02X" % ch) * 3
    assert _contrast_p62(eff, "#FFFFFF") >= 4.5, (eff, _contrast_p62(eff, "#FFFFFF"))
    assert any("flex-wrap: wrap;" in b for b in row)


def test_contrast_helper_known_answer():
    assert abs(_contrast_p62("#000000", "#FFFFFF") - 21.0) < 1e-6
    assert abs(_contrast_p62("#006272", "#FFFFFF") - 7.02) < 0.01


def test_branding_no_old_name_in_touched_files():
    for parts in (("lib", "conduit-coverage-filter.ts"), ("routes", "topology.tsx"),
                  ("styles", "lakelink-theme.css")):
        assert "lu" "men" not in _read_p62(*parts).lower()


# ============================================================================
# Section DW190 (merged from tests/test_revenue_card_null_dw190.py, P395/P378)
# ============================================================================

"""BUG-DW-190: Home Revenue at Risk KPI card must not disappear when the value is null (binding, @designer S138 P235).

Before: scorecard-header.tsx wrapped the card in `{summary.total_revenue_at_risk_usd != null && (...)}`, so a null
value (allowed by backend/models.py) dropped the core business KPI silently and the 9-card skeleton collapsed to 8.
Now the card always renders; the null branch shows an aria-hidden em dash, a .kpi-caption 'Not available' and
aria-label 'Revenue at Risk: not available'. The non-null branch is unchanged (flag on or off).
Static source checks (no npm on serverless).
Project: Lakelink Fiber - Provable Resilience Intelligence
"""


ROOT_dw190 = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
UI_dw190 = os.path.join(ROOT_dw190, "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui")
HEADER_dw190 = os.path.join(UI_dw190, "components", "dashboard", "scorecard-header.tsx")
CSS_dw190 = os.path.join(UI_dw190, "styles", "lakelink-theme.css")
MODELS = os.path.join(ROOT_dw190, "apps", "resilience-scorecard", "src", "resilience_scorecard", "backend", "models.py")
BANNED_dw190 = "lu" + "men"


def _read_dw190(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def _content_fn():
    src = _read_dw190(HEADER_dw190)
    start = src.index("function ScorecardHeaderContent()")
    end = src.index("export function ScorecardHeader()")
    return src[start:end]


def _card():
    """The single Revenue at Risk card (opening tag through its closing div)."""
    body = _content_fn()
    start = body.index("aria-label={revenueAtRisk == null")
    start = body.rindex('<div className="kpi-card critical"', 0, start)
    end = body.index("\n      </div>\n    </div>\n  );", start)
    return body[start:end]


def _branches():
    """Split the value-region ternary into (null_branch, value_branch); the label/badge is shared."""
    card = _card()
    m = re.search(r"\{revenueAtRisk == null \? \(", card)
    assert m, "revenue value region must be a null ternary, not a conditional guard"
    rest = card[m.end():]
    sep = rest.index("\n        ) : (\n")
    return rest[:sep], rest[sep:]


def _aria():
    card = _card()
    a = card.index("aria-label={revenueAtRisk == null")
    return card[a: card.index("`}>", a) + 3]


# (a) no conditional guard that drops the card
def test_no_null_and_guard():
    body = _content_fn()
    assert "total_revenue_at_risk_usd != null &&" not in body
    assert not re.search(r"revenue\w*\s*!=\s*null\s*&&", body, re.I)
    assert not re.search(r"revenue\w*\s*&&\s*\(", body, re.I)


def test_revenue_local_normalises_undefined():
    assert "const revenueAtRisk = summary.total_revenue_at_risk_usd ?? null;" in _content_fn()


def test_backend_still_allows_none():
    # The fix exists because the API contract allows None; if this changes, revisit the null branch.
    assert "total_revenue_at_risk_usd: float | None" in _read_dw190(MODELS)


# (b) null branch content
def test_null_branch_aria_label():
    aria = _aria()
    assert '? "Revenue at Risk: not available"' in aria
    assert 'role="group"' in _card()


def test_single_card_always_rendered():
    body = _content_fn()
    assert body.count("<span>Revenue at Risk</span>") == 1
    assert body.count('<div className="kpi-label">Revenue at Risk</div>') == 1


def test_null_branch_caption():
    nb, _ = _branches()
    assert '<div className="kpi-caption">Not available</div>' in nb


def test_null_branch_em_dash_aria_hidden():
    nb, _ = _branches()
    assert '<div className="kpi-value" aria-hidden="true">{"\\u2014"}</div>' in nb


def test_card_keeps_critical_border_and_badge_for_both_states():
    card = _card()
    assert card.startswith('<div className="kpi-card critical"')
    head = card[: card.index("{revenueAtRisk == null ? (")]
    assert "<InterimBadge variant={headerVariant} />" in head
    assert '<div className="kpi-label">Revenue at Risk</div>' in head


def test_null_branch_no_number_formatting():
    nb, _ = _branches()
    assert "formatMillions" not in nb and "toFixed" not in nb and "/mo" not in nb


# (c) non-null branch unchanged (flag on or off)
def test_value_branch_unchanged():
    _, vb = _branches()
    assert (': `Revenue at Risk: $${v4Kpis ? formatMillions(revenueAtRisk) : '
            '(revenueAtRisk / 1_000_000).toFixed(1)}M${v4Kpis ? " per month" : ""}`}') in _aria()
    assert '<div className="kpi-value">' in vb
    assert "${v4Kpis ? formatMillions(revenueAtRisk) : (revenueAtRisk / 1_000_000).toFixed(1)}M" in vb
    assert '{v4Kpis && <span className="kpi-sub">/mo</span>}' in vb
    assert "Not available" not in vb and "aria-hidden" not in vb


def test_skeleton_still_nine_cards():
    assert "Array.from({ length: 9 })" in _read_dw190(HEADER_dw190)


def test_kpi_caption_solid_iron():
    css = _read_dw190(CSS_dw190)
    m = re.search(r"\n\.kpi-caption \{([^}]*)\}", css)
    assert m and "color: #4D4D4D" in m.group(1)
    assert "opacity" not in m.group(1)


# (d) branding
def test_no_banned_brand():
    assert BANNED_dw190 not in _read_dw190(HEADER_dw190).lower()
    assert BANNED_dw190 not in _read_dw190(__file__).lower()


# ============================================================================
# Section DW160 (merged from tests/test_root_focus_dw160.py, P395/P378)
# ============================================================================

"""BUG-DW-160: root layout focus management (WCAG 2.4.3 Focus Order).

(a) Escape on the open hamburger nav returns focus to the hamburger when focus was in
    the nav or on the button, instead of dropping it to <body>.
(b) A client-side route change moves focus to <main id=main-content> (skipped on first
    mount and when only the query string changes).
Behavioral checks extract the real handler/effect source from routes/__root.tsx and run
it in Node against a fake DOM. Pure helpers in ui/lib/root-focus.ts are run in Node too.
Project: Lakelink Fiber - Provable Resilience Intelligence
"""



UI_dw160 = os.path.abspath(os.path.join(
    os.path.dirname(__file__), os.pardir, "apps", "resilience-scorecard", "src",
    "resilience_scorecard", "ui"))
BACKEND = os.path.join(os.path.dirname(UI_dw160), "backend")
_LIB_dw160 = os.path.join(UI_dw160, "lib", "root-focus.ts")
NODE_dw160 = shutil.which("node")
needs_node_dw160 = pytest.mark.skipif(NODE_dw160 is None, reason="node not installed")


def _read_dw160(*parts):
    with open(os.path.join(UI_dw160, *parts), encoding="utf-8") as f:
        return f.read()


def _root():
    return _read_dw160("routes", "__root.tsx")


def _block(src, start):
    """Source from `start` (which ends with '{') up to its matching close brace."""
    i = src.index(start)
    j = i + len(start) - 1
    assert src[j] == "{"
    depth = 0
    for k in range(j, len(src)):
        if src[k] == "{":
            depth += 1
        elif src[k] == "}":
            depth -= 1
            if depth == 0:
                return src[i:k + 1]
    raise ValueError(start)


def _run_dw160(js):
    r = subprocess.run([NODE_dw160, "--input-type=module", "-e", js],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _node_dw160(body):
    js = (f"import * as m from {json.dumps('file://' + _LIB_dw160)};\nlet out;\n{body}\n"
          "process.stdout.write(JSON.stringify(out));")
    return _run_dw160(js)


# --- pure helpers -------------------------------------------------------------

@needs_node_dw160
def test_dw160_escape_restore_decision():
    out = _node_dw160("""
const btn = {n: 'btn'}; const link = {n: 'link'}; const other = {n: 'other'};
const nav = { contains: (x) => x === link };
out = [
  m.navEscapeShouldRestoreFocus(link, nav, btn),
  m.navEscapeShouldRestoreFocus(btn, nav, btn),
  m.navEscapeShouldRestoreFocus(other, nav, btn),
  m.navEscapeShouldRestoreFocus(null, nav, btn),
  m.navEscapeShouldRestoreFocus(link, null, btn),
  m.navEscapeShouldRestoreFocus(btn, null, null),
];""")
    assert out == [True, True, False, False, False, False]


@needs_node_dw160
def test_dw160_route_change_decision():
    out = _node_dw160("""out = [
  m.shouldFocusMainOnRouteChange(null, '/'),
  m.shouldFocusMainOnRouteChange('/', '/'),
  m.shouldFocusMainOnRouteChange('/', '/actions'),
  m.shouldFocusMainOnRouteChange('/actions', '/topology'),
  m.navLinkClickShouldFocusMain('/actions', '/actions'),
  m.navLinkClickShouldFocusMain('/', '/actions'),
  m.MAIN_CONTENT_ID,
];""")
    assert out == [False, False, True, True, True, False, "main-content"]


@needs_node_dw160
def test_dw160_focus_main_content_helper():
    out = _node_dw160("""
const log = [];
const main = { focus() { log.push('main'); } };
const doc = { getElementById: (id) => (id === 'main-content' ? main : null) };
const empty = { getElementById: () => null };
out = [m.focusMainContent(doc), m.focusMainContent(empty), log];""")
    assert out == [True, False, ["main"]]


# --- (a) Escape handler: real source from __root.tsx --------------------------

def _escape_js():
    src = _root()
    effect_at = src.index("// BUG-DW-029")
    h = _block(src[effect_at:], "const handleEscape = (e: KeyboardEvent) => {")
    return h.replace("(e: KeyboardEvent)", "(e)")


def _simulate_escape(focus, key="Escape"):
    handler = _escape_js()
    js = f"""
import * as m from {json.dumps('file://' + _LIB_dw160)};
const navEscapeShouldRestoreFocus = m.navEscapeShouldRestoreFocus;
const log = {{ setNavOpen: [], focused: [], order: [] }};
const mk = (name) => ({{ name, focus() {{ log.focused.push(name); log.order.push('focus:' + name);
  globalThis.document.activeElement = this; }} }});
const hamburger = mk('hamburger');
const link = mk('link');
const outside = mk('outside');
const nav = {{ contains: (x) => x === link }};
const hamburgerRef = {{ current: hamburger }};
const navRef = {{ current: nav }};
const setNavOpen = (v) => {{ log.setNavOpen.push(v); log.order.push('setNavOpen:' + v);
  // closing hides the nav links: a focused link loses focus to body
  if (v === false && globalThis.document.activeElement === link)
    globalThis.document.activeElement = {{ name: 'body' }}; }};
const F = {json.dumps(focus)};
globalThis.document = {{ activeElement: F === 'link' ? link : F === 'hamburger' ? hamburger
  : F === 'outside' ? outside : {{ name: 'body' }} }};
{handler};
handleEscape({{ key: {json.dumps(key)} }});
log.final = globalThis.document.activeElement.name;
process.stdout.write(JSON.stringify(log));
"""
    return _run_dw160(js)


@needs_node_dw160
def test_dw160_escape_from_nav_link_returns_focus_to_hamburger():
    log = _simulate_escape("link")
    assert log["setNavOpen"] == [False]
    assert log["focused"] == ["hamburger"]
    assert log["final"] == "hamburger"


@needs_node_dw160
def test_dw160_escape_on_hamburger_keeps_focus_there():
    log = _simulate_escape("hamburger")
    assert log["setNavOpen"] == [False]
    assert log["final"] == "hamburger"


@needs_node_dw160
def test_dw160_escape_with_focus_elsewhere_does_not_steal_focus():
    log = _simulate_escape("outside")
    assert log["setNavOpen"] == [False]  # DW-029: Escape still closes the nav
    assert log["focused"] == []
    assert log["final"] == "outside"


@needs_node_dw160
def test_dw029_non_escape_key_is_ignored():
    log = _simulate_escape("link", key="Enter")
    assert log["setNavOpen"] == [] and log["focused"] == []


def test_dw160_escape_decision_read_before_close():
    h = _escape_js()
    assert h.index("navEscapeShouldRestoreFocus(") < h.index("setNavOpen(false)")
    assert h.index("setNavOpen(false)") < h.index("hamburgerRef.current?.focus()")


def test_dw029_escape_listener_still_gated_on_nav_open():
    src = _root()
    eff = src[src.index("// BUG-DW-029"):]
    eff = eff[:eff.index("}, [navOpen]);")]
    assert "if (!navOpen) return;" in eff
    assert 'document.addEventListener("keydown", handleEscape)' in eff
    assert 'document.removeEventListener("keydown", handleEscape)' in eff


def test_dw160_refs_attached_to_hamburger_and_nav():
    src = _root()
    # attributes contain arrow functions (`=>`), so the tag ends at a line holding only `>`
    btn = re.search(r"<button\b.*?\n\s*>", src, flags=re.S).group(0)
    assert "ref={hamburgerRef}" in btn and 'className="nav-hamburger"' in btn
    nav = re.search(r"<nav\b.*?\n\s*>", src, flags=re.S).group(0)
    assert "ref={navRef}" in nav and 'id="main-nav"' in nav


# --- (b) route-change effect: real source from __root.tsx ---------------------

def _route_effect_body():
    src = _root()
    i = src.index("const prev = prevPathRef.current;")
    j = src.index("}, [pathname]);", i)
    return src[i:j]


def _simulate_routes(paths):
    body = _route_effect_body()
    js = f"""
import * as m from {json.dumps('file://' + _LIB_dw160)};
const shouldFocusMainOnRouteChange = m.shouldFocusMainOnRouteChange;
const focusMainContent = m.focusMainContent;
const log = {{ focused: [] }};
const frames = new Map(); let nextId = 1;
globalThis.requestAnimationFrame = (fn) => {{ const id = nextId++; frames.set(id, fn); return id; }};
globalThis.cancelAnimationFrame = (id) => {{ frames.delete(id); }};
const flush = () => {{ const fs = [...frames.values()]; frames.clear(); fs.forEach((f) => f()); }};
const main = {{ focus() {{ log.focused.push(currentPath); }} }};
globalThis.document = {{ getElementById: (id) => (id === 'main-content' ? main : null) }};
const prevPathRef = {{ current: null }};
let currentPath = null;
function effect(pathname) {{ {body} }}
let cleanup;
for (const p of {json.dumps(paths)}) {{
  if (p === '<strict-remount>') {{ if (cleanup) cleanup(); cleanup = effect(currentPath); continue; }}
  if (cleanup) cleanup();
  currentPath = p;
  cleanup = effect(p);
  flush();
}}
process.stdout.write(JSON.stringify(log));
"""
    return _run_dw160(js)


@needs_node_dw160
def test_dw160_no_focus_move_on_first_mount():
    assert _simulate_routes(["/"])["focused"] == []


@needs_node_dw160
def test_dw160_no_focus_move_on_strict_mode_double_mount():
    assert _simulate_routes(["/actions", "<strict-remount>"])["focused"] == []


@needs_node_dw160
def test_dw160_route_change_focuses_main():
    log = _simulate_routes(["/", "/actions", "/topology"])
    assert log["focused"] == ["/actions", "/topology"]


@needs_node_dw160
def test_dw160_same_pathname_rerender_does_not_move_focus():
    # e.g. /topology?service=X -> /topology?service=Y keeps the pathname
    log = _simulate_routes(["/", "/topology", "/topology"])
    assert log["focused"] == ["/topology"]


def test_dw160_route_effect_uses_raf_and_cleanup():
    body = _route_effect_body()
    assert "requestAnimationFrame(() => focusMainContent(document))" in body
    assert "return () => cancelAnimationFrame(frame);" in body
    src = _root()
    assert "const pathname = routerState.location.pathname;" in src
    assert "const prevPathRef = useRef<string | null>(null);" in src


# --- nav link clicks ----------------------------------------------------------

def test_dw160_every_nav_link_uses_focus_aware_close():
    src = _root()
    nav = src[src.index('<nav'):src.index('</nav>')]
    links = re.findall(r"<Link\b(.*?)\n\s*>", nav, flags=re.S)
    assert len(links) == 5
    for attrs in links:
        to = re.search(r'to="([^"]+)"', attrs).group(1)
        assert f'onClick={{() => onNavLinkClick("{to}")}}' in attrs, to
    assert "setNavOpen(false)}" not in nav


def test_dw160_nav_link_click_handler_shape():
    src = _root()
    h = _block(src, "const onNavLinkClick = (to: string) => {")
    assert "navOpen && navLinkClickShouldFocusMain(to, pathname)" in h
    assert h.index("navLinkClickShouldFocusMain(") < h.index("setNavOpen(false)")
    assert "requestAnimationFrame(() => focusMainContent(document))" in h


# --- regressions + brand ------------------------------------------------------

def test_dw149_main_target_unchanged():
    src = _root()
    m = re.search(r"<main\b[^>]*>", src).group(0)
    assert 'id="main-content"' in m and "tabIndex={-1}" in m
    css = _read_dw160("styles", "lakelink-theme.css")
    assert re.search(r"#main-content:focus\s*\{[^}]*outline:\s*none", css)


def test_dw160_brand_no_old_name():
    for base in (UI_dw160, BACKEND):
        for dp, _, fs in os.walk(base):
            if "node_modules" in dp or "__pycache__" in dp:
                continue
            for f in fs:
                if f.endswith((".ts", ".tsx", ".css", ".py")):
                    with open(os.path.join(dp, f), encoding="utf-8", errors="ignore") as fh:
                        assert "lu" "men" not in fh.read().lower(), os.path.join(dp, f)


# ============================================================================
# Section DW189 (merged from tests/test_score_band_dw189.py, P395/P378)
# ============================================================================

"""BUG-DW-189: Home Avg Resilience Score band shared with the service table gauge (binding, @designer S138).

Before: scorecard-header.tsx scoreClass() used 80/60/40 and only set the border colour (WCAG 1.4.1),
while service-table.tsx gaugeClass() used 85/70/55/40. Now both use scoreBand() from lib/score-band.ts,
and under the v4 flag the Avg card shows the band label as a .kpi-caption and in its aria-label.
Static source checks plus Node known-answer evaluation (no npm on serverless).
Project: Lakelink Fiber - Provable Resilience Intelligence
"""



ROOT_dw189 = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
UI_dw189 = os.path.join(ROOT_dw189, "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui")
HEADER_dw189 = os.path.join(UI_dw189, "components", "dashboard", "scorecard-header.tsx")
TABLE_dw189 = os.path.join(UI_dw189, "components", "dashboard", "service-table.tsx")
BAND_TS_dw189 = os.path.join(UI_dw189, "lib", "score-band.ts")
BANNED_dw189 = "lu" + "men"


def _read_dw189(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def _node_ts_dw189(ts_path, expr):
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


# (a) shared helper, local copies removed
def test_score_band_lib_exists():
    assert os.path.isfile(BAND_TS_dw189)
    ts = _read_dw189(BAND_TS_dw189)
    # P363: optional cuts param (API risk_level_cuts); default = governed 40/60/80 fallback.
    assert "export function scoreBand(score: number, cuts?: ReadonlyArray<RiskLevelCut> | null): ScoreBand" in ts


def test_header_score_class_removed():
    assert "scoreClass" not in _read_dw189(HEADER_dw189)


def test_table_gauge_class_removed():
    assert "gaugeClass" not in _read_dw189(TABLE_dw189)


@pytest.mark.parametrize("path", [HEADER_dw189, TABLE_dw189])
def test_both_files_import_shared_score_band(path):
    src = _read_dw189(path)
    m = re.search(r'import \{([^}]*)\} from "@/lib/score-band";', src)
    assert m, "missing import from @/lib/score-band"
    assert "scoreBand" in [s.strip() for s in m.group(1).split(",")]


def test_no_local_thresholds_in_components():
    for p in (HEADER_dw189, TABLE_dw189):
        assert not re.search(r"score >= \d+", _read_dw189(p)), p


# (b) known answers, evaluated with Node on the real TS.
# P363 / V4-KPI-COPY-SPEC §8.2: governed levels replace Excellent..Failing (boundary cases per spec).
@pytest.mark.parametrize("score,label,key", [
    (100, "Healthy", "healthy"),
    (80, "Healthy", "healthy"),
    (79.99, "Moderate", "moderate"),
    (61.55, "Moderate", "moderate"),
    (60, "Moderate", "moderate"),
    (59.99, "At Risk", "at_risk"),
    (40, "At Risk", "at_risk"),
    (39.99, "Critical", "critical"),
    (0, "Critical", "critical"),
])
def test_score_band_known_answers(score, label, key):
    assert _node_ts_dw189(BAND_TS_dw189, "M.scoreBand(" + str(score) + ")") == {"key": key, "label": label}


def test_score_band_non_finite_is_critical():
    assert _node_ts_dw189(BAND_TS_dw189, "M.scoreBand(NaN).label") == "Critical"


@pytest.mark.parametrize("score,cls", [
    (90, "success"), (80, "success"), (75, "warning"), (61.55, "warning"), (45, "high"), (10, "critical"),
])
def test_border_class_mapped_from_band(score, cls):
    assert _node_ts_dw189(BAND_TS_dw189, "M.scoreBandKpiClass(" + str(score) + ")") == cls


def test_border_classes_are_existing_tokens():
    css = _read_dw189(os.path.join(UI_dw189, "styles", "lakelink-theme.css"))
    for cls in ("success", "warning", "high", "critical"):
        assert ".kpi-card." + cls + " {" in css


# (c) visible caption + aria-label under the v4 flag; v3 aria-label unchanged
def test_header_border_uses_shared_band():
    assert "kpi-card ${scoreBandKpiClass(summary.avg_resilience_score, cuts)}" in _read_dw189(HEADER_dw189)


def test_avg_card_caption_both_flag_states():
    # P363 §8.2: '<Label> band' caption is shown in BOTH flag states (no v4Kpis gate).
    src = _read_dw189(HEADER_dw189)
    assert '<div className="kpi-caption">{avgCaption}</div>' in src
    assert "{v4Kpis && <div className=\"kpi-caption\">" not in src
    i_val = src.index('<div className="kpi-value score">{avgScore}</div>')
    i_cap = src.index('{avgCaption}</div>')
    i_crit = src.index('aria-label={riskCardAria("critical", critical, cuts)}')
    assert i_val < i_cap < i_crit


def test_avg_card_aria_label_contains_band():
    src = _read_dw189(HEADER_dw189)
    assert "aria-label={`Avg Resilience Score: ${avgScore}, ${avgCaption.toLowerCase()}`}" in src


def test_avg_caption_known_answer():
    assert _node_ts_dw189(BAND_TS_dw189, "M.avgBandCaption(61.5)") == "Moderate band"
    assert _node_ts_dw189(BAND_TS_dw189, "M.avgBandCaption(61.5).toLowerCase()") == "moderate band"


def test_kpi_caption_is_solid_iron():
    css = _read_dw189(os.path.join(UI_dw189, "styles", "lakelink-theme.css"))
    m = re.search(r"\n\.kpi-caption \{([^}]*)\}", css)
    assert m and "color: #4D4D4D;" in m.group(1)


# (d) branding
def test_no_banned_brand_string_dw189():
    for p in (HEADER_dw189, TABLE_dw189, BAND_TS_dw189, os.path.abspath(__file__)):
        assert BANNED_dw189 not in _read_dw189(p).lower(), p


# ============================================================================
# Section DW125 (merged from tests/test_service_table_dw125.py, P395/P378)
# ============================================================================

"""BUG-DW-125: Service Table PROVISIONAL caption Info tooltip must not be clipped by .data-table.

The caption is the first box inside .data-table (overflow:hidden). The default tooltip opens
ABOVE the trigger, so it was fully clipped. Fix (designer option a): caption-scoped variant that
opens BELOW, anchors to the badge wrap's left edge, caps width to the 320px content box, and
mirrors the BUG-DW-092 hover bridge downward. The default tooltip and .data-table overflow stay.
"""

ROOT_dw125 = Path(__file__).resolve().parents[1]
UI_dw125 = ROOT_dw125 / "apps" / "resilience-scorecard" / "src" / "resilience_scorecard" / "ui"
CSS_PATH_dw125 = UI_dw125 / "styles" / "lakelink-theme.css"
TSX_PATH_dw125 = UI_dw125 / "components" / "dashboard" / "service-table.tsx"
CSS_dw125 = CSS_PATH_dw125.read_text()
TSX_dw125 = TSX_PATH_dw125.read_text()


def _strip_comments_dw125(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def _top_level_rules_dw125(css: str):
    """Yield (selectors, body) for top-level rules only (skips @media blocks)."""
    css = _strip_comments_dw125(css)
    depth, start = 0, 0
    head = None
    for i, ch in enumerate(css):
        if ch == "{":
            if depth == 0:
                head = css[start:i].strip()
                body_start = i + 1
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                if head is not None and not head.startswith("@"):
                    yield [s.strip() for s in head.split(",")], css[body_start:i]
                start = i + 1
                head = None


def _decls_dw125(selector: str) -> dict:
    """Merged declarations of all top-level rules for selector (later wins)."""
    out = {}
    for sels, body in _top_level_rules_dw125(CSS_dw125):
        if selector in sels:
            for d in body.split(";"):
                if ":" in d:
                    k, v = d.split(":", 1)
                    out[k.strip()] = re.sub(r"\s+", " ", v.strip())
    return out


def test_caption_tooltip_opens_below():
    d = _decls_dw125(".service-table-caption .info-tooltip")
    assert d.get("top") == "calc(100% + 6px)"
    assert d.get("bottom") == "auto"


def test_caption_tooltip_left_anchored_not_centred():
    d = _decls_dw125(".service-table-caption .info-tooltip")
    assert d.get("left") == "0"
    assert d.get("transform") == "none"


def test_caption_tooltip_fits_320px_content_box():
    d = _decls_dw125(".service-table-caption .info-tooltip")
    m = re.fullmatch(r"min\((\d+)px, calc\(100vw - (\d+)px\)\)", d.get("max-width", ""))
    assert m, d.get("max-width")
    cap, gutter = int(m.group(1)), int(m.group(2))
    # 320px viewport, mobile page padding 16px each side -> 288px content box
    assert min(cap, 320 - gutter) <= 320 - 2 * 16
    assert gutter >= 2 * 16


def test_containing_block_is_badge_wrap():
    assert _decls_dw125(".service-table-caption .interim-badge-wrap").get("position") == "relative"
    assert _decls_dw125(".service-table-caption .info-tip").get("position") == "static"


def test_hover_bridge_mirrored_downward_and_covers_gap():
    d = _decls_dw125(".service-table-caption .info-tooltip::after")
    assert d.get("bottom") == "100%"
    assert d.get("top") == "auto"
    base = _decls_dw125(".info-tooltip::after")
    gap = int(re.search(r"(\d+)px", _decls_dw125(".service-table-caption .info-tooltip")["top"]).group(1))
    assert int(base["height"].rstrip("px")) > gap  # BUG-DW-092: bridge must exceed the gap


def test_default_tooltip_unchanged():
    d = _decls_dw125(".info-tooltip")
    assert d.get("bottom") == "calc(100% + 6px)"
    # BUG-DW-180: still centred (-50%); the shift var defaults to 0px so the default box is unchanged.
    assert d.get("transform") == "translateX(calc(-50% + var(--info-tooltip-shift, 0px)))"
    assert "top" not in d
    assert _decls_dw125(".info-tooltip::after").get("top") == "100%"


def test_data_table_overflow_hidden_kept():
    assert _decls_dw125(".data-table").get("overflow") == "hidden"


def test_caption_still_renders_single_provisional_badge_inside_table():
    m = re.search(r'<caption className="service-table-caption">(.*?)</caption>', TSX_dw125, re.S)
    assert m
    assert m.group(1).count("<InterimBadge") == 1
    assert 'variant="provisional"' in m.group(1)
    assert TSX_dw125.count("<InterimBadge") == 1


def test_no_legacy_brand_name():
    for p in (CSS_PATH_dw125, TSX_PATH_dw125, Path(__file__)):
        assert "lu" + "men" not in p.read_text().lower()


# ============================================================================
# Section DW136 (merged from tests/test_srlg_severity_contrast_dw136.py, P395/P378)
# ============================================================================

"""BUG-DW-136: SRLG severity badge text meets WCAG 2.1 1.4.3 (>=4.5:1, 12px/700 is not large text).

Ruling: low badge colour #6B7280 -> #4B5563 on #F3F4F6. Critical/high/medium rules unchanged.
"""


CSS_dw136 = (Path(__file__).resolve().parents[1]
       / "apps/resilience-scorecard/src/resilience_scorecard/ui/styles/lakelink-theme.css")

EXPECTED = {
    "critical": ("#FEE2E2", "#991B1B"),
    "high": ("#FEF3C7", "#92400E"),
    "medium": ("#E8E8E8", "#4D4D4D"),
    "low": ("#F3F4F6", "#4B5563"),
}


def _strip_comments_dw136(s):
    return re.sub(r"/\*.*?\*/", "", s, flags=re.S)


def _rules_dw136(severity):
    css = _strip_comments_dw136(CSS_dw136.read_text(encoding="utf-8"))
    sel = re.escape(f'.srlg-severity-badge[data-severity="{severity}"]')
    return re.findall(r"(?m)^" + sel + r"\s*\{([^}]*)\}", css)


def _decl(body, prop):
    m = re.findall(r"(?:^|;|\s)" + prop + r"\s*:\s*([^;]+);", body)
    assert len(m) == 1, (prop, body)
    return m[0].strip().upper()


def _lum_dw136(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def _contrast_dw136(a, b):
    hi, lo = sorted([_lum_dw136(a), _lum_dw136(b)], reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_contrast_helper_known_answers_dw136():
    assert round(_contrast_dw136("#000000", "#FFFFFF"), 2) == 21.0
    assert round(_contrast_dw136("#6B7280", "#F3F4F6"), 2) == 4.39  # designer's measured failing value


def test_low_badge_colour_is_4b5563():
    rules = _rules_dw136("low")
    assert len(rules) == 1
    assert _decl(rules[0], "color") == "#4B5563"
    assert _decl(rules[0], "background") == "#F3F4F6"


@pytest.mark.parametrize("severity", sorted(EXPECTED))
def test_every_severity_badge_meets_aa_normal_text(severity):
    (body,) = _rules_dw136(severity)
    bg, fg = _decl(body, "background"), _decl(body, "color")
    assert (bg, fg) == EXPECTED[severity]
    assert _contrast_dw136(fg, bg) >= 4.5, (severity, fg, bg, _contrast_dw136(fg, bg))


def test_base_badge_typography_unchanged():
    css = _strip_comments_dw136(CSS_dw136.read_text(encoding="utf-8"))
    (body,) = re.findall(r"(?m)^\.srlg-severity-badge\s*\{([^}]*)\}", css)
    assert _decl(body, "font-size") == "12PX"
    assert _decl(body, "font-weight") == "700"
    assert _decl(body, "letter-spacing") == "0.5PX"


# ---------------------------------------------------------------------------
# BUG-DW-138: .mobile-tree-meta (12px, not large text) must reach >=4.5:1 after
# compounding every opacity in its ancestor chain (row modifier x meta).
# ---------------------------------------------------------------------------

def _all_bodies(selector):
    """Every rule body whose selector list contains `selector` (base and @media)."""
    css = _strip_comments_dw136(CSS_dw136.read_text(encoding="utf-8"))
    out = []
    for sels, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        names = [s.strip() for s in sels.split(",")]
        if selector in names:
            out.append(body)
    return out


def _opacity(selector):
    """Product of all opacity declarations on `selector` (worst case across rules)."""
    a = 1.0
    for body in _all_bodies(selector):
        for v in re.findall(r"(?:^|;|\s)opacity\s*:\s*([0-9.]+)", body):
            a *= float(v)
    return a


def _blend_on_white(hex_fg, alpha):
    c = [int(hex_fg[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x * alpha + 255 * (1 - alpha)):02X}" for x in c)


def _iron():
    css = _strip_comments_dw136(CSS_dw136.read_text(encoding="utf-8"))
    (v,) = set(re.findall(r"--lf-iron\s*:\s*(#[0-9A-Fa-f]{6})", css))
    return v.upper()


def test_dw138_blend_helper_known_answers():
    # Designer's measured failing values on the old CSS.
    assert _blend_on_white("#4D4D4D", 0.7) == "#828282"
    assert round(_contrast_dw136("#828282", "#FFFFFF"), 2) == 3.84
    assert _blend_on_white("#4D4D4D", 0.85 * 0.7) == "#959595"
    assert round(_contrast_dw136("#959595", "#FFFFFF"), 2) == 3.00


def test_dw138_mobile_tree_meta_has_no_opacity():
    bodies = _all_bodies(".mobile-tree-meta")
    assert bodies, "missing .mobile-tree-meta rule"
    assert _opacity(".mobile-tree-meta") == 1.0
    assert all("iron" in _decl(b, "color").lower() for b in bodies if "color" in b)


@pytest.mark.parametrize("row", ["region", "site", "conduit"])
def test_dw138_mobile_tree_meta_compound_contrast(row):
    alpha = _opacity(f".mobile-tree-row--{row}") * _opacity(".mobile-tree-meta")
    fg = _blend_on_white(_iron(), alpha)
    ratio = _contrast_dw136(fg, "#FFFFFF")
    assert ratio >= 4.5, (row, alpha, fg, round(ratio, 2))


# ---------------------------------------------------------------------------
# BUG-DW-143 / BUG-DW-144: WCAG 1.4.11 non-text contrast (>=3:1) for the
# /topology toolbar button, overlay toggle (border + unchecked dot) and the
# path-trace Clear button. Platinum #E8E8E8 on white was 1.23:1.
# Checked / hover states and .topo-chip must stay dark teal (unchanged).
# ---------------------------------------------------------------------------

def _root_vars_dw136():
    css = _strip_comments_dw136(CSS_dw136.read_text(encoding="utf-8"))
    return {k: v.upper() for k, v in re.findall(r"(--lf-[a-z-]+)\s*:\s*(#[0-9A-Fa-f]{6})", css)}


def _resolve_dw136(value):
    """Hex colour of a declaration value: literal #hex or var(--lf-*)."""
    m = re.search(r"#[0-9A-Fa-f]{6}", value)
    if m:
        return m.group(0).upper()
    m = re.search(r"var\(\s*(--lf-[a-z-]+)", value, flags=re.I)
    assert m, value
    return _root_vars_dw136()[m.group(1).lower()]


def _base_body(selector):
    """The single top-level (non-@media) rule body for `selector`."""
    css = _strip_comments_dw136(CSS_dw136.read_text(encoding="utf-8"))
    bodies = re.findall(r"(?m)^" + re.escape(selector) + r"\s*\{([^}]*)\}", css)
    assert len(bodies) == 1, (selector, len(bodies))
    return bodies[0]


def _border_hex(body):
    m = re.findall(r"(?:^|;|\s)border\s*:\s*([^;]+);", body)
    assert len(m) == 1, body
    return _resolve_dw136(m[0])


def _blend_hex(fg_hex, alpha, bg_hex):
    f = [int(fg_hex[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(bg_hex[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x * alpha + y * (1 - alpha)):02X}" for x, y in zip(f, b))


def test_dw143_known_answers():
    v = _root_vars_dw136()
    assert v["--lf-platinum"] == "#E8E8E8"
    assert v["--lf-platinum-shade"] == "#858585"
    assert round(_contrast_dw136("#E8E8E8", "#FFFFFF"), 2) == 1.23
    assert round(_contrast_dw136("#858585", "#FFFFFF"), 2) == 3.69


@pytest.mark.parametrize("selector", [".topo-toolbar button", ".topo-toggle"])
def test_dw143_white_surface_borders_meet_3_to_1(selector):
    # Both controls set background: var(--lf-white) and sit on the white toolbar.
    body = _base_body(selector)
    assert _resolve_dw136(_decl(body, "background")) == "#FFFFFF"
    fg = _border_hex(body)
    assert fg != "#E8E8E8"
    assert _contrast_dw136(fg, "#FFFFFF") >= 3.0, (selector, fg)


def _path_trace_clear_surfaces():
    """Clear has background:none inside .path-trace-banner, which renders in a
    fragment directly in main.page-content (no white card) on the body.
    Surface = banner background teal tint (each gradient stop) over the body
    colour, plus the :hover platinum fill."""
    body_bg = _resolve_dw136(_decl(_base_body("body"), "background-color"))
    banner_bg = _decl(_base_body(".path-trace-banner"), "background")
    alphas = [float(a) for a in re.findall(r"RGBA\(0,\s*98,\s*114,\s*([0-9.]+)\)", banner_bg)]
    assert alphas, banner_bg
    hover = _resolve_dw136(_decl(_base_body(".path-trace-clear:hover"), "background"))
    return body_bg, [_blend_hex("#006272", a, body_bg) for a in alphas] + [hover]


def test_dw143_path_trace_clear_surface_known_answer():
    body_bg, surfaces = _path_trace_clear_surfaces()
    assert body_bg == "#E8E8E8"  # body is platinum, so white-only maths is wrong here
    # The designer's platinum-shade would fail on the 6% stop: 2.76:1.
    assert round(min(_contrast_dw136("#858585", s) for s in surfaces), 2) == 2.76


def test_dw143_path_trace_clear_on_banner_meets_3_to_1():
    body = _base_body(".path-trace-clear")
    assert "NONE" in _decl(body, "background")
    fg = _border_hex(body)
    _, surfaces = _path_trace_clear_surfaces()
    worst = min(_contrast_dw136(fg, s) for s in surfaces)
    assert worst >= 3.0, (fg, surfaces, round(worst, 2))


def test_dw144_unchecked_toggle_dot_meets_3_to_1():
    body = _base_body(".topo-toggle .toggle-dot")
    fg = _resolve_dw136(_decl(body, "background"))
    assert fg != "#E8E8E8"
    assert _contrast_dw136(fg, "#FFFFFF") >= 3.0, fg


@pytest.mark.parametrize("selector,prop", [
    ('.topo-toggle[aria-checked="true"]', "border-color"),
    ('.topo-toggle[aria-checked="true"] .toggle-dot', "background"),
    (".topo-toggle:hover", "border-color"),
    (".topo-toolbar button:hover", "border-color"),
])
def test_dw143_checked_and_hover_states_stay_dark_teal(selector, prop):
    assert _resolve_dw136(_decl(_base_body(selector), prop)) == "#006272"


def test_dw143_topo_chip_not_touched():
    bodies = _all_bodies(".topo-toolbar .topo-chip")
    assert bodies
    assert _resolve_dw136(_decl(_base_body(".topo-toolbar .topo-chip"), "border-color")
                    if "border-color" in _base_body(".topo-toolbar .topo-chip")
                    else _border_hex(_base_body(".topo-toolbar .topo-chip"))) == "#006272"
    assert not any("platinum-shade" in b for b in bodies)


# ---------------------------------------------------------------------------
# BUG-DW-145: score gauge track (WCAG 1.4.11). ScoreGauge renders in the
# service-table rows, so the track outline is checked against every row surface
# (white, platinum zebra, 5% teal hover). Fills are checked against the white interior.
# ---------------------------------------------------------------------------

GAUGE = ".score-gauge .gauge-bar"


def _score_token(name):
    css = _strip_comments_dw136(CSS_dw136.read_text(encoding="utf-8"))
    m = re.search(r"--score-" + name + r"\s*:\s*([^;]+);", css)
    assert m, name
    return _resolve_dw136(m.group(1))


def _row_surfaces():
    zebra = _resolve_dw136(_decl(_base_body(".data-table tbody tr:nth-child(even)"), "background"))
    hover_decl = _decl(_base_body(".data-table tbody tr:hover"), "background")
    m = re.search(r"rgba\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*([\d.]+)\s*\)", hover_decl, flags=re.I)
    assert m, hover_decl
    fg = "#" + "".join(f"{int(m.group(i)):02X}" for i in (1, 2, 3))
    hover = _blend_hex(fg, float(m.group(4)), "#FFFFFF")
    return {"white": "#FFFFFF", "zebra": zebra, "hover": hover}


def test_dw145_known_answers():
    s = _row_surfaces()
    assert s["zebra"] == "#E8E8E8"
    assert s["hover"] == "#F2F7F8"
    assert round(_contrast_dw136("#858585", "#FFFFFF"), 2) == 3.69
    assert round(_contrast_dw136("#E8E8E8", "#FFFFFF"), 2) == 1.23  # designer's measured failing value


def test_dw145_gauge_track_has_platinum_shade_border():
    body = _base_body(GAUGE)
    assert "var(--lf-platinum-shade)" in body
    assert _border_hex(body) == "#858585"
    assert re.search(r"border\s*:\s*1px\s+solid", body)


@pytest.mark.parametrize("surface", ["white", "zebra", "hover"])
def test_dw145_track_outline_meets_3_to_1_on_every_row_surface(surface):
    border = _border_hex(_base_body(GAUGE))
    bg = _row_surfaces()[surface]
    assert _contrast_dw136(border, bg) >= 3.0, (surface, border, bg, _contrast_dw136(border, bg))


def test_dw145_track_interior_is_white():
    assert _resolve_dw136(_decl(_base_body(GAUGE), "background")) == "#FFFFFF"


@pytest.mark.parametrize("grade", ["excellent", "good", "poor", "failing"])
def test_dw145_fills_meet_3_to_1_on_white_interior(grade):
    interior = _resolve_dw136(_decl(_base_body(GAUGE), "background"))
    assert _contrast_dw136(_score_token(grade), interior) >= 3.0, grade


def test_dw145_no_media_rule_reintroduces_platinum_track():
    for b in _all_bodies(GAUGE):
        assert "var(--lf-platinum)" not in b.replace("var(--lf-platinum-shade)", ""), b


# ============================================================================
# Section DW131 (merged from tests/test_svg_label_scale_dw131.py, P395/P378)
# ============================================================================

"""
BUG-DW-131: SVG label counter-scaling tests.

Acceptance criteria:
  (a) rendered label px >= 10 at 736, 960 and 1200 px widths
  (b) hazard name label hidden at scale < 0.8, shown at scale >= 0.8
  (c) labels do not collide at 736 px for the demo region (geometry check)
  (d) DW-115/117/119 suites stay green (run separately)
  (e) grep lu""" """men in ui/ = 0
  (f) fontFamily literals removed from SiteGraph
"""


# ── paths ──────────────────────────────────────────────────────────────
PROJECT = os.path.join(
    "/Workspace/Users/stephen.hage@databricks.com",
    "provable-resilience-intelligence",
)
UI_DIR = os.path.join(
    PROJECT,
    "apps/resilience-scorecard/src/resilience_scorecard/ui",
)
LIB_DIR = os.path.join(UI_DIR, "lib")
CSS_PATH_dw131 = os.path.join(UI_DIR, "styles/lakelink-theme.css")
TOPOLOGY_PATH = os.path.join(UI_DIR, "routes/topology.tsx")

# ── Node evaluation for the pure TS helper ─────────────────────────────
def _node_ts_dw131(code: str) -> str:
    """Run a TypeScript snippet in Node 22 --experimental-strip-types."""
    result = subprocess.run(
        ["node", "--experimental-strip-types", "-e", code],
        capture_output=True, text=True, timeout=10,
        cwd=LIB_DIR,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr)
    return result.stdout.strip()


# ── Pure-function unit tests (run via Node) ────────────────────────────

class TestScaledFontSize:
    """scaledFontSize returns a viewBox fontSize that renders >= minCssPx."""

    @pytest.mark.parametrize("wrapW,wrapH", [(736, 500), (960, 500), (1200, 600)])
    def test_layer_label_at_least_10px(self, wrapW, wrapH):
        """Layer labels (base 11) render >= 10 CSS px at all tested widths."""
        out = _node_ts_dw131(textwrap.dedent(f"""\
            import {{ svgScale, scaledFontSize, renderedPx }} from './svg-label-scale.ts';
            const sc = svgScale({wrapW}, {wrapH});
            const fs = scaledFontSize(11, sc);
            const px = renderedPx(fs, sc);
            console.log(JSON.stringify({{ scale: sc, fontSize: fs, renderedPx: px }}));
        """))
        data = __import__("json").loads(out)
        assert data["renderedPx"] >= 10.0, f"at {wrapW}px: rendered {data['renderedPx']:.1f}px < 10"

    @pytest.mark.parametrize("wrapW,wrapH", [(736, 500), (960, 500), (1200, 600)])
    def test_t1_site_label_at_least_10px(self, wrapW, wrapH):
        """T1 site labels (base 14) render >= 10 CSS px."""
        out = _node_ts_dw131(textwrap.dedent(f"""\
            import {{ svgScale, scaledFontSize, renderedPx }} from './svg-label-scale.ts';
            const sc = svgScale({wrapW}, {wrapH});
            const fs = scaledFontSize(14, sc);
            const px = renderedPx(fs, sc);
            console.log(JSON.stringify({{ renderedPx: px }}));
        """))
        data = __import__("json").loads(out)
        assert data["renderedPx"] >= 10.0

    @pytest.mark.parametrize("wrapW,wrapH", [(736, 500), (960, 500), (1200, 600)])
    def test_t2_site_label_at_least_10px(self, wrapW, wrapH):
        """T2 site labels (base 11) render >= 10 CSS px."""
        out = _node_ts_dw131(textwrap.dedent(f"""\
            import {{ svgScale, scaledFontSize, renderedPx }} from './svg-label-scale.ts';
            const sc = svgScale({wrapW}, {wrapH});
            const fs = scaledFontSize(11, sc);
            const px = renderedPx(fs, sc);
            console.log(JSON.stringify({{ renderedPx: px }}));
        """))
        data = __import__("json").loads(out)
        assert data["renderedPx"] >= 10.0

    @pytest.mark.parametrize("wrapW,wrapH", [(736, 500), (960, 500), (1200, 600)])
    def test_clli_label_at_least_10px(self, wrapW, wrapH):
        """CLLI code labels (base 10) render >= 10 CSS px."""
        out = _node_ts_dw131(textwrap.dedent(f"""\
            import {{ svgScale, scaledFontSize, renderedPx }} from './svg-label-scale.ts';
            const sc = svgScale({wrapW}, {wrapH});
            const fs = scaledFontSize(10, sc);
            const px = renderedPx(fs, sc);
            console.log(JSON.stringify({{ renderedPx: px }}));
        """))
        data = __import__("json").loads(out)
        assert data["renderedPx"] >= 10.0

    @pytest.mark.parametrize("wrapW,wrapH", [(736, 500), (960, 500)])
    def test_hazard_name_label_at_least_10px_when_shown(self, wrapW, wrapH):
        """Hazard name label (base 9) renders >= 10 CSS px when shown (scale >= 0.8)."""
        out = _node_ts_dw131(textwrap.dedent(f"""\
            import {{ svgScale, scaledFontSize, renderedPx, showHazardNameLabel }} from './svg-label-scale.ts';
            const sc = svgScale({wrapW}, {wrapH});
            const fs = scaledFontSize(9, sc);
            const px = renderedPx(fs, sc);
            const show = showHazardNameLabel(sc);
            console.log(JSON.stringify({{ renderedPx: px, show: show, scale: sc }}));
        """))
        data = __import__("json").loads(out)
        # When shown, it should be >= 10
        if data["show"]:
            assert data["renderedPx"] >= 10.0

    def test_at_1200_no_counter_scaling(self):
        """At full size (1200 x 600), no counter-scaling needed — fontSize == base."""
        out = _node_ts_dw131(textwrap.dedent("""\
            import { svgScale, scaledFontSize } from './svg-label-scale.ts';
            const sc = svgScale(1200, 600);
            console.log(JSON.stringify({
                s11: scaledFontSize(11, sc),
                s14: scaledFontSize(14, sc),
                s10: scaledFontSize(10, sc),
                s9: scaledFontSize(9, sc),
                scale: sc,
            }));
        """))
        data = __import__("json").loads(out)
        assert data["scale"] == 1.0
        assert data["s11"] == 11
        assert data["s14"] == 14
        assert data["s10"] == 10
        assert data["s9"] == 10  # base 9 counter-scaled to 10 even at scale 1


class TestShowHazardNameLabel:
    """Hazard name label visibility threshold (scale < 0.8 → hidden)."""

    def test_hidden_at_736(self):
        """At 736 px (scale ~0.613), hazard name is hidden."""
        out = _node_ts_dw131(textwrap.dedent("""\
            import { svgScale, showHazardNameLabel } from './svg-label-scale.ts';
            const sc = svgScale(736, 500);
            console.log(JSON.stringify({ scale: sc, show: showHazardNameLabel(sc) }));
        """))
        data = __import__("json").loads(out)
        assert data["scale"] < 0.8
        assert data["show"] is False

    def test_shown_at_960(self):
        """At 960 px (scale 0.8), hazard name is shown."""
        out = _node_ts_dw131(textwrap.dedent("""\
            import { svgScale, showHazardNameLabel } from './svg-label-scale.ts';
            const sc = svgScale(960, 500);
            console.log(JSON.stringify({ scale: sc, show: showHazardNameLabel(sc) }));
        """))
        data = __import__("json").loads(out)
        assert data["scale"] >= 0.8
        assert data["show"] is True

    def test_shown_at_1200(self):
        """At 1200 px (scale 1.0), hazard name is shown."""
        out = _node_ts_dw131(textwrap.dedent("""\
            import { svgScale, showHazardNameLabel } from './svg-label-scale.ts';
            const sc = svgScale(1200, 600);
            console.log(JSON.stringify({ show: showHazardNameLabel(sc) }));
        """))
        data = __import__("json").loads(out)
        assert data["show"] is True

    def test_threshold_exact(self):
        """scale == 0.8 exactly → shown (>= threshold)."""
        out = _node_ts_dw131(textwrap.dedent("""\
            import { showHazardNameLabel, HAZARD_NAME_HIDE_SCALE } from './svg-label-scale.ts';
            console.log(JSON.stringify({
                threshold: HAZARD_NAME_HIDE_SCALE,
                atThreshold: showHazardNameLabel(0.8),
                belowThreshold: showHazardNameLabel(0.799),
            }));
        """))
        data = __import__("json").loads(out)
        assert data["threshold"] == 0.8
        assert data["atThreshold"] is True
        assert data["belowThreshold"] is False


class TestSvgScale:
    """svgScale computes CSS px per viewBox unit for xMidYMid meet."""

    def test_width_constrained(self):
        """At 736x500, width constrains: scale = 736/1200."""
        out = _node_ts_dw131(textwrap.dedent("""\
            import { svgScale } from './svg-label-scale.ts';
            console.log(JSON.stringify(svgScale(736, 500)));
        """))
        scale = __import__("json").loads(out)
        expected = 736 / 1200
        assert abs(scale - expected) < 1e-9

    def test_height_constrained(self):
        """When height is tighter, use svgH ratio."""
        out = _node_ts_dw131(textwrap.dedent("""\
            import { svgScale } from './svg-label-scale.ts';
            console.log(JSON.stringify(svgScale(1200, 300)));
        """))
        scale = __import__("json").loads(out)
        expected = 300 / 600
        assert abs(scale - expected) < 1e-9

    def test_full_size(self):
        """At 1200x600, scale = 1."""
        out = _node_ts_dw131(textwrap.dedent("""\
            import { svgScale } from './svg-label-scale.ts';
            console.log(JSON.stringify(svgScale(1200, 600)));
        """))
        assert __import__("json").loads(out) == 1.0

    def test_zero_protection(self):
        """Zero dimensions return 1 (no division by zero)."""
        out = _node_ts_dw131(textwrap.dedent("""\
            import { svgScale } from './svg-label-scale.ts';
            console.log(JSON.stringify(svgScale(0, 0)));
        """))
        assert __import__("json").loads(out) == 1.0


# ── TSX source assertions ──────────────────────────────────────────────

def _read_dw131(path: str) -> str:
    with open(path, "r") as f:
        return f.read()


def _site_graph_src() -> str:
    """Extract SiteGraph function body from topology.tsx."""
    full = _read_dw131(TOPOLOGY_PATH)
    start = full.index("function SiteGraph(")
    return full[start:]


class TestTopologySource:
    """Assert the TSX source matches the BUG-DW-131 spec."""

    def test_no_fontfamily_in_sitegraph(self):
        """No inline fontFamily literals remain in SiteGraph."""
        src = _site_graph_src()
        assert "fontFamily" not in src, "fontFamily literal found in SiteGraph"

    def test_svg_label_primary_class_used(self):
        """CSS class svg-label-primary is used for site/layer/hazard labels."""
        src = _site_graph_src()
        count = src.count('className="svg-label-primary"')
        assert count >= 4, f"Expected >= 4 uses, found {count}"

    def test_svg_label_mono_class_used(self):
        """CSS class svg-label-mono is used for the CLLI code label."""
        src = _site_graph_src()
        assert 'className="svg-label-mono"' in src

    def test_counter_scaled_layer_labels(self):
        """Layer labels use scaledFontSize(11, canvasScale)."""
        src = _site_graph_src()
        assert "scaledFontSize(11, canvasScale)" in src

    def test_counter_scaled_site_labels(self):
        """Site labels use scaledFontSize with canvasScale."""
        src = _site_graph_src()
        assert "scaledFontSize(isT1 ? 14 : 11, canvasScale)" in src

    def test_counter_scaled_clli_label(self):
        """CLLI label uses scaledFontSize(10, canvasScale)."""
        src = _site_graph_src()
        assert "scaledFontSize(10, canvasScale)" in src

    def test_hazard_name_gated(self):
        """Hazard name label is gated by showHazardNameLabel(canvasScale)."""
        src = _site_graph_src()
        assert "showHazardNameLabel(canvasScale)" in src

    def test_canvas_scale_state(self):
        """SiteGraph has a canvasScale state driven by ResizeObserver."""
        src = _site_graph_src()
        assert "const [canvasScale, setCanvasScale]" in src

    def test_resize_observer_unconditional(self):
        """The scale ResizeObserver runs unconditionally (dependency [])."""
        src = _site_graph_src()
        # The scale useLayoutEffect should have [] dependency
        assert "svgScale(wrap.clientWidth, wrap.clientHeight)" in src

    def test_hazard_aria_label_unchanged(self):
        """The hazard marker aria-label is byte-identical (not changed by DW-131)."""
        src = _site_graph_src()
        assert 'aria-label={`${h.hazard_type.replace(/_/g, " ")} hazard: ${h.name}, severity ${h.severity}' in src


class TestCssClasses:
    """Assert the CSS classes are defined in lakelink-theme.css."""

    def test_svg_label_primary_defined(self):
        css = _read_dw131(CSS_PATH_dw131)
        assert ".svg-label-primary" in css
        assert "var(--font-primary)" in css

    def test_svg_label_mono_defined(self):
        css = _read_dw131(CSS_PATH_dw131)
        assert ".svg-label-mono" in css
        assert "var(--font-mono)" in css


class TestNoBrandViolation:
    """No 'lu""" """men' (case-insensitive) in ui/ files we touched."""

    def test_no_legacy_brand_in_svg_label_scale(self):
        src = _read_dw131(os.path.join(LIB_DIR, "svg-label-scale.ts"))
        assert "lu" "men" not in src.lower()

    def test_no_legacy_brand_in_topology_sitegraph(self):
        """SiteGraph section has no lu""" """men reference."""
        src = _site_graph_src()
        # Exclude comments/strings that mention the project history
        lines = [ln for ln in src.split("\n") if "lu" "men" in ln.lower()]
        assert len(lines) == 0, f"Found lu" f"men: {lines}"


class TestCollisionCheck736:
    """At 736 px, counter-scaled labels should not collide.
    Layer labels: y=80 (BACKBONE) and y=340 (REGIONAL).
    Max counter-scaled fontSize at 736: max(11, 10/0.613) = 16.3.
    Gap between labels: 340 - 80 = 260 viewBox units >> 16.3."""

    def test_layer_labels_no_collision(self):
        out = _node_ts_dw131(textwrap.dedent("""\
            import { svgScale, scaledFontSize } from './svg-label-scale.ts';
            const sc = svgScale(736, 500);
            const fs = scaledFontSize(11, sc);
            // Layer 1 at y=80, Layer 2 at y=340. Gap must exceed fontSize.
            console.log(JSON.stringify({ fontSize: fs, gap: 340 - 80 }));
        """))
        data = __import__("json").loads(out)
        assert data["gap"] > data["fontSize"] * 2, "Layer labels would collide"

    def test_site_label_below_circle(self):
        """CLLI code (y = p.y + r + 16) stays below the circle (r >= 16 for T1)."""
        out = _node_ts_dw131(textwrap.dedent("""\
            import { svgScale, scaledFontSize } from './svg-label-scale.ts';
            const sc = svgScale(736, 500);
            const clliFs = scaledFontSize(10, sc);
            const siteFs = scaledFontSize(14, sc);
            // Site circle r is >= 16 for T1. CLLI starts at r+16 below centre.
            // The site label (DC/CO) is at centre+4, ascending ~siteFs.
            // Gap between site label bottom and CLLI top: (r+16) - (4+siteFs/2)
            const r = 16;
            const gap = (r + 16) - (4 + siteFs / 2);
            console.log(JSON.stringify({ clliFs, siteFs, gap }));
        """))
        data = __import__("json").loads(out)
        assert data["gap"] > 0, "CLLI label would collide with site circle"
