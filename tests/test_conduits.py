"""Consolidated tests: conduits (P379). Merged from 7 modules: test_conduit_coverage.py, test_conduit_srlg_limit_qa131.py, test_conduits_dw091.py, test_conduits_dw095.py, test_conduits_dw128.py, test_conduits_number_format_dw179.py, test_conduits_pct_format_dw188.py."""


# ======================================================================
# Section: test_conduit_coverage.py
# ======================================================================
"""P35-APP-CONDUIT-COVERAGE-BADGE: conduit coverage models, mock fallback, router filter, SQL guard.

Project: Lakelink Fiber — Provable Resilience Intelligence
"""

import os
import sys

import pytest
from fastapi import HTTPException

APP_SRC = os.path.join(os.path.dirname(__file__), os.pardir, "apps", "resilience-scorecard", "src")
if APP_SRC not in sys.path:
    sys.path.insert(0, os.path.abspath(APP_SRC))

from resilience_scorecard.backend import router as r  # noqa: E402
from resilience_scorecard.backend.models import (  # noqa: E402
    ConduitCoverageOut,
    ConduitCoverageSummaryOut,
    SpanCoverageClass,
)
from resilience_scorecard.backend.services import catalog_sql as cs  # noqa: E402
from resilience_scorecard.backend.services.mock_data import (  # noqa: E402
    generate_mock_conduit_coverage,
    generate_mock_conduit_coverage_summary,
)


class _Unavailable:
    is_available = False


class _Capture:
    """Fake CatalogSql that records SQL instead of executing it."""
    is_available = True

    def __init__(self):
        self.sql = None
        self.params = None

    def _execute(self, sql, row_limit=12000, params=None):
        self.sql = sql
        self.params = params
        return []


LIVE_CLASSES = {"REAL_SEGMENTED", "BB_SEGMENTED", "INVENTORY_ONLY"}  # conduit_v4 v29 (B2)


def test_enum_covers_live_classes_plus_legacy():
    assert {e.value for e in SpanCoverageClass} == LIVE_CLASSES | {"BB_ONLY"}


def test_mock_rows_validate_against_model():
    rows = generate_mock_conduit_coverage()
    assert rows
    for row in rows:
        ConduitCoverageOut(**row)
    assert {row["span_coverage_class"] for row in rows} == LIVE_CLASSES


def test_unknown_class_does_not_fail_validation():
    """A new DE class must not 500 the API (which would silently fall back to mock)."""
    row = generate_mock_conduit_coverage()[0] | {"span_coverage_class": "FUTURE_CLASS"}
    assert ConduitCoverageOut(**row).span_coverage_class == "FUTURE_CLASS"


def test_mock_summary_matches_live_distribution():
    s = ConduitCoverageSummaryOut(**generate_mock_conduit_coverage_summary())
    counts = {c.span_coverage_class: c.conduit_count for c in s.classes}
    assert counts == {"REAL_SEGMENTED": 55, "BB_SEGMENTED": 92, "INVENTORY_ONLY": 1914}
    assert s.total_conduits == 2061


def test_summary_orders_known_classes_and_keeps_unknown():
    class _Rows(_Capture):
        def _execute(self, sql, row_limit=12000, params=None):
            return [
                {"span_coverage_class": "INVENTORY_ONLY", "conduit_count": 3, "length_km": 1, "segmented_km": 0},
                {"span_coverage_class": "ZZ_NEW", "conduit_count": 1, "length_km": 1, "segmented_km": 0},
                {"span_coverage_class": "REAL_SEGMENTED", "conduit_count": 2, "length_km": 1, "segmented_km": 1},
            ]
    s = cs.CatalogSqlService.get_conduit_coverage_summary(_Rows())
    assert [c["span_coverage_class"] for c in s["classes"]] == ["REAL_SEGMENTED", "INVENTORY_ONLY", "ZZ_NEW"]
    assert s["total_conduits"] == 6


def test_router_defaults_to_real_segmented():
    rows = r.list_conduit_coverage(csql=_Unavailable(), coverage_class="REAL_SEGMENTED", region=None)
    assert rows and all(x["span_coverage_class"] == "REAL_SEGMENTED" for x in rows)


def test_router_all_returns_every_class():
    rows = r.list_conduit_coverage(csql=_Unavailable(), coverage_class="all", region=None)
    assert {x["span_coverage_class"] for x in rows} == LIVE_CLASSES


def test_router_rejects_unknown_class():
    with pytest.raises(HTTPException) as exc:
        r.list_conduit_coverage(csql=_Unavailable(), coverage_class="x' OR 1=1 --", region=None)
    assert exc.value.status_code == 422


def test_sql_reads_v4_shadow_and_binds_region():
    """BUG-QA-077: region and class are bound parameters, never inlined."""
    fake = _Capture()
    cs.CatalogSqlService.list_conduit_coverage(fake, coverage_class="BB_SEGMENTED", region="We'st")
    assert "physical_resource_conduit_v4_candidate" in fake.sql
    assert "span_coverage_class = :coverage_class" in fake.sql
    assert "sa.region = :region" in fake.sql
    assert "We'st" not in fake.sql
    assert fake.params == {"coverage_class": "BB_SEGMENTED", "region": "We'st"}
    assert "{where}" not in fake.sql


