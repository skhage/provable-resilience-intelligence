"""Consolidated tests: provisional (P379). Merged from 4 modules: test_provisional_badge.py, test_provisional_dw123.py, test_provisional_dw124.py, test_provisional_objects_qa100.py."""


# ======================================================================
# Section: test_provisional_badge.py
# ======================================================================
"""Tests for P68-APP-PROVISIONAL-BADGE (V4-KPI-COPY-SPEC S7).

S7.7 acceptance checks:
1. Flag off or no KEPT_V3_PROVISIONAL rows: no PROVISIONAL text, UI identical.
2. Partial mode: PROVISIONAL on exactly the S7.2 surfaces. Never both INTERIM+PROVISIONAL.
3. aria-label, tooltip and page note match S7.3/S7.4 byte for byte.
4. No hard-coded KPI numbers.
5. grep lumen over ui/ returns 0; no banned words in new copy.
6. At 320px the badge wraps and the page note wraps without truncating.
"""
import json
import os
import re
import subprocess
import sys

BASE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "apps", "resilience-scorecard", "src", "resilience_scorecard",
)
UI_DIR = os.path.join(BASE, "ui")
PROVISIONAL_TS = os.path.join(UI_DIR, "lib", "provisional-disclosure.ts")


def _scan_dir(directory, pattern):
    hits = []
    rx = re.compile(pattern, re.IGNORECASE)
    for root, _dirs, files in os.walk(directory):
        for fname in files:
            fpath = os.path.join(root, fname)
            try:
                text = open(fpath, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            for i, line in enumerate(text.splitlines(), 1):
                if rx.search(line):
                    hits.append((fpath, i, line.strip()))
    return hits


def _load_provisional_module():
    text = open(PROVISIONAL_TS).read()
    text = re.sub(r"^import .+?;$", "", text, flags=re.MULTILINE)
    text = re.sub(r"^export type .+?;$", "", text, flags=re.MULTILINE)
    text = text.replace("export ", "")
    text = re.sub(r":\s*Record<[^>]+>", "", text)
    text = re.sub(r":\s*BadgeVariant\s*\|\s*null", "", text)
    text = re.sub(r":\s*boolean", "", text)
    text = re.sub(r":\s*string\[\]", "", text)
    text = re.sub(r":\s*string", "", text)
    text = re.sub(r":\s*unknown", "", text)
    text = re.sub(r':\s*"[^"]+"\s*\|\s*"[^"]+"', "", text)
    return text


def _node_eval(js_code):
    result = subprocess.run(["node", "-e", js_code], capture_output=True, text=True, timeout=10)
    if result.returncode != 0:
        raise RuntimeError("Node error: " + result.stderr)
    return result.stdout.strip()


def test_no_lumen_in_ui():
    hits = _scan_dir(UI_DIR, r"\blumen\b")
    assert hits == [], "'lumen' found in ui/: " + str(hits)


def test_no_banned_words_in_provisional_copy():
    text = open(PROVISIONAL_TS).read()
    banned = re.findall(r"\b(worse|declined|dropped|deteriorated|regression)\b", text, re.IGNORECASE)
    assert banned == [], "Banned word(s): " + str(banned)


def test_provisional_copy_verbatim():
    mod = _load_provisional_module()
    js = mod + '\nconsole.log(JSON.stringify({label:PROVISIONAL_LABEL,aria:PROVISIONAL_ARIA,tooltip:PROVISIONAL_TOOLTIP,info:PROVISIONAL_INFO_LABEL,note:PROVISIONAL_PAGE_NOTE,legend:PROVISIONAL_HAZARD_LEGEND}));'
    d = json.loads(_node_eval(js))
    assert d["label"] == "Provisional"
    assert d["aria"] == "Provisional figure, v3 hazard model, update pending"
    assert d["tooltip"] == (
        "Hazard exposure, risk bands and resilience scores still use the v3 hazard model. "
        "Network topology and conduits already show the v4 build. "
        "These figures will be updated after the v4 hazard re-derive passes QA."
    )
    assert d["info"] == "About provisional figures"
    assert d["note"] == (
        "Provisional: hazard exposure on this page uses the v3 hazard model. "
        "Topology and conduits use the v4 build."
    )
    assert d["legend"] == "Hazard overlay: provisional (v3 hazard model)"


def test_badge_variant_flag_off():
    mod = _load_provisional_module()
    js = mod + '\nconst s=["scorecard_header","service_table","hazards_page","actions_page","topology_hazard_legend"];const o=["resilience_score_snapshot","proactive_action"];console.log(JSON.stringify(s.map(x=>badgeVariant(false,"INTERIM",o,x))));'
    assert json.loads(_node_eval(js)) == [None, None, None, None, None]


def test_badge_variant_no_provisional_objects():
    mod = _load_provisional_module()
    js = mod + '\nconsole.log(JSON.stringify([badgeVariant(true,"INTERIM",[],"scorecard_header"),badgeVariant(true,"INTERIM",[],"hazards_page"),badgeVariant(true,"FINAL",[],"scorecard_header")]));'
    d = json.loads(_node_eval(js))
    assert d[0] == "interim"
    assert d[1] == "interim"
    assert d[2] is None


def test_badge_variant_partial_mode():
    mod = _load_provisional_module()
    js = mod + '\nconst o=["resilience_score_snapshot","hazard_span_intersection","hazard_span_proximity","proactive_action"];console.log(JSON.stringify({h:badgeVariant(true,"INTERIM",o,"scorecard_header"),t:badgeVariant(true,"INTERIM",o,"service_table"),hz:badgeVariant(true,"INTERIM",o,"hazards_page"),a:badgeVariant(true,"INTERIM",o,"actions_page"),tl:badgeVariant(true,"INTERIM",o,"topology_hazard_legend")}));'
    d = json.loads(_node_eval(js))
    assert d["h"] == "provisional"
    assert d["t"] == "provisional"
    assert d["hz"] == "provisional"
    assert d["a"] == "provisional"
    assert d["tl"] == "provisional"


def test_is_provisional_surface_mapping():
    mod = _load_provisional_module()
    js = mod + '\nconsole.log(JSON.stringify({hs:isProvisional("scorecard_header",["resilience_score_snapshot"]),hh:isProvisional("scorecard_header",["hazard_span_proximity"]),ts:isProvisional("service_table",["resilience_score_snapshot"]),hz:isProvisional("hazards_page",["hazard_span_proximity"]),aa:isProvisional("actions_page",["proactive_action"]),tl:isProvisional("topology_hazard_legend",["hazard_span_proximity"]),cx:isProvisional("conduits_page",["resilience_score_snapshot"])}));'
    d = json.loads(_node_eval(js))
    assert d["hs"] is True
    assert d["hh"] is False
    assert d["ts"] is True
    assert d["hz"] is True
    assert d["aa"] is True
    assert d["tl"] is True
    assert d["cx"] is False


def test_show_provisional_page_note():
    mod = _load_provisional_module()
    js = mod + '\nconst o=["hazard_span_proximity","proactive_action"];console.log(JSON.stringify({ho:showProvisionalPageNote(true,o,"hazards_page"),ao:showProvisionalPageNote(true,o,"actions_page"),hf:showProvisionalPageNote(false,o,"hazards_page"),he:showProvisionalPageNote(true,[],"hazards_page")}));'
    d = json.loads(_node_eval(js))
    assert d["ho"] is True
    assert d["ao"] is True
    assert d["hf"] is False
    assert d["he"] is False


def test_show_provisional_hazard_legend():
    mod = _load_provisional_module()
    js = mod + '\nconsole.log(JSON.stringify({y:showProvisionalHazardLegend(true,["hazard_span_intersection"]),n:showProvisionalHazardLegend(true,["resilience_score_snapshot"]),o:showProvisionalHazardLegend(false,["hazard_span_intersection"])}));'
    d = json.loads(_node_eval(js))
    assert d["y"] is True
    assert d["n"] is False
    assert d["o"] is False


def test_provisional_page_note_css_wrap():
    css_path = os.path.join(UI_DIR, "styles", "lakelink-theme.css")
    css = open(css_path).read()
    m = re.search(r"\.provisional-page-note\s*\{([^}]+)\}", css)
    assert m, ".provisional-page-note not found in CSS"
    block = m.group(1)
    assert "white-space" in block and "normal" in block
    assert "word-wrap" in block or "overflow-wrap" in block
    assert "14px" in block


def test_interim_badge_wrap_rule():
    css_path = os.path.join(UI_DIR, "styles", "lakelink-theme.css")
    css = open(css_path).read()
    m = re.search(r"\.kpi-label-row--interim\s*\{([^}]+)\}", css)
    assert m, ".kpi-label-row--interim not found"
    assert "flex-wrap" in m.group(1) and "wrap" in m.group(1)


def test_no_hardcoded_numbers_in_provisional():
    text = open(PROVISIONAL_TS).read()
    for n in ["61.5", "848", "2932", "2,932", "48.4"]:
        assert n not in text, "Hard-coded " + n + " in provisional-disclosure.ts"


def test_never_both_badges():
    mod = _load_provisional_module()
    js = mod + '\nconsole.log(JSON.stringify(["scorecard_header","service_table"].map(s=>badgeVariant(true,"INTERIM",["resilience_score_snapshot"],s)).every(r=>r==="provisional")));'
    assert _node_eval(js) == "true"


def test_interim_badge_has_variant_prop():
    path = os.path.join(UI_DIR, "components", "ui", "interim-badge.tsx")
    text = open(path).read()
    assert "variant" in text
    assert "provisional" in text.lower()
    assert "COPY[variant]" in text


def test_cutover_manifest_model():
    sys.path.insert(0, os.path.join(BASE, ".."))
    try:
        from resilience_scorecard.backend.models import CutoverManifestOut
        m = CutoverManifestOut()
        assert m.cutover_mode is None
        assert m.provisional_objects == []
        m2 = CutoverManifestOut(cutover_mode="PARTIAL", provisional_objects=["resilience_score_snapshot"])
        assert m2.cutover_mode == "PARTIAL"
        assert m2.provisional_objects == ["resilience_score_snapshot"]
    finally:
        sys.path.pop(0)



# ======================================================================
# Section: test_provisional_dw123.py
# ======================================================================
"""BUG-DW-123: High Risk KPI formatting under the v4 flag + PROVISIONAL copy from constants.

(1) V4-KPI-COPY-SPEC S7.7 #4: with PRI_V4_KPIS on, the High Risk card value and aria-label
    use formatKpiCount (2932 -> '2,932'), the same as Critical. Flag off keeps the raw v3 value.
(2) Route files must not hard-code the S7.4 page note or the S7.2 legend line. They render
    the constants from ui/lib/provisional-disclosure.ts, and the rendered text stays
    byte-identical to the spec.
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
LIB = os.path.join(UI, "lib")
PROV_TS = os.path.join(LIB, "provisional-disclosure.ts")
FMT_TS = os.path.join(LIB, "v4-delta-format.ts")
HEADER = os.path.join(UI, "components", "dashboard", "scorecard-header.tsx")
ROUTES = {n: os.path.join(UI, "routes", n + ".tsx") for n in ("actions", "hazards", "topology")}

SPEC_NOTE = ("Provisional: hazard exposure on this page uses the v3 hazard model. "
             "Topology and conduits use the v4 build.")
SPEC_LEGEND = "Hazard overlay: provisional (v3 hazard model)"
# Distinctive fragments of the copy; none may appear as literals outside lib/.
COPY_FRAGMENTS = ("hazard exposure on this page", "use the v4 build", "Hazard overlay: provisional")


def _read(p):
    return open(p, encoding="utf-8").read()


def _strip_comments(src):
    src = re.sub(r"\{/\*.*?\*/\}", "", src, flags=re.S)
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return re.sub(r"(?m)^\s*//.*$", "", src)


def _node_ts(ts_path, expr):
    """Evaluate expr against a .ts module using node type stripping (skip if unsupported)."""
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    d = tempfile.mkdtemp()
    mod = os.path.join(d, "m.ts")
    shutil.copy(ts_path, mod)
    main = os.path.join(d, "main.ts")
    with open(main, "w") as f:
        f.write("import * as M from './m.ts';\nconsole.log(JSON.stringify(" + expr + "));\n")
    r = subprocess.run([node, "--experimental-strip-types", "--no-warnings", main],
                       capture_output=True, text=True, timeout=20)
    if r.returncode != 0 and "strip-types" in r.stderr:
        pytest.skip("node lacks --experimental-strip-types")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip())


# ---------- (2) copy from constants ----------

def test_note_constants_reassemble_spec_byte_for_byte():
    d = _node_ts(PROV_TS, "{lead:M.PROVISIONAL_NOTE_LEAD, body:M.PROVISIONAL_NOTE_BODY, "
                          "note:M.PROVISIONAL_PAGE_NOTE, legend:M.PROVISIONAL_HAZARD_LEGEND}")
    assert d["lead"] == "Provisional:"
    assert d["body"].startswith(" ") and not d["body"].startswith("  ")
    assert d["lead"] + d["body"] == SPEC_NOTE
    assert d["note"] == SPEC_NOTE
    assert d["legend"] == SPEC_LEGEND


@pytest.mark.parametrize("name", ["actions", "hazards"])
def test_page_note_renders_lead_and_body_constants(name):
    src = _read(ROUTES[name])
    assert src.count("<strong>{PROVISIONAL_NOTE_LEAD}</strong>{PROVISIONAL_NOTE_BODY}") == 1
    assert "<strong>Provisional:</strong>" not in src


def test_topology_legend_uses_constant():
    src = _read(ROUTES["topology"])
    assert '<p className="legend-coverage-note">{PROVISIONAL_HAZARD_LEGEND}</p>' in src


def test_no_inline_provisional_copy_outside_lib():
    hits = []
    for root, _dirs, files in os.walk(UI):
        if os.path.abspath(root).startswith(os.path.abspath(LIB)) or "node_modules" in root:
            continue
        for fn in files:
            if not fn.endswith((".tsx", ".ts")):
                continue
            p = os.path.join(root, fn)
            code = _strip_comments(_read(p))
            for frag in COPY_FRAGMENTS:
                if frag.lower() in code.lower():
                    hits.append((os.path.relpath(p, UI), frag))
    assert hits == [], hits


@pytest.mark.parametrize("name", ["actions", "hazards", "topology"])
def test_every_imported_provisional_name_is_used(name):
    src = _read(ROUTES[name])
    m = re.search(r'import\s*\{([^}]*)\}\s*from\s*"@/lib/provisional-disclosure";', src)
    assert m, "provisional-disclosure import missing"
    names = [n.strip().replace("type ", "") for n in m.group(1).split(",") if n.strip()]
    body = src[m.end():]
    unused = [n for n in names if not re.search(r"\b" + re.escape(n) + r"\b", body)]
    assert unused == [], f"unused imports in {name}.tsx: {unused}"


# ---------- (1) High Risk formatting ----------

def test_format_kpi_count_known_answers():
    d = _node_ts(FMT_TS, "[M.formatKpiCount(2932), M.formatKpiCount(0), M.formatKpiCount(999), "
                         "M.formatKpiCount(1000), M.formatKpiCount(12345)]")
    assert d == ["2,932", "0", "999", "1,000", "12,345"]


# P363 (V4-KPI-COPY-SPEC §8.1): the 'high' card is now the governed At Risk card.
def test_high_risk_formatted_like_critical_under_flag():
    src = _read(HEADER)
    assert "const atRisk = v4Kpis ? formatKpiCount(summary.at_risk_count) : summary.at_risk_count;" in src
    assert 'aria-label={riskCardAria("at_risk", atRisk, cuts)}' in src
    assert '<div className="kpi-value">{atRisk}</div>' in src
    # The raw value must not render anywhere else in the header.
    code = _strip_comments(src)
    assert code.count("summary.at_risk_count") == 2, "only the atRisk ternary may read the raw count"


def test_high_risk_card_aria_and_value_agree():
    src = _read(HEADER)
    i = src.index('className="kpi-card high"')
    card = src[i:src.index('className="kpi-card warning"', i)]
    assert ", atRisk, cuts)" in card and "{atRisk}</div>" in card
    assert "summary.at_risk_count" not in card



# ======================================================================
# Section: test_provisional_dw124.py
# ======================================================================
"""BUG-DW-124: the scorecard_header PROVISIONAL sources must be exactly the objects the header cards read.

V4-KPI-COPY-SPEC §7.1 (status per object, so each surface clears independently), §7.2 (header source =
resilience_score_snapshot) and §7.3 Removal (the badge goes away once its object is promoted).
These checks run the real provisional-disclosure.ts module in Node using --experimental-strip-types.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

import pytest

ROOT_dw124 = pathlib.Path(__file__).resolve().parents[1]
APP_SRC = ROOT_dw124 / "apps" / "resilience-scorecard" / "src"
PKG = APP_SRC / "resilience_scorecard"
PROV_TS_dw124 = PKG / "ui" / "lib" / "provisional-disclosure.ts"
CATALOG_SQL = PKG / "backend" / "services" / "catalog_sql.py"
sys.path.insert(0, str(APP_SRC))

from resilience_scorecard.backend import provisional_objects as po  # noqa: E402

DEFAULT = list(po.DEFAULT_PROVISIONAL_OBJECTS)
RSS = "resilience_score_snapshot"


def _node_ts_dw124(expr):
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    d = tempfile.mkdtemp()
    shutil.copy(PROV_TS_dw124, os.path.join(d, "m.ts"))
    main = os.path.join(d, "main.ts")
    with open(main, "w") as f:
        f.write("import * as M from './m.ts';\nconsole.log(JSON.stringify(" + expr + "));\n")
    r = subprocess.run([node, "--experimental-strip-types", "--no-warnings", main],
                       capture_output=True, text=True, timeout=20)
    if r.returncode != 0 and "strip-types" in r.stderr:
        pytest.skip("node lacks --experimental-strip-types")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip())


