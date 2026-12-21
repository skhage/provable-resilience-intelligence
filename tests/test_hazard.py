"""Consolidated tests: hazard (P379). Merged from 4 modules: test_hazard_band_km_dw135.py, test_hazard_locale_fmt_dw192.py, test_hazard_severity_dw165.py, test_hazard_spans_red_contrast_dw172.py."""


# ======================================================================
# Section: test_hazard_band_km_dw135.py
# ======================================================================
"""BUG-DW-135: hazard proximity band labels use SI spacing (one space before km).

Designer ruling (S93): 'Direct Impact (<1 km)', 'Near Field (1\u20135 km)'
(U+2013 en dash kept), 'Buffer Zone (\u22655 km)' (U+2265 kept), and the KPI
label 'Direct Impact (&lt;1 km)'. Copy only; no class/colour change.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HAZ = ROOT / "apps/resilience-scorecard/src/resilience_scorecard/ui/components/hazards"
TABLE = HAZ / "hazard-crosswalk-table.tsx"
KPIS = HAZ / "hazard-crosswalk-kpis.tsx"
UNIT_RE = re.compile(r"\d km\)$")


def _band_labels():
    src = TABLE.read_text(encoding="utf-8")
    block = re.search(r"const BAND_LABELS[^{]*\{(.*?)\};", src, re.S)
    assert block, "BAND_LABELS block not found"
    return dict(re.findall(r'(\w+):\s*"([^"]*)"', block.group(1)))


def _kpi_direct_label():
    src = KPIS.read_text(encoding="utf-8")
    labels = re.findall(r'<div className="kpi-label">([^<]*)</div>', src)
    direct = [lbl for lbl in labels if lbl.startswith("Direct Impact")]
    assert len(direct) == 1, labels
    return direct[0]


def test_band_labels_exact_copy():
    assert _band_labels() == {
        "direct_impact": "Direct Impact (<1 km)",
        "near_field": "Near Field (1\u20135 km)",
        "buffer_zone": "Buffer Zone (\u22655 km)",
    }


def test_all_band_labels_and_kpi_label_match_si_unit_pattern():
    labels = list(_band_labels().values()) + [_kpi_direct_label()]
    assert len(labels) == 4
    for label in labels:
        assert UNIT_RE.search(label), label


def test_kpi_direct_impact_label_exact():
    assert _kpi_direct_label() == "Direct Impact (&lt;1 km)"


def test_no_unspaced_km_in_hazard_components():
    for f in HAZ.glob("*.tsx"):
        src = f.read_text(encoding="utf-8")
        assert not re.search(r"\dkm\b", src), f.name


def test_dash_and_ge_glyphs_preserved():
    labels = _band_labels()
    assert "\u2013" in labels["near_field"] and "-" not in labels["near_field"]
    assert "\u2265" in labels["buffer_zone"] and ">=" not in labels["buffer_zone"]



# ======================================================================
# Section: test_hazard_locale_fmt_dw192.py
# ======================================================================
"""BUG-DW-192: /hazards KPI cards and crosswalk table pin counts to en-US (section 6.4).

Static checks on the 3 hazard components plus a Node known-answer test of the shared
formatCount helper run under a German process locale.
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
HZ = os.path.join(UI, "components", "hazards")
FILES = {
    "hazard-kpi-row.tsx": ["active_hazards", "spans_at_risk", "services_impacted"],
    "hazard-crosswalk-kpis.tsx": ["total_intersections", "distinct_spans_exposed",
                                  "total_spans", "direct_impact_count"],
    "hazard-crosswalk-table.tsx": ["rows.length", "row.intersection_count", "row.distinct_spans",
                                   "totals.intersection_count", "totals.distinct_spans"],
}
_HELPER = os.path.join(UI, "lib", "bb-srlg-disclosure.ts")
_IMPORT = 'import { formatCount } from "@/lib/bb-srlg-disclosure";'
_BARE = re.compile(r"\.toLocaleString\(\s*\)")


def _read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def _ui_sources():
    for root, _dirs, names in os.walk(UI):
        if "node_modules" in root:
            continue
        for n in names:
            if n.endswith((".ts", ".tsx")):
                yield os.path.join(root, n)


# ---------- static ----------

def test_no_bare_tolocalestring_anywhere_in_ui():
    hits = [f"{os.path.relpath(p, UI)}:{i}" for p in _ui_sources()
            for i, line in enumerate(_read(p).splitlines(), 1) if _BARE.search(line)]
    assert hits == [], hits


@pytest.mark.parametrize("name", sorted(FILES))
def test_hazard_file_has_no_tolocalestring_and_imports_shared_helper(name):
    src = _read(os.path.join(HZ, name))
    assert "toLocaleString(" not in src
    assert _IMPORT in src
    # no 4th local copy of a count formatter
    assert not re.search(r"function\s+(formatCount|fmtCount)\b", src)