def test_router_aliases_legacy_bb_only():
    """BUG-QA-078: legacy ?coverage_class=BB_ONLY returns BB_SEGMENTED rows, not an empty table."""
    rows = r.list_conduit_coverage(csql=_Unavailable(), coverage_class="bb_only", region=None)
    assert rows and all(x["span_coverage_class"] == "BB_SEGMENTED" for x in rows)


def test_router_passes_aliased_class_to_live_service():
    class _Live:
        is_available = True

        def __init__(self):
            self.seen = None

        def list_conduit_coverage(self, coverage_class, region):
            self.seen = coverage_class
            return []

    live = _Live()
    r.list_conduit_coverage(csql=live, coverage_class="BB_ONLY", region=None)
    assert live.seen == "BB_SEGMENTED"


def test_sql_service_rejects_unknown_class():
    with pytest.raises(ValueError):
        cs.CatalogSqlService.list_conduit_coverage(_Capture(), coverage_class="DROP")


def test_branding_in_new_route():
    path = os.path.join(
        APP_SRC, "resilience_scorecard", "ui", "routes", "conduits.tsx",
    )
    with open(path, encoding="utf-8") as f:
        text = f.read()
    assert "lu" "men" not in text.lower()
    assert "Lakelink Fiber" in text



# ======================================================================
# Section: test_conduit_srlg_limit_qa131.py
# ======================================================================
"""BUG-QA-131: _CONDUIT_SRLGS_SQL LIMIT is derived from CONDUIT_SRLG_LIST_CAP (single source of truth).

Before: the SQL text had a literal 'LIMIT 500' while _execute got row_limit=CONDUIT_SRLG_LIST_CAP.
Changing one without the other would make the cap and the UI 'Showing N of M' logic diverge.
Now the LIMIT is rendered from the int constant via _sql_limit(). The rendered SQL is byte-identical
to the previous text (sha pinned), so live behaviour is unchanged. The v3 _SRLG_BY_REGION_SQL stays
frozen (sha c24ace6c).
Project: Lakelink Fiber - Provable Resilience Intelligence.
"""

import ast
import hashlib
import os
import re
import sys
import types

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
APP_SRC_qa131 = os.path.join(ROOT, "apps", "resilience-scorecard", "src")
if APP_SRC_qa131 not in sys.path:
    sys.path.insert(0, APP_SRC_qa131)

from resilience_scorecard.backend.services import catalog_sql as cs  # noqa: E402

CS_PATH = os.path.join(
    APP_SRC_qa131, "resilience_scorecard", "backend", "services", "catalog_sql.py"
)

# sha256 of the SQL text at 5ed3011 (literal LIMIT 500). Rendering must not change a byte.
CONDUIT_SRLGS_SHA = "b89c86c2cced503e031b65863049b4c3c7f98ebe8bf9c4a80cef213dfb444206"
CONDUIT_SRLGS_V4_SHA = "402fed4d8cd5b4cb57f5409e91aa3baa6cb0e8e643d8ca8ef7540cbaf13b01a2"
SRLG_BY_REGION_V3_SHA = "c24ace6cb54b7d28d818043fbc414130d323bd1d34077c2e5ca91f6f7be92b5f"


def _sha(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def _assignment_node(tree: ast.Module, name: str) -> ast.AST:
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == name for t in node.targets
        ):
            return node.value
    raise AssertionError(f"{name} assignment not found")


def _load_with_cap(cap_src: str) -> types.ModuleType:
    """Exec catalog_sql source with a different cap literal, in an isolated module."""
    src = open(CS_PATH, encoding="utf-8").read()
    assert src.count("CONDUIT_SRLG_LIST_CAP = 500\n") == 1
    src = src.replace("CONDUIT_SRLG_LIST_CAP = 500\n", f"CONDUIT_SRLG_LIST_CAP = {cap_src}\n")
    mod = types.ModuleType("resilience_scorecard.backend.services._qa131_probe")
    mod.__package__ = "resilience_scorecard.backend.services"
    mod.__file__ = CS_PATH
    exec(compile(src, CS_PATH, "exec"), mod.__dict__)
    return mod


def test_sql_limit_equals_cap():
    for sql in (cs._CONDUIT_SRLGS_SQL, cs._CONDUIT_SRLGS_V4_SQL):
        assert re.findall(r"LIMIT\s+(\d+)", sql) == [str(cs.CONDUIT_SRLG_LIST_CAP)]
        assert sql.rstrip().endswith(f"LIMIT {cs.CONDUIT_SRLG_LIST_CAP}")


def test_rendered_sql_is_byte_identical_to_previous_text():
    assert _sha(cs._CONDUIT_SRLGS_SQL) == CONDUIT_SRLGS_SHA
    assert _sha(cs._CONDUIT_SRLGS_V4_SQL) == CONDUIT_SRLGS_V4_SHA