def _variants(objs, report_status="INTERIM"):
    o = json.dumps(objs)
    rs = json.dumps(report_status)
    return _node_ts_dw124(
        "{header: M.badgeVariant(true, " + rs + ", " + o + ", 'scorecard_header'), "
        "table: M.badgeVariant(true, " + rs + ", " + o + ", 'service_table')}"
    )


# ---------------------------------------------------------------- designer's mandated cases

def test_rss_promoted_mvs_kept_header_not_provisional():
    v = _variants(["revenue_at_risk", "diversity_coverage"])
    assert v["header"] != "provisional"
    assert v == {"header": "interim", "table": "interim"}


def test_only_rss_kept_header_equals_table_provisional():
    v = _variants([RSS])
    assert v["header"] == v["table"] == "provisional"


def test_only_diversity_coverage_kept_no_header_badge_change():
    v = _variants(["diversity_coverage"])
    assert v["header"] == "interim"


def test_partial_today_default_list_still_provisional_everywhere():
    # With the 10-object default list, every header surface still reads PROVISIONAL (no regression).
    assert RSS in DEFAULT
    assert _variants(DEFAULT) == {"header": "provisional", "table": "provisional"}


def test_v41_staged_promotion_header_and_table_agree_for_every_subset_of_one():
    # Drop each object from the default list one at a time. The header and the table read the
    # same rss scores, so their badge must never differ (this was the visible DW-124 symptom).
    expr = ("(" + json.dumps(DEFAULT) + ").map(x => { const o = (" + json.dumps(DEFAULT) +
            ").filter(y => y !== x); return [x, M.badgeVariant(true,'INTERIM',o,'scorecard_header'), "
            "M.badgeVariant(true,'INTERIM',o,'service_table')]; })")
    for name, header, table in _node_ts_dw124(expr):
        assert header == table, (name, header, table)