@pytest.mark.parametrize("name,fields", sorted(FILES.items()))
def test_each_field_rendered_via_formatcount(name, fields):
    src = _read(os.path.join(HZ, name))
    for f in fields:
        expr = f if "." in f else "summary." + f
        assert f"formatCount({expr})" in src, expr


@pytest.mark.parametrize("name", ["hazard-kpi-row.tsx", "hazard-crosswalk-kpis.tsx"])
def test_kpi_aria_label_matches_visible_value(name):
    src = _read(os.path.join(HZ, name))
    pairs = 0
    for m in re.finditer(r"aria-label=\{`[^`]*\$\{formatCount\(([^)]+)\)\}[^`]*`\}(.*?)</div>\s*</div>",
                         src, re.S):
        expr, body = m.group(1), m.group(2)
        assert f"kpi-value\">{{formatCount({expr})}}" in body, expr
        pairs += 1
    assert pairs >= (3 if name == "hazard-kpi-row.tsx" else 2)


def test_branding_clean():
    banned = "lu" + "men"
    for name in FILES:
        assert banned not in _read(os.path.join(HZ, name)).lower()


# ---------- node known-answer under a German locale ----------

def _node(expr, lang="de_DE.UTF-8"):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    d = tempfile.mkdtemp()
    shutil.copy(_HELPER, os.path.join(d, "m.ts"))
    main = os.path.join(d, "main.ts")
    with open(main, "w") as f:
        f.write("import * as M from './m.ts';\nconsole.log(JSON.stringify(" + expr + "));\n")
    env = dict(os.environ, LANG=lang, LC_ALL=lang)
    r = subprocess.run([node, "--experimental-strip-types", "--no-warnings", main],
                       capture_output=True, text=True, timeout=20, env=env)
    if r.returncode != 0 and "strip-types" in r.stderr:
        pytest.skip("node lacks --experimental-strip-types")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip())


@pytest.mark.parametrize("n,out", [(173323, "173,323"), (0, "0"), (10092, "10,092"), (31957, "31,957")])
def test_formatcount_known_answer_under_de_locale(n, out):
    assert _node(f"M.formatCount({n})") == out


def test_helper_differs_from_explicit_de_format():
    # Proves the pin matters: an explicit de-DE format would read as a decimal.
    d = _node("[M.formatCount(31957), (31957).toLocaleString('de-DE')]")
    assert d[0] == "31,957"
    assert d[1] != d[0]



# ======================================================================
# Section: test_hazard_severity_dw165.py
# ======================================================================
"""BUG-DW-165 regression tests: hazard severity badges and hazard error fallbacks.

Acceptance (from @designer S115, P172):
  (a) No hazard severity value (critical/high/medium/low) maps to an undefined
      badge class. The class list is parsed from lakelink-theme.css.
      Labels are capitalized. Each fg/bg pair is >= 4.5:1. Forced-colors
      rules cover every mapped class.
  (b) The 4 hazard ErrorBoundary fallbacks have role="alert" on the
      container, not on the Retry button.
  (c) grep lumen = 0.
The TSX is parsed as text because serverless has no JSX transpiler.
These tests fail on HEAD 22ed333 / 86df7f0 and pass after the fix.
"""
import pathlib
import re

import pytest

_UI = pathlib.Path(__file__).resolve().parent.parent / (
    "apps/resilience-scorecard/src/resilience_scorecard/ui"
)
_HAZ = _UI / "components/hazards"
_CSS = _UI / "styles/lakelink-theme.css"
_TABLE = _HAZ / "hazard-summary-table.tsx"
_FALLBACK_FILES = [
    "hazard-kpi-row.tsx",
    "hazard-summary-table.tsx",
    "hazard-crosswalk-kpis.tsx",
    "hazard-crosswalk-table.tsx",
]
# Live distinct values in geographic_hazard_event.severity (8,276 active rows).
LIVE_SEVERITIES = ["critical", "high", "medium", "low"]


@pytest.fixture(scope="module")
def css() -> str:
    return _CSS.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def table_src() -> str:
    return _TABLE.read_text(encoding="utf-8")


def _badge_classes(css: str) -> dict:
    """Return {class: (bg, fg)} for every `.badge.severity-X { background; color }` rule."""
    out = {}
    for m in re.finditer(r"\.badge\.(severity-[a-z]+)\s*\{([^}]*)\}", css):
        body = m.group(2)
        bg = re.search(r"background:\s*(#[0-9A-Fa-f]{6})", body)
        fg = re.search(r"(?<!-)color:\s*(#[0-9A-Fa-f]{6})", body)
        out[m.group(1)] = (bg and bg.group(1), fg and fg.group(1))
    return out