def test_v3_srlg_by_region_sql_still_frozen():
    assert _sha(cs._SRLG_BY_REGION_SQL) == SRLG_BY_REGION_V3_SHA


def test_no_literal_limit_in_conduit_srlgs_assignment():
    tree = ast.parse(open(CS_PATH, encoding="utf-8").read())
    value = _assignment_node(tree, "_CONDUIT_SRLGS_SQL")
    literals = [n.value for n in ast.walk(value) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
    assert not any(re.search(r"LIMIT\s+\d", s) for s in literals), "literal LIMIT N in SQL text"
    names = {n.id for n in ast.walk(value) if isinstance(n, ast.Name)}
    assert "CONDUIT_SRLG_LIST_CAP" in names


def test_cap_change_propagates_to_sql_and_v4():
    mod = _load_with_cap("37")
    assert mod.CONDUIT_SRLG_LIST_CAP == 37
    for sql in (mod._CONDUIT_SRLGS_SQL, mod._CONDUIT_SRLGS_V4_SQL):
        assert re.findall(r"LIMIT\s+(\d+)", sql) == ["37"]
    # Everything except the LIMIT number is unchanged.
    assert mod._CONDUIT_SRLGS_SQL.replace("LIMIT 37", "LIMIT 500") == cs._CONDUIT_SRLGS_SQL


@pytest.mark.parametrize("bad", [0, -1, True, False, 2.5, "500", "500; DROP TABLE x", None])
def test_sql_limit_rejects_non_positive_int(bad):
    with pytest.raises(ValueError):
        cs._sql_limit(bad)


def test_sql_limit_renders_positive_int():
    assert cs._sql_limit(1) == "LIMIT 1"
    assert cs._sql_limit(500) == "LIMIT 500"


def test_bad_cap_fails_at_import():
    with pytest.raises(ValueError):
        _load_with_cap("'500 OR 1=1'")


def test_execute_row_limit_uses_same_constant():
    src = open(CS_PATH, encoding="utf-8").read()
    assert re.search(r"sql, row_limit=CONDUIT_SRLG_LIST_CAP, params=", src)



# ======================================================================
# Section: test_conduits_dw091.py
# ======================================================================
"""BUG-DW-091: /conduits polish (binding, @designer S35/S40).

1) Inventory coverage pill must keep its shape on platinum zebra rows (it was platinum on platinum).
2) .coverage-warning left border is #C2410C (brand-orange #F26522 is < 3:1 on #FFF7ED, WCAG 1.4.11).
3) Contrast figures in the 'Conduit Coverage' CSS header comment must match measured values.
CSS-only; checked statically with a WCAG contrast calculator (no npm on serverless).
Project: Lakelink Fiber - Provable Resilience Intelligence
"""

import os
import re

ROOT_dw091 = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
UI = os.path.join(ROOT_dw091, "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui")
CSS_PATH = os.path.join(UI, "styles", "lakelink-theme.css")

WARN_BG = "#FFF7ED"
WHITE = "#FFFFFF"


def _css():
    with open(CSS_PATH, encoding="utf-8") as f:
        return f.read()


def _rel_lum(hexc):
    h = hexc.lstrip("#")
    ch = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    ch = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in ch]
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]