def test_flag_off_unchanged():
    assert _node_ts_dw124("M.badgeVariant(false, 'INTERIM', [" + json.dumps(RSS) + "], 'scorecard_header')") is None


# ---------------------------------------------------------------- mapping is data-derived, not asserted

def _sources_from_text():
    text = PROV_TS_dw124.read_text()
    block = re.search(r"const SURFACE_SOURCES[^=]*=\s*\{(.*?)\n\};", text, re.S).group(1)
    block = re.sub(r"^\s*//.*$", "", block, flags=re.M)
    return {k: re.findall(r'"([a-z0-9_]+)"', v) for k, v in re.findall(r"(\w+):\s*\[([^\]]*)\]", block)}


def _summary_sql_tables():
    src = CATALOG_SQL.read_text()
    sql = re.search(r'^_SUMMARY_SQL\s*=\s*"""(.*?)"""', src, re.S | re.M).group(1)
    return set(re.findall(r"\b(?:FROM|JOIN)\s+(?:[\w]+\.)*([a-z_][a-z0-9_]*)", sql, re.I))


def test_header_sources_equal_summary_sql_tables_that_are_keep_v3():
    # Header sources must be exactly the KEEP_V3 objects that _SUMMARY_SQL reads (§7.2).
    expected = _summary_sql_tables() & set(DEFAULT)
    assert expected == {RSS}  # known answer from the live SQL constant
    assert set(_sources_from_text()["scorecard_header"]) == expected