def _badge_map(src: str) -> dict:
    m = re.search(r"SEVERITY_BADGE_CLASS[^=]*=\s*\{([^}]*)\}", src)
    assert m, "SEVERITY_BADGE_CLASS lookup not found in hazard-summary-table.tsx"
    return dict(re.findall(r"(\w+)\s*:\s*\"(severity-[a-z]+)\"", m.group(1)))


def _lum(hex_: str) -> float:
    rgb = [int(hex_[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast(a: str, b: str) -> float:
    la, lb = sorted([_lum(a), _lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


# ---------- (a) severity badge mapping --------------------------------------


def test_contrast_helper_known_pair():
    """Positive control: black on white is 21:1."""
    assert round(_contrast("#000000", "#FFFFFF"), 1) == 21.0


def test_badge_no_raw_severity_interpolation(table_src: str):
    """The old `severity-${h.severity}` interpolation must be gone."""
    assert "severity-${h.severity}" not in table_src


@pytest.mark.parametrize("sev", LIVE_SEVERITIES)
def test_every_live_severity_maps_to_defined_class(sev, css, table_src):
    classes = _badge_classes(css)
    mapping = _badge_map(table_src)
    assert sev in mapping, f"severity '{sev}' missing from SEVERITY_BADGE_CLASS"
    assert mapping[sev] in classes, f"{sev} -> {mapping[sev]} not defined in CSS"


def test_mapping_matches_spec(table_src):
    assert _badge_map(table_src) == {
        "critical": "severity-critical",
        "high": "severity-major",
        "medium": "severity-moderate",
        "low": "severity-minor",
    }


def test_unknown_severity_falls_back_to_defined_class(table_src, css):
    m = re.search(r"SEVERITY_BADGE_CLASS\[[^\]]*\]\s*\?\?\s*\"(severity-[a-z]+)\"", table_src)
    assert m, "no ?? fallback class for unknown severities"
    assert m.group(1) in _badge_classes(css)


def test_mapped_classes_are_distinct(table_src):
    vals = list(_badge_map(table_src).values())
    assert len(set(vals)) == len(vals), "high/medium/low must not share a badge class"


@pytest.mark.parametrize("sev", LIVE_SEVERITIES)
def test_badge_contrast_aa(sev, css, table_src):
    bg, fg = _badge_classes(css)[_badge_map(table_src)[sev]]
    assert bg and fg, f"{sev}: badge rule lacks background/color"
    ratio = _contrast(fg, bg)
    assert ratio >= 4.5, f"{sev}: {fg} on {bg} = {ratio:.2f}:1 < 4.5:1"


def test_labels_capitalized(table_src):
    for label in ("Critical", "High", "Medium", "Low"):
        assert f'"{label}"' in table_src, f"visible label {label} missing"
    assert "{severityLabel(h.severity)}" in table_src


def test_forced_colors_cover_mapped_classes(css, table_src):
    fc = css[css.find("@media (forced-colors: active)") :]
    assert fc, "forced-colors block missing"
    styles = {}
    for cls in set(_badge_map(table_src).values()):
        m = re.search(r"\." + cls + r"\s*\{([^}]*border-style:\s*(\w+)[^}]*)\}", fc)
        assert m, f"forced-colors rule missing for .{cls}"
        width = re.search(r"border-width:\s*(\w+)", m.group(1))
        color = re.search(r"border-color:\s*(\w+)", m.group(1))
        styles[cls] = (m.group(2), width and width.group(1), color and color.group(1))
    assert len(set(styles.values())) == len(styles), f"forced-colors styles not distinct: {styles}"


# ---------- (b) role=alert on fallbacks -------------------------------------


@pytest.mark.parametrize("fname", _FALLBACK_FILES)
def test_fallback_container_role_alert(fname):
    src = (_HAZ / fname).read_text(encoding="utf-8")
    # BUG-DW-178: fallback moved to <RetryBoundary fallback={(retryButton) => ...}>.
    m = re.search(r"fallback=\{\(retryButton\) => \(\s*<div([^>]*)>", src)
    assert m, f"{fname}: fallbackRender container not found"
    assert 'role="alert"' in m.group(1), f"{fname}: fallback container lacks role=alert"
    assert not re.search(r"<button[^>]*role=\"alert\"", src), f"{fname}: role=alert on button"


# ---------- (c) branding -----------------------------------------------------


def test_no_lumen_in_touched_files():
    for p in [_CSS] + [_HAZ / f for f in _FALLBACK_FILES]:
        assert "lumen" not in p.read_text(encoding="utf-8").lower(), p.name



# ======================================================================
# Section: test_hazard_spans_red_contrast_dw172.py
# ======================================================================
"""BUG-DW-172 regression tests: risk-red table text contrast (WCAG 1.4.3).

Acceptance (from @designer S116):
  * hazard-summary-table spans_affected > 5 no longer uses inline var(--lf-risk-red) (#D32F2F, 4.06:1 on platinum zebra).
  * The emphasized number uses a CSS class whose color is #B71C1C (>= 4.5:1 on white, platinum zebra and teal hover rows).
  * Same fix applied to hazard-crosswalk-table direct_impact intersection counts (same pattern, same failure).
  * No .tsx file applies var(--lf-risk-red) as an inline text color.
  * grep lumen = 0 in touched files.
These tests fail on HEAD 9bba952 and pass after the fix.
"""
import pathlib
import re

_ROOT = pathlib.Path(__file__).resolve().parent.parent
_UI_dw172 = _ROOT / "apps/resilience-scorecard/src/resilience_scorecard/ui"
_CSS_dw172 = _UI_dw172 / "styles/lakelink-theme.css"
_SUMMARY = _UI_dw172 / "components/hazards/hazard-summary-table.tsx"
_CROSSWALK = _UI_dw172 / "components/hazards/hazard-crosswalk-table.tsx"


def _read_dw172(p: pathlib.Path) -> str:
    return p.read_text(encoding="utf-8")


def _lum_dw172(hex_: str) -> float:
    out = []
    for i in (1, 3, 5):
        c = int(hex_[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]


def _ratio(a: str, b: str) -> float:
    hi, lo = sorted((_lum_dw172(a), _lum_dw172(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def _blend(fg: str, bg: str, alpha: float) -> str:
    ch = [round(int(fg[i:i + 2], 16) * alpha + int(bg[i:i + 2], 16) * (1 - alpha)) for i in (1, 3, 5)]
    return "#" + "".join(f"{c:02X}" for c in ch)


def _var(src: str, name: str) -> str:
    m = re.search(rf"{re.escape(name)}\s*:\s*(#[0-9A-Fa-f]{{6}})", src)
    assert m, f"{name} not defined"
    return m.group(1).upper()


def _rule_body(src: str, selector: str) -> str:
    m = re.search(rf"(?m)^{re.escape(selector)}\s*\{{([^}}]*)\}}", src)
    assert m, f"{selector} rule missing"
    return m.group(1)


def test_summary_table_no_inline_risk_red():
    assert "var(--lf-risk-red)" not in _read_dw172(_SUMMARY)


def test_summary_table_spans_uses_class():
    assert re.search(r'spans_affected\s*>\s*5\s*\?\s*"text-risk-strong"', _read_dw172(_SUMMARY))


def test_crosswalk_table_no_inline_risk_red():
    assert "var(--lf-risk-red)" not in _read_dw172(_CROSSWALK)


def test_crosswalk_direct_impact_uses_class():
    assert re.search(r'"direct_impact"\s*\?\s*"text-risk-strong', _read_dw172(_CROSSWALK))


def test_text_token_value():
    assert _var(_read_dw172(_CSS_dw172), "--lf-risk-red-text") == "#B71C1C"


def test_text_risk_strong_uses_token():
    body = _rule_body(_read_dw172(_CSS_dw172), ".text-risk-strong")
    assert re.search(r"color\s*:\s*var\(--lf-risk-red-text\)", body)


def test_contrast_all_row_backgrounds():
    src = _read_dw172(_CSS_dw172)
    fg = _var(src, "--lf-risk-red-text")
    white, plat, teal = "#FFFFFF", _var(src, "--lf-platinum"), _var(src, "--lf-dark-teal")
    backgrounds = {
        "white": white,
        "platinum zebra": plat,
        "teal hover over white": _blend(teal, white, 0.05),
        "teal hover over platinum": _blend(teal, plat, 0.05),
    }
    for name, bg in backgrounds.items():
        assert _ratio(fg, bg) >= 4.5, f"{name}: {_ratio(fg, bg):.2f}:1"


def test_old_red_fails_on_zebra_documented():
    """Sanity check that the bug was real: #D32F2F is below 4.5:1 on platinum."""
    src = _read_dw172(_CSS_dw172)
    assert _ratio(_var(src, "--lf-risk-red"), _var(src, "--lf-platinum")) < 4.5


def test_semibold_declared_after_risk_strong():
    src = _read_dw172(_CSS_dw172)
    assert src.index(".text-semibold") > src.index(".text-risk-strong {")


def test_no_tsx_inline_risk_red_text():
    offenders = []
    for p in _UI_dw172.rglob("*.tsx"):
        if "node_modules" in p.parts:
            continue
        if re.search(r"color\s*:\s*[\"']var\(--lf-risk-red\)", _read_dw172(p)):
            offenders.append(str(p.relative_to(_UI_dw172)))
    assert not offenders, offenders


def test_no_lumen_in_touched_files_dw172():
    for p in (_CSS_dw172, _SUMMARY, _CROSSWALK):
        assert "lumen" not in _read_dw172(p).lower(), p.name