def _contrast(a, b):
    la, lb = sorted((_rel_lum(a), _rel_lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _vars(css):
    return {k: v.upper() for k, v in re.findall(r"--(lf-[a-z-]+):\s*(#[0-9A-Fa-f]{6})", css)}


def _resolve(val, v):
    m = re.search(r"var\(--(lf-[a-z-]+)\)", val)
    if m:
        return v[m.group(1)]
    m = re.search(r"#[0-9A-Fa-f]{6}", val)
    return m.group(0).upper() if m else val


def _base_rule(css, selector):
    """Top-level (column-0) rule only, so media-query overrides are skipped."""
    pat = r"(?m)^" + r"\s+".join(re.escape(p) for p in selector.split()) + r"\s*\{([^}]*)\}"
    m = re.search(pat, css)
    assert m, selector
    body = re.sub(r"/\*.*?\*/", "", m.group(1), flags=re.S)
    return dict((p.strip(), x.strip()) for p, x in
                (d.split(":", 1) for d in body.split(";") if ":" in d))


def _forced_colors_block(css):
    i = css.index(".coverage-badge { border-color: CanvasText; }")
    start = css.rfind("@media (forced-colors: active)", 0, i)
    assert start != -1
    return css[start:i + 60]


def test_contrast_helper_known_answers():
    assert round(_contrast("#006272", WHITE), 2) == 7.02
    assert round(_contrast("#000000", WHITE), 1) == 21.0
    assert round(_contrast(WHITE, WHITE), 1) == 1.0


def test_zebra_premise_is_platinum():
    css = _css()
    v = _vars(css)
    zebra = _resolve(_base_rule(css, ".data-table tbody tr:nth-child(even)")["background"], v)
    assert zebra == "#E8E8E8"


def test_badge_base_has_1px_border_so_border_color_renders():
    rule = _base_rule(_css(), ".badge")
    assert rule["border"].startswith("1px solid")


def test_inventory_pill_visible_on_zebra_and_white_rows():
    css = _css()
    v = _vars(css)
    zebra = _resolve(_base_rule(css, ".data-table tbody tr:nth-child(even)")["background"], v)
    inv = _base_rule(css, ".coverage-badge.cov-inv")
    bg = _resolve(inv["background"], v)
    border = _resolve(inv["border-color"], v)
    text = _resolve(inv["color"], v)
    assert bg != zebra, "pill fill must differ from the zebra row fill"
    # Pill boundary (outline) must meet 3:1 against both row fills (WCAG 1.4.11)
    assert _contrast(border, zebra) >= 3.0
    assert _contrast(border, WHITE) >= 3.0
    # Text on its own pill fill stays AA
    assert _contrast(text, bg) >= 4.5


def test_other_coverage_pills_unchanged():
    css = _css()
    assert _base_rule(css, ".coverage-badge.cov-real")["background"] == "#E0F2F1"
    assert _base_rule(css, ".coverage-badge.cov-bb")["background"] == "#FFEDD5"


def test_forced_colors_keeps_badge_outline():
    assert "border-color: CanvasText" in _forced_colors_block(_css())


def test_warning_border_is_c2410c_and_meets_non_text_contrast():
    css = _css()
    rule = _base_rule(css, ".coverage-warning")
    border = rule["border-left"]
    assert "#C2410C" in border.upper()
    assert "lf-accent-orange" not in border
    assert _contrast("#C2410C", WARN_BG) >= 3.0
    assert _contrast("#F26522", WARN_BG) < 3.0  # why the old token failed
    assert "coverage-warning { border-left-color: CanvasText; }" in css


def _header_comment(css):
    start = css.index("/* === Conduit Coverage (P35-APP-CONDUIT-COVERAGE-BADGE) ===")
    return css[start:css.index("*/", start)]


def test_header_comment_figures_match_measured_contrast():
    c = _header_comment(_css())
    expected = {
        "real": _contrast("#006272", "#E0F2F1"),
        "bb": _contrast("#9A3412", "#FFEDD5"),
        "inv": _contrast("#4D4D4D", WHITE),
    }
    badge_line = c[c.index("Badge text contrast"):c.index("Map lines")]
    for k, val in expected.items():
        m = re.search(k + r" (\d+\.\d+):1", badge_line)
        assert m, k
        assert abs(float(m.group(1)) - val) < 0.01, (k, m.group(1), val)
    line_part = c[c.index("Map lines"):]
    for k, color in (("real", "#006272"), ("bb", "#C2410C"), ("inv", "#858585")):
        m = re.search(k + r" " + color + r" (\d+\.\d+):1", line_part)
        assert m, k
        assert abs(float(m.group(1)) - _contrast(color, "#F7F9FA")) < 0.01
    # stale figures from the original comment must be gone
    assert "6.5:1" not in c and "5.53:1" not in c and "~" not in c


def test_inv_outline_figures_in_comment_match():
    c = _header_comment(_css())
    m = re.search(r"(\d+\.\d+):1 on platinum rows, (\d+\.\d+):1 on white rows", c)
    assert m
    assert abs(float(m.group(1)) - _contrast("#858585", "#E8E8E8")) < 0.01
    assert abs(float(m.group(2)) - _contrast("#858585", WHITE)) < 0.01


def test_no_old_brand_name():
    assert "lu" "men" not in _css().lower()



# ======================================================================
# Section: test_conduits_dw095.py
# ======================================================================
"""BUG-DW-095: /conduits status region accuracy + mobile corridor labels (binding, @designer S39).

1) The persistent .filter-result-count status must not keep the previous filter's count while the
   new query is suspended, nor after the error fallback shows (WCAG 4.1.3 / 3.3.1).
2) SVG .corridor-count xN labels are hidden at <=480px; the HTML .corridor-summary caption stays.
3) Region fallback copy matches the option label 'All regions'.
Static source checks plus Node known-answer evaluation of the pure copy module (no npm on serverless).
Project: Lakelink Fiber - Provable Resilience Intelligence
"""

import json
import os
import re
import shutil
import subprocess
import tempfile

import pytest

ROOT_dw095 = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
UI_dw095 = os.path.join(ROOT_dw095, "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui")
ROUTE = os.path.join(UI_dw095, "routes", "conduits.tsx")
STATUS_TS = os.path.join(UI_dw095, "lib", "conduits-status.ts")
CSS_PATH_dw095 = os.path.join(UI_dw095, "styles", "lakelink-theme.css")


def _read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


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


def _select_block(src, select_id):
    m = re.search(r'<select\s+id="' + re.escape(select_id) + r'"(.*?)</select>', src, re.S)
    assert m, select_id
    return m.group(1)


def _page_src():
    src = _read(ROUTE)
    i = src.index("function ConduitCoveragePage")
    return src[i:]


# ---------- (1) status copy: known answers ----------

def test_status_constants():
    d = _node_ts(STATUS_TS, "{a:M.ALL_REGIONS_LABEL, l:M.CONDUITS_LOADING_MSG, f:M.CONDUITS_FAILED_MSG}")
    assert d == {"a": "All regions", "l": "Loading conduits\u2026", "f": "Conduits failed to load."}


@pytest.mark.parametrize("args,expected", [
    ('1, "Real segmented (default)", undefined', "1 conduit matches. Coverage: Real segmented. Region: All regions."),
    ('0, "All", null', "0 conduits match. Coverage: All. Region: All regions."),
    ('1914, "Inventory only", "Central"', "1,914 conduits match. Coverage: Inventory only. Region: Central."),
    ('2, "All", ""', "2 conduits match. Coverage: All. Region: All regions."),
])
def test_result_message_known_answers(args, expected):
    assert _node_ts(STATUS_TS, "M.conduitResultMessage(" + args + ")") == expected


def test_route_uses_status_module_and_no_inline_copy():
    src = _read(ROUTE)
    assert 'from "@/lib/conduits-status"' in src
    assert "conduitResultMessage(conduits.length, FILTER_LABELS[coverage], region)" in src
    assert "all regions" not in src  # lowercase fallback removed (item 3)
    assert '<option value="">{ALL_REGIONS_LABEL}</option>' in src
    assert '"Loading conduits' not in src and '"Conduits failed' not in src


# ---------- (1) loading announced before navigate on both filters ----------

@pytest.mark.parametrize("select_id", ["coverage-filter", "region-filter"])
def test_filter_change_announces_loading_before_navigate(select_id):
    block = _select_block(_page_src(), select_id)
    m = re.search(r"onChange=\{\(e\)\s*=>\s*\{(.*?)\}\}\s*>", block, re.S)
    assert m, "onChange must be a block body"
    body = m.group(1)
    assert "announceLoading();" in body and "navigate(" in body
    assert body.index("announceLoading();") < body.index("navigate(")


def test_page_setters_map_to_constants():
    page = _page_src()
    assert "const announceLoading = () => setResultMessage(CONDUITS_LOADING_MSG);" in page
    assert "const announceFailure = () => setResultMessage(CONDUITS_FAILED_MSG);" in page


# ---------- (1) error + retry + filter-change wiring on the Conduits boundary ----------

def test_conduits_boundary_wires_error_retry_and_reset_keys():
    page = _page_src()
    m = re.search(r'<Boundary\s+label="Conduits"(.*?)>\s*<ConduitListAndMap', page, re.S)
    assert m, "Conduits boundary not found"
    attrs = m.group(1)
    assert "onError={announceFailure}" in attrs
    assert "onRetry={announceLoading}" in attrs
    assert "resetKeys={[coverage, region]}" in attrs
    # The legend boundary is unchanged: its failure must not overwrite the conduit count.
    assert re.search(r'<Boundary label="Coverage legend">', page)


def test_boundary_forwards_props_to_error_boundary():
    src = _read(ROUTE)
    b = src[src.index("function Boundary("):src.index("function ConduitCoveragePage")]
    assert "resetKeys={resetKeys}" in b
    assert re.search(r"onError=\{onError \? \(\) => onError\(\) : undefined\}", b)
    reset = re.search(r"onReset=\{\(\) => \{(.*?)\}\}", b, re.S)
    assert reset and "reset();" in reset.group(1) and "onRetry?.();" in reset.group(1)
    assert reset.group(1).index("reset();") < reset.group(1).index("onRetry?.();")


def test_status_region_stays_persistent_and_outside_boundary():
    page = _page_src()
    status = re.search(r'<p className="text-caption filter-result-count" role="status" aria-live="polite" '
                       r'aria-atomic="true">', page)
    assert status
    assert status.start() < page.index('<Boundary\n          label="Conduits"')


# ---------- (2) mobile corridor labels ----------

def _media_blocks(css, query):
    out = []
    pat = re.compile(r"@media\s*" + re.escape(query) + r"\s*\{")
    for m in pat.finditer(css):
        depth, j = 1, m.end()
        while depth:
            depth += {"{": 1, "}": -1}.get(css[j], 0)
            j += 1
        out.append(css[m.end():j - 1])
    return out


def test_corridor_count_hidden_at_480_only():
    css = re.sub(r"/\*.*?\*/", "", _read(CSS_PATH_dw095), flags=re.S)
    blocks = _media_blocks(css, "(max-width: 480px)")
    assert any(re.search(r"\.corridor-count\s*\{\s*display:\s*none;?\s*\}", b) for b in blocks)
    base = re.search(r"(?m)^\.corridor-count\s*\{([^}]*)\}", css).group(1)
    assert "display" not in base  # labels stay at >=481px
    # The caption that carries the same information is never hidden.
    assert not re.search(r"\.corridor-summary[^{]*\{[^}]*display:\s*none", css)


def test_corridor_hide_cross_check_tinycss2():
    tinycss2 = pytest.importorskip("tinycss2")
    rules = tinycss2.parse_stylesheet(_read(CSS_PATH_dw095), skip_comments=True, skip_whitespace=True)
    hit = False
    for r in rules:
        if r.type == "at-rule" and r.lower_at_keyword == "media" and \
                tinycss2.serialize(r.prelude).strip() == "(max-width: 480px)":
            for q in tinycss2.parse_rule_list(r.content, skip_comments=True, skip_whitespace=True):
                if q.type == "qualified-rule" and tinycss2.serialize(q.prelude).strip() == ".corridor-count":
                    decls = tinycss2.parse_declaration_list(q.content, skip_comments=True, skip_whitespace=True)
                    hit |= any(d.type == "declaration" and d.lower_name == "display"
                               and tinycss2.serialize(d.value).strip() == "none" for d in decls)
    assert hit


def test_brand_no_legacy_name():
    for p in (ROUTE, STATUS_TS, __file__):
        assert "lu" + "men" not in _read(p).lower()



# ======================================================================
# Section: test_conduits_dw128.py
# ======================================================================
"""BUG-DW-128: /conduits status-region polish (binding, @designer S76).

(a) conduitResultMessage(1, ...) uses subject-verb agreement: '1 conduit matches.'
(b) The persistent page status region is the single announcer for the Conduits boundary:
    LoadingRegion announce={false} renders the skeleton without role=status, and Boundary
    announce={false} drops role=alert from the error fallback (visible text + Retry kept).
    The legend boundary and every other LoadingRegion user stay announced.
Static source checks plus Node known-answer evaluation (no npm on serverless).
Project: Lakelink Fiber - Provable Resilience Intelligence
"""

import glob
import json
import os
import re
import shutil
import subprocess
import tempfile

import pytest

ROOT_dw128 = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
UI_dw128 = os.path.join(ROOT_dw128, "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui")
ROUTE_dw128 = os.path.join(UI_dw128, "routes", "conduits.tsx")
STATUS_TS_dw128 = os.path.join(UI_dw128, "lib", "conduits-status.ts")
LOADING = os.path.join(UI_dw128, "components", "ui", "loading-region.tsx")


def _read_dw128(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def _node_ts_dw128(ts_path, expr):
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


def _boundary_src():
    src = _read_dw128(ROUTE_dw128)
    return src[src.index("function Boundary("):src.index("function ConduitCoveragePage")]


def _page_src_dw128():
    src = _read_dw128(ROUTE_dw128)
    return src[src.index("function ConduitCoveragePage"):]


def _loading_fn():
    src = _read_dw128(LOADING)
    return src[src.index("export function LoadingRegion"):src.index("export default LoadingRegion")]


# ---------- (a) copy: subject-verb agreement ----------

@pytest.mark.parametrize("n,expected_prefix", [
    (1, "1 conduit matches."),
    (0, "0 conduits match."),
    (2, "2 conduits match."),
    (1914, "1,914 conduits match."),
])
def test_result_message_subject_verb(n, expected_prefix):
    out = _node_ts_dw128(STATUS_TS_dw128, 'M.conduitResultMessage(' + str(n) + ', "All", null)')
    assert out.startswith(expected_prefix), out
    assert out == expected_prefix + " Coverage: All. Region: All regions."


def test_singular_never_reads_conduit_match():
    out = _node_ts_dw128(STATUS_TS_dw128, 'M.conduitResultMessage(1, "Real segmented (default)", "Central")')
    assert "1 conduit match." not in out
    assert out == "1 conduit matches. Coverage: Real segmented. Region: Central."


# ---------- (b) LoadingRegion announce prop ----------

def test_loading_region_announce_defaults_true():
    fn = _loading_fn()
    assert re.search(r"\{\s*label,\s*className,\s*children,\s*announce = true\s*\}", fn)
    assert "announce?: boolean;" in _read_dw128(LOADING)


def test_loading_region_silent_branch_has_no_status_role():
    fn = _loading_fn()
    m = re.search(r"if \(!announce\) \{\s*return (<div[^;]*?</div>);\s*\}", fn, re.S)
    assert m, "silent branch not found"
    silent = m.group(1)
    assert silent == "<div className={className}>{children}</div>"
    assert "role=" not in silent and "aria-live" not in silent and "sr-only" not in silent
    # The announced branch comes after the silent early return and still carries role=status.
    announced = fn[m.end():]
    assert '<div role="status" aria-live="polite" aria-atomic="true" className={className}>' in announced
    assert '<span className="sr-only">{announcement}</span>' in announced


def test_loading_region_effect_skips_timer_when_silent():
    fn = _loading_fn()
    eff = re.search(r"useEffect\(\(\) => \{(.*?)\}, \[label, announce\]\);", fn, re.S)
    assert eff, "effect must depend on [label, announce]"
    body = eff.group(1)
    assert body.lstrip().startswith("if (!announce) return;")
    # Hooks stay unconditional: useState/useEffect come before the early return.
    assert fn.index("useEffect(") < fn.index("if (!announce) {")
    assert fn.index("useState(") < fn.index("if (!announce) {")


def test_other_loading_region_users_unchanged():
    users = []
    for p in glob.glob(os.path.join(UI_dw128, "**", "*.tsx"), recursive=True):
        if os.path.abspath(p) in (os.path.abspath(LOADING), os.path.abspath(ROUTE_dw128)):
            continue
        src = _read_dw128(p)
        for tag in re.findall(r"<LoadingRegion\b[^>]*>", src):
            users.append((p, tag))
    assert len(users) >= 9, users
    for p, tag in users:
        assert "announce" not in tag, (p, tag)


# ---------- (b) Boundary announce prop ----------

def test_boundary_announce_defaults_true_and_gates_roles():
    b = _boundary_src()
    assert "announce = true," in b
    assert "announce?: boolean;" in b
    assert '<div className="data-table error-fallback" role={announce ? "alert" : undefined}>' in b
    assert 'role="alert"' not in b
    assert "<LoadingRegion label={`Loading ${label.toLowerCase()}`} announce={announce}>" in b


def test_error_fallback_keeps_visible_text_and_retry():
    b = _boundary_src()
    # BUG-DW-178: fallback moved to <RetryBoundary fallback={(retryButton) => ...}>; the Retry
    # button is the shared one in components/ui/retry-boundary.tsx.
    fb = re.search(r"fallback=\{\(retryButton\) => \((.*?</div>)\s*\)\}", b, re.S)
    assert fb
    body = fb.group(1)
    assert "<p>Failed to load {label.toLowerCase()}</p>" in body
    assert "{retryButton}" in body, "Retry button missing"
    shared = _read_dw128(os.path.join(UI_dw128, "components", "ui", "retry-boundary.tsx"))
    assert re.search(r"<RetryButton[^>]*onRetry=\{resetErrorBoundary\}", shared)
    btn = re.search(r"<button(.*?)>\s*Retry\s*</button>", shared, re.S)
    assert btn, "Retry button missing"
    # Retry stays a real focusable button, independent of announce.
    assert "onRetry();" in btn.group(1)
    assert "announce" not in btn.group(1) and "disabled" not in btn.group(1) and "tabIndex" not in btn.group(1)


def test_only_conduits_boundary_is_silent():
    page = _page_src_dw128()
    m = re.search(r'<Boundary\s+label="Conduits"(.*?)>\s*<ConduitListAndMap', page, re.S)
    assert m and "announce={false}" in m.group(1)
    # Legend boundary keeps the default (announced) behaviour.
    assert '<Boundary label="Coverage legend">' in page
    assert page.count("announce={false}") == 1


def test_single_announcer_model_per_state():
    """Model the live regions present in each Conduits state; exactly one announcer each."""
    page = _page_src_dw128()
    b = _boundary_src()
    persistent = 1 if re.search(r'filter-result-count" role="status"', page) else 0
    silent = "announce={false}" in re.search(r'<Boundary\s+label="Conduits"(.*?)>', page, re.S).group(1)
    # Loading: persistent status + LoadingRegion status iff announce.
    loading_regions = persistent + (0 if silent else 1)
    # Error: persistent status + fallback alert iff announce.
    alert_gated = 'role={announce ? "alert" : undefined}' in b
    error_regions = persistent + (0 if (silent and alert_gated) else 1)
    assert loading_regions == 1
    assert error_regions == 1
    # And the page setters still produce the loading / failure messages.
    assert "onError={announceFailure}" in page and "onRetry={announceLoading}" in page


def test_brand_no_legacy_name_dw128():
    legacy = "lum" + "en"
    for p in (ROUTE_dw128, STATUS_TS_dw128, LOADING):
        assert legacy not in _read_dw128(p).lower(), p



# ======================================================================
# Section: test_conduits_number_format_dw179.py
# ======================================================================
"""BUG-DW-179: /conduits number-format consistency (binding, @designer S131).

(a) Length/Segmented km cells always show one decimal (372 -> "372.0", 1791.176 -> "1,791.2").
(b) Every number on the route uses en-US (no bare toLocaleString()).
(c) "conduit(s)" copy replaced by noCoordsMessage(n) with subject-verb agreement + grouping.
(d) Map <title> km is formatted with fmtKm.
Static source checks plus Node known-answer evaluation (no npm on serverless).
Project: Lakelink Fiber - Provable Resilience Intelligence
"""

import json
import os
import re
import shutil
import subprocess
import tempfile

import pytest

ROOT_dw179 = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
UI_dw179 = os.path.join(ROOT_dw179, "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui")
ROUTE_dw179 = os.path.join(UI_dw179, "routes", "conduits.tsx")
STATUS_TS_dw179 = os.path.join(UI_dw179, "lib", "conduits-status.ts")


def _read_dw179(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def _node_ts_dw179(ts_path, expr):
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


# ---------- known-answer: fmtKm / fmtCount / noCoordsMessage ----------

@pytest.mark.parametrize("n,expected", [
    (0, "0.0"),
    (1, "1.0"),
    (372, "372.0"),
    (1791.2, "1,791.2"),
    (1791.176, "1,791.2"),
    (1914, "1,914.0"),
])
def test_fmt_km_one_decimal(n, expected):
    assert _node_ts_dw179(STATUS_TS_dw179, "M.fmtKm(" + str(n) + ")") == expected


@pytest.mark.parametrize("n,expected", [(0, "0"), (1, "1"), (372, "372"), (1914, "1,914"), (10801, "10,801")])
def test_fmt_count_grouped(n, expected):
    assert _node_ts_dw179(STATUS_TS_dw179, "M.fmtCount(" + str(n) + ")") == expected


@pytest.mark.parametrize("n,expected", [
    (1, "1 conduit has no site coordinates and is listed in the table only."),
    (0, "0 conduits have no site coordinates and are listed in the table only."),
    (2, "2 conduits have no site coordinates and are listed in the table only."),
    (1914, "1,914 conduits have no site coordinates and are listed in the table only."),
])
def test_no_coords_message(n, expected):
    assert _node_ts_dw179(STATUS_TS_dw179, "M.noCoordsMessage(" + str(n) + ")") == expected


def test_result_message_still_grouped():
    out = _node_ts_dw179(STATUS_TS_dw179, 'M.conduitResultMessage(1914, "All", null)')
    assert out == "1,914 conduits match. Coverage: All. Region: All regions."


# ---------- static: route source ----------

def test_no_bare_to_locale_string_in_route():
    assert _read_dw179(ROUTE_dw179).count("toLocaleString()") == 0


def test_no_conduit_s_copy_in_route():
    assert "conduit(s)" not in _read_dw179(ROUTE_dw179)


def test_km_cells_use_fmt_km():
    src = _read_dw179(ROUTE_dw179)
    assert '<td className="mono num">{fmtKm(c.length_km)}</td>' in src
    assert '<td className="mono num">{fmtKm(c.segmented_km)}</td>' in src


def test_map_title_uses_fmt_km():
    src = _read_dw179(ROUTE_dw179)
    assert "${fmtKm(c.length_km)} km" in src
    assert "${c.length_km} km" not in src


def test_legend_km_rounded_and_grouped():
    assert "fmtCount(Math.round(c.length_km))" in _read_dw179(ROUTE_dw179)


def test_no_coords_message_used():
    assert "noCoordsMessage(conduits.length - drawable.length)" in _read_dw179(ROUTE_dw179)


def test_coverage_pct_two_decimals():
    # BUG-DW-188 superseded toFixed(2) with fmtPct (same 2-decimal output, en-US); see test_conduits_pct_format_dw188.py
    assert "{fmtPct(c.coverage_pct)}</td>" in _read_dw179(ROUTE_dw179)


def test_helpers_are_en_us():
    ts = _read_dw179(STATUS_TS_dw179)
    assert re.search(r"function fmtCount\(n: number\): string \{\s*return n\.toLocaleString\(\"en-US\"\);", ts)
    assert 'minimumFractionDigits: 1, maximumFractionDigits: 1' in ts
    assert "Lu" "men" not in ts and "Lu" "men" not in _read_dw179(ROUTE_dw179)



# ======================================================================
# Section: test_conduits_pct_format_dw188.py
# ======================================================================
"""BUG-DW-188: /conduits coverage % formatted with 2 decimals everywhere (binding, @designer S137).

The map <title> used the raw double (`${c.coverage_pct}% segmented` -> "100% segmented") while the
table cell showed "100.00". Both now use fmtPct(n) from lib/conduits-status.ts.
Static source checks plus Node known-answer evaluation (no npm on serverless).
Project: Lakelink Fiber - Provable Resilience Intelligence
"""

import json
import os
import shutil
import subprocess
import tempfile

import pytest

ROOT_dw188 = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
UI_dw188 = os.path.join(ROOT_dw188, "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui")
ROUTE_dw188 = os.path.join(UI_dw188, "routes", "conduits.tsx")
STATUS_TS_dw188 = os.path.join(UI_dw188, "lib", "conduits-status.ts")


def _read_dw188(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def _node_ts_dw188(ts_path, expr):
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


@pytest.mark.parametrize("n,expected", [
    (100, "100.00"),
    (37.254, "37.25"),
    (37.2549019607843, "37.25"),
    (0, "0.00"),
    (99.995, "100.00"),
    (5.5, "5.50"),
])
def test_fmt_pct_two_decimals(n, expected):
    assert _node_ts_dw188(STATUS_TS_dw188, "M.fmtPct(" + str(n) + ")") == expected


def test_fmt_pct_is_en_us():
    ts = _read_dw188(STATUS_TS_dw188)
    assert "export function fmtPct(n: number): string" in ts
    assert 'toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })' in ts


def test_route_imports_fmt_pct():
    src = _read_dw188(ROUTE_dw188)
    assert "  fmtPct,\n" in src


def test_map_title_uses_fmt_pct():
    src = _read_dw188(ROUTE_dw188)
    assert "${c.coverage_pct}" not in src
    assert "${fmtPct(c.coverage_pct)}% segmented" in src


def test_table_cell_uses_fmt_pct():
    src = _read_dw188(ROUTE_dw188)
    assert "{fmtPct(c.coverage_pct)}</td>" in src
    assert "coverage_pct.toFixed(" not in src


def test_branding():
    assert "Lu" "men" not in _read_dw188(ROUTE_dw188) and "Lu" "men" not in _read_dw188(STATUS_TS_dw188)