def test_header_and_service_table_share_source():
    s = _sources_from_text()
    assert s["scorecard_header"] == s["service_table"] == [RSS]


def test_no_ui_surface_lists_an_object_without_a_ui_consumer():
    s = _sources_from_text()
    for surface, objs in s.items():
        assert "diversity_coverage" not in objs, surface
        assert "revenue_at_risk" not in objs, surface


def test_stale_comment_removed():
    text = PROV_TS_dw124.read_text()
    assert "card reads revenue_at_risk" not in text
    assert "BUG-DW-124" in text


def test_backend_ten_object_list_untouched():
    # The designer's fix is UI mapping only; Genie/DEC-42 still labels all 10 objects.
    assert len(DEFAULT) == 10
    assert {"revenue_at_risk", "diversity_coverage"} <= set(DEFAULT)



# ======================================================================
# Section: test_provisional_objects_qa100.py
# ======================================================================
"""BUG-QA-100: the app's PROVISIONAL object list must stay in sync with ops/v4_cutover_runbook PARTIAL_KEEP_V3.

DEC-42: every KEEP_V3 object must carry the PROVISIONAL label in UI copy. DEC-44 adds the FK consumers.
DEFERRED_V4_1 objects are v4-only, so nothing is kept and no label applies.
"""
import json
import os
import pathlib
import re
import sqlite3
import subprocess
import sys
from types import SimpleNamespace

import pytest

ROOT_qa100 = pathlib.Path(__file__).resolve().parents[1]
APP_SRC_qa100 = ROOT_qa100 / "apps" / "resilience-scorecard" / "src"
sys.path.insert(0, str(ROOT_qa100 / "ops"))
sys.path.insert(0, str(APP_SRC_qa100))

import v4_cutover_runbook as rb  # noqa: E402
from resilience_scorecard.backend import provisional_objects as po  # noqa: E402

PROVISIONAL_TS_qa100 = APP_SRC_qa100 / "resilience_scorecard" / "ui" / "lib" / "provisional-disclosure.ts"


# ---------------------------------------------------------------- sync with runbook

def test_candidates_mirror_runbook_partial_keep_v3_exactly():
    assert tuple(po.PARTIAL_KEEP_V3_CANDIDATES) == tuple(rb.PARTIAL_KEEP_V3)


def test_default_equals_keep_v3_minus_deferred():
    expected = set(rb.PARTIAL_KEEP_V3) - set(po.DEFERRED_V4_1_OBJECTS)
    assert set(po.DEFAULT_PROVISIONAL_OBJECTS) == expected
    assert len(po.DEFAULT_PROVISIONAL_OBJECTS) == len(set(po.DEFAULT_PROVISIONAL_OBJECTS)) == 10


def test_deferred_subset_of_candidates():
    assert po.DEFERRED_V4_1_OBJECTS <= set(rb.PARTIAL_KEEP_V3)


def test_qa100_specific_items():
    d = set(po.DEFAULT_PROVISIONAL_OBJECTS)
    for must in ("revenue_at_risk", "diversity_coverage", "optical_anomaly_detection", "span_risk_inference_log"):
        assert must in d, must
    assert "span_hazard_features" not in d


@pytest.mark.parametrize("name", sorted(po.DEFERRED_V4_1_OBJECTS))
def test_deferred_matches_runbook_verdict_for_v4_only_object(name):
    # The runbook's own pure verdict for an object with no live object and not in v3 is DEFERRED_V4_1.
    item = next(i for i in rb.RUNBOOK if i.live == name)
    assert rb.partial_keep_verdict(item, {"live_type": None, "v3_status": "NOT_IN_V3"}) == rb.PARTIAL_DEFERRED_VERDICT


def test_router_default_is_derived_not_hardcoded():
    src = (APP_SRC_qa100 / "resilience_scorecard" / "backend" / "router.py").read_text()
    assert "_DEFAULT_PROVISIONAL_OBJECTS = list(DEFAULT_PROVISIONAL_OBJECTS)" in src
    assert 'hasattr(csql, "get_provisional_objects")' not in src  # dead branch removed


def test_catalog_sql_implements_get_provisional_objects():
    src = (APP_SRC_qa100 / "resilience_scorecard" / "backend" / "services" / "catalog_sql.py").read_text()
    assert "def get_provisional_objects(self)" in src
    assert "_PROVISIONAL_OBJECTS_SQL = PROVISIONAL_OBJECTS_SQL" in src  # discovered by live EXPLAIN contract


# ---------------------------------------------------------------- SQL known answer (SQLite)

def _sqlite_sql():
    sql = po.PROVISIONAL_OBJECTS_SQL
    return sql.replace("information_schema.tables", "ist").replace("current_schema()", "'pri'")


def test_sql_known_answer_sqlite():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE demo_freeze_manifest (manifest_version TEXT, object_name TEXT)")
    db.execute("CREATE TABLE ist (table_schema TEXT, table_name TEXT)")
    v3 = [o for o in po.PARTIAL_KEEP_V3_CANDIDATES if o not in po.DEFERRED_V4_1_OBJECTS]
    rows = [("PRI-DEMO-FREEZE-v3", o) for o in v3]
    rows += [("PRI-DEMO-FREEZE-v3", o) for o in v3[:2]]           # duplicate manifest rows -> deduped
    rows += [("PRI-DEMO-FREEZE-v4-DRAFT", "span_hazard_features")]  # other manifest version ignored
    rows += [("PRI-DEMO-FREEZE-v3", "geographic_site")]            # non-candidate ignored
    db.executemany("INSERT INTO demo_freeze_manifest VALUES (?, ?)", rows)
    live = [o for o in v3 if o != "proactive_action"] + ["geographic_site"]  # proactive_action dropped live
    db.executemany("INSERT INTO ist VALUES ('pri', ?)", [(o,) for o in live])
    db.execute("INSERT INTO ist VALUES ('other_schema', 'proactive_action')")  # wrong schema ignored
    got = [r[0] for r in db.execute(_sqlite_sql()).fetchall()]
    assert got == sorted(set(v3) - {"proactive_action"})


# ---------------------------------------------------------------- service + router behaviour

def _service(rows):
    from resilience_scorecard.backend.services.catalog_sql import CatalogSqlService
    svc = object.__new__(CatalogSqlService)
    svc._execute = lambda sql, row_limit=12000, params=None: rows
    return svc


def test_service_returns_names_and_none_on_failure():
    assert _service([{"object_name": "revenue_at_risk"}, {"object_name": None}]).get_provisional_objects() == ["revenue_at_risk"]
    assert _service(None).get_provisional_objects() is None
    assert _service([]).get_provisional_objects() == []


def _manifest(mode, csql):
    from resilience_scorecard.backend.router import get_cutover_manifest
    return get_cutover_manifest(SimpleNamespace(cutover_mode=mode), csql)


class _Csql:
    def __init__(self, available=True, result=None, exc=None):
        self.is_available, self._r, self._e = available, result, exc

    def get_provisional_objects(self):
        if self._e:
            raise self._e
        return self._r


def test_router_partial_uses_live_list():
    out = _manifest("partial", _Csql(result=["revenue_at_risk", "resilience_score_snapshot"]))
    assert out.cutover_mode == "PARTIAL" and out.provisional_objects == ["revenue_at_risk", "resilience_score_snapshot"]


@pytest.mark.parametrize("csql", [_Csql(available=False), _Csql(result=None), _Csql(result=[]),
                                  _Csql(exc=RuntimeError("boom")), SimpleNamespace()])
def test_router_partial_falls_back_to_default(csql):
    out = _manifest("PARTIAL", csql)
    assert set(out.provisional_objects) == set(po.DEFAULT_PROVISIONAL_OBJECTS)


@pytest.mark.parametrize("mode", ["none", "", None])
def test_router_no_cutover_mode_has_no_provisional(mode):
    assert _manifest(mode, _Csql(result=["revenue_at_risk"])).provisional_objects == []


@pytest.mark.parametrize("mode", ["FULL", "full"])
def test_router_full_lists_only_dec45_fk_consumers(mode):
    """P73 / DEC-PRI-V4-BRIDGE-RETAIN-BOTH-MODES (id 45): FULL mode labels only the 2 kept FK consumers."""
    out = _manifest(mode, _Csql(result=["revenue_at_risk"]))
    assert out.cutover_mode == "FULL"
    assert out.provisional_objects == ["optical_anomaly_detection", "span_risk_inference_log"]


def test_full_mode_provisional_mirrors_runbook():
    assert tuple(po.FULL_MODE_PROVISIONAL_OBJECTS) == tuple(rb.FULL_MODE_PROVISIONAL)
    assert set(po.FULL_MODE_PROVISIONAL_OBJECTS) <= set(po.DEFAULT_PROVISIONAL_OBJECTS)


# ---------------------------------------------------------------- UI surface mapping

def _node_is_provisional(surface, objs):
    text = PROVISIONAL_TS_qa100.read_text()
    m = re.search(r"const SURFACE_SOURCES[^=]*=\s*(\{.*?\n\});", text, re.S)
    body = re.sub(r"^\s*//.*$", "", m.group(1), flags=re.M)
    js = (f"const S={body};const s=S[{json.dumps(surface)}]||[];const o={json.dumps(objs)};"
          "console.log(JSON.stringify(s.some(x=>o.includes(x))));")
    return json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)


@pytest.mark.parametrize("obj,expected", [
    ("resilience_score_snapshot", True),
    # BUG-DW-124: no header card reads these MVs (they stay in the backend list for Genie/DEC-42).
    ("revenue_at_risk", False),
    ("diversity_coverage", False),
])
def test_header_provisional_for_headline_kpi_sources(obj, expected):
    assert _node_is_provisional("scorecard_header", [obj]) is expected


def test_ui_sources_are_all_keep_v3_candidates():
    text = PROVISIONAL_TS_qa100.read_text()
    block = re.search(r"const SURFACE_SOURCES[^=]*=\s*\{(.*?)\n\};", text, re.S).group(1)
    names = set(re.findall(r'"([a-z0-9_]+)"', block))
    assert names <= set(po.DEFAULT_PROVISIONAL_OBJECTS), names - set(po.DEFAULT_PROVISIONAL_OBJECTS)


# ---------------------------------------------------------------- live (opt-in)

@pytest.mark.skipif(not os.environ.get("PRI_CONTRACT_WAREHOUSE_ID"), reason="live warehouse not configured")
def test_live_default_matches_uc():
    from databricks.sdk import WorkspaceClient
    w = WorkspaceClient()
    r = w.statement_execution.execute_statement(
        warehouse_id=os.environ["PRI_CONTRACT_WAREHOUSE_ID"], statement=po.PROVISIONAL_OBJECTS_SQL,
        catalog="cdm_tmforum", schema="provable_resilience_intelligence", wait_timeout="50s")
    got = {row[0] for row in (r.result.data_array or [])}
    assert got == set(po.DEFAULT_PROVISIONAL_OBJECTS)
