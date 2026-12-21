"""Consolidated tests: mrc (P379). Merged from 3 modules: test_mrc_card_dw093.py, test_mrc_format_dw130.py, test_mrc_protected.py."""


# ======================================================================
# Section: test_mrc_card_dw093.py
# ======================================================================
"""BUG-DW-093: v4 MRC Protected card polish.

(1) .info-tooltip stacks above the sticky .app-header (and below .skip-nav).
(2) .info-btn hit area is >=44x44 at <=768px while the visual button stays 24px.
(3) The caption middle dot is aria-hidden; spoken text is
    "<services> services <share>% of MRC" with no run-together words.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "apps" / "resilience-scorecard" / "src" / "resilience_scorecard" / "ui"
CSS = (UI / "styles" / "lakelink-theme.css").read_text()
TSX = (UI / "components" / "actions" / "action-queue-table.tsx").read_text()


def _strip_comments(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def _top_level_rule(css: str, selector: str) -> str:
    """Body of the first top-level (not inside @media) rule for selector."""
    css = _strip_comments(css)
    depth, i, n = 0, 0, len(css)
    start = 0
    while i < n:
        ch = css[i]
        if ch == "{":
            if depth == 0:
                head = css[start:i].strip()
                end = css.index("}", i) if not head.startswith("@") else None
                if not head.startswith("@") and selector in [s.strip() for s in head.split(",")]:
                    return css[i + 1:end]
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                start = i + 1
        elif ch == ";" and depth == 0:
            start = i + 1
        i += 1
    raise AssertionError(f"top-level rule not found: {selector}")


def _media_blocks(css: str, query: str):
    css = _strip_comments(css)
    out = []
    for m in re.finditer(r"@media\s*" + re.escape(query) + r"\s*{", css):
        i, depth = m.end(), 1
        while depth:
            depth += {"{": 1, "}": -1}.get(css[i], 0)
            i += 1
        out.append(css[m.end():i - 1])
    return out


def _prop(body: str, prop: str) -> str:
    m = re.search(r"(?:^|[;{\s])" + re.escape(prop) + r"\s*:\s*([^;]+);", body)
    assert m, f"{prop} missing in {body!r}"
    return m.group(1).strip()


def _px(v: str) -> int:
    m = re.fullmatch(r"(\d+)px", v)
    assert m, v
    return int(m.group(1))


# (1) ---------------------------------------------------------------------
def test_tooltip_stacks_above_sticky_header_below_skip_nav():
    tip = int(_prop(_top_level_rule(CSS, ".info-tooltip"), "z-index"))
    header = int(_prop(_top_level_rule(CSS, ".app-header"), "z-index"))
    skip = int(_prop(_top_level_rule(CSS, ".skip-nav"), "z-index"))
    toast = int(_prop(_top_level_rule(CSS, ".toast-stack"), "z-index"))
    assert header < tip < skip < toast, (header, tip, skip, toast)
    assert tip == 150  # value named in the binding spec


def test_no_kpi_ancestor_creates_a_stacking_context():
    # A z-index on .info-tooltip only beats the header if no KPI ancestor traps it.
    for sel in (".kpi-row", ".kpi-card", ".kpi-label-row", ".info-tip"):
        try:
            body = _top_level_rule(CSS, sel)
        except AssertionError:
            continue
        for p in ("z-index", "transform", "isolation", "filter", "will-change", "contain"):
            assert not re.search(r"(?:^|[;\s])" + p + r"\s*:", body), (sel, p)


# (2) ---------------------------------------------------------------------
def test_info_btn_visual_size_unchanged():
    base = _top_level_rule(CSS, ".info-btn")
    assert _px(_prop(base, "width")) == 24
    assert _px(_prop(base, "height")) == 24


def test_info_btn_mobile_hit_area_44():
    hits = []
    for block in _media_blocks(CSS, "(max-width: 768px)"):
        m = re.search(r"\.info-btn::before\s*{([^}]*)}", block)
        if m:
            hits.append((block, m.group(1)))
    assert len(hits) == 1, "expected exactly one mobile .info-btn::before rule"
    block, before = hits[0]
    assert _px(_prop(before, "width")) >= 44
    assert _px(_prop(before, "height")) >= 44
    assert _prop(before, "position") == "absolute"
    assert _prop(before, "content") in ('""', "''")
    assert _prop(before, "background") == "transparent"
    # the pseudo-element is positioned against the button itself
    m = re.search(r"(?:^|[}\s])\.info-btn\s*{([^}]*)}", block)
    assert m and _prop(m.group(1), "position") == "relative"
    # centred on the 24px button: offset (44-24)/2 = 10px each side
    assert _prop(before, "transform") == "translate(-50%, -50%)"
    assert _prop(before, "top") == "50%" and _prop(before, "left") == "50%"


# (3) ---------------------------------------------------------------------
def _caption_jsx() -> str:
    m = re.search(r'<div className="kpi-caption">(.*?)</div>', TSX, flags=re.S)
    assert m, "kpi-caption not found"
    return m.group(1)


def _spoken(jsx: str, services: str, share: str) -> str:
    s = re.sub(r'<span aria-hidden="true">.*?</span>', "", jsx, flags=re.S)
    s = s.replace('{" "}', " ").replace("{services}", services).replace("{share}", share)
    assert "<" not in s and "{" not in s, s
    # JSX: newline+indent between text is collapsed; same-line spaces are kept
    s = re.sub(r"\s*\n\s*", "", s)
    return re.sub(r" {2,}", " ", s).strip()


def test_caption_separator_is_aria_hidden():
    jsx = _caption_jsx()
    hidden = re.findall(r'<span aria-hidden="true">(.*?)</span>', jsx, flags=re.S)
    assert hidden == ["\u00b7"]
    visible = re.sub(r'<span aria-hidden="true">.*?</span>', "", jsx, flags=re.S)
    assert "\u00b7" not in visible and "&middot;" not in visible


def test_caption_spoken_text_known_answer():
    assert _spoken(_caption_jsx(), "4,625", "57.8") == "4,625 services 57.8% of MRC"


def test_caption_visual_text_unchanged():
    jsx = _caption_jsx()
    vis = re.sub(r'<span aria-hidden="true">(.*?)</span>', r"\1", jsx, flags=re.S)
    vis = vis.replace('{" "}', " ").replace("{services}", "4,625").replace("{share}", "57.8")
    vis = re.sub(r"\s*\n\s*", "", vis).strip()
    assert vis == "4,625 services \u00b7 57.8% of MRC"


def test_card_aria_label_unchanged():
    assert (
        "aria-label={`MRC Protected: ${spoken} per month across ${services} services "
        "with at least one completed action`}" in TSX
    )



# ======================================================================
# Section: test_mrc_format_dw130.py
# ======================================================================
"""BUG-DW-130: MRC Protected K/M formatter must never print $1000K (V4-KPI-COPY-SPEC §1/§6.4).

Known answers run the real .ts module under node --experimental-strip-types.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile

import pytest

ROOT_dw130 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI_dw130 = os.path.join(ROOT_dw130, "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui")
FMT_TS = os.path.join(UI_dw130, "lib", "v4-delta-format.ts")
TABLE_TSX = os.path.join(UI_dw130, "components", "actions", "action-queue-table.tsx")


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


CASES = [
    (999_499, "$999K", "$999 thousand"),
    (999_500, "$1.0M", "$1.0 million"),
    (999_999, "$1.0M", "$1.0 million"),
    (1_000_000, "$1.0M", "$1.0 million"),
    (72_767_771, "$72.8M", "$72.8 million"),
    (1_049_999, "$1.0M", "$1.0 million"),
    (1_050_000, "$1.1M", "$1.1 million"),
    (1_234_567_890, "$1,234.6M", "$1,234.6 million"),
    (500, "$1K", "$1 thousand"),
    (12_345, "$12K", "$12 thousand"),
]


@pytest.fixture(scope="module")
def results():
    vals = ",".join(str(c[0]) for c in CASES)
    return _node_ts(FMT_TS, f"[{vals}].map(v => M.formatMonthlyUsd(v))")


@pytest.mark.parametrize("i", range(len(CASES)))
def test_known_answers(results, i):
    usd, disp, spoken = CASES[i]
    assert results[i] == [disp, spoken], usd


def test_never_1000k_across_boundary():
    out = _node_ts(FMT_TS, "Array.from({length: 2001}, (_, i) => M.formatMonthlyUsd(998_500 + i)[0])")
    assert not any("1000K" in s or "1,000K" in s for s in out)
    assert out[0] == "$999K" and out[-1] == "$1.0M"


def test_spoken_matches_visible_digits(results):
    for disp, spoken in results:
        num = re.match(r"\$([\d,.]+)[KM]$", disp).group(1)
        unit = "million" if disp.endswith("M") else "thousand"
        assert spoken == f"${num} {unit}"


def test_table_uses_shared_formatter_and_no_local_copy():
    src = _read(TABLE_TSX)
    assert 'import { formatMonthlyUsd } from "@/lib/v4-delta-format";' in src
    assert "function formatMonthlyUsd" not in src
    assert "Math.round(usd / 1_000)" not in src
    # aria-label is built from the same spoken value as the visible card value
    assert "const [value, spoken] = formatMonthlyUsd(data.mrc_protected_usd);" in src
    assert "aria-label={`MRC Protected: ${spoken} per month" in src


def test_zero_or_null_renders_no_card():
    src = _read(TABLE_TSX)
    assert "!(data.mrc_protected_usd > 0)" in src
    assert "!data ||" in src


def test_no_other_k_formatter_in_ui():
    hits = []
    for dp, _, files in os.walk(UI_dw130):
        if "node_modules" in dp:
            continue
        for fn in files:
            if fn.endswith((".ts", ".tsx")):
                s = _read(os.path.join(dp, fn))
                if re.search(r"Math\.round\([^)]*/\s*1_?000\)", s):
                    hits.append(fn)
    assert hits == []


def test_no_brand_leak():
    for dp, _, files in os.walk(UI_dw130):
        if "node_modules" in dp:
            continue
        for fn in files:
            if fn.endswith((".ts", ".tsx", ".css")):
                assert "lumen" not in _read(os.path.join(dp, fn)).lower(), fn



# ======================================================================
# Section: test_mrc_protected.py
# ======================================================================
"""P36-APP-V4-MRC-PROTECTED-KPI: PRI_V4_KPIS flag, MRC Protected endpoint, SQL source, banned copy.

Project: Lakelink Fiber — Provable Resilience Intelligence
"""

import os
import re
import sys

import pytest
from fastapi import HTTPException

APP_SRC = os.path.abspath(
    os.path.join(os.path.dirname(__file__), os.pardir, "apps", "resilience-scorecard", "src")
)
if APP_SRC not in sys.path:
    sys.path.insert(0, APP_SRC)

from resilience_scorecard.backend import router as r  # noqa: E402
from resilience_scorecard.backend.core import AppConfig  # noqa: E402
from resilience_scorecard.backend.models import MrcProtectedOut  # noqa: E402
from resilience_scorecard.backend.services import catalog_sql as cs  # noqa: E402

PKG = os.path.join(APP_SRC, "resilience_scorecard")
LIVE_ROW = {  # live values from mv_mrc_protected_v4_candidate, 2026-10-26
    "mrc_protected_usd": 72767771.0,
    "services_protected": 4625,
    "mrc_share": 0.5784008078242245,
    "total_mrc_usd": 125808557.0,
    "total_services": 8000,
}


class _Cfg:
    def __init__(self, v4):
        self.v4_kpis = v4


class _Unavailable:
    is_available = False


class _Rows:
    is_available = True

    def __init__(self, rows):
        self.rows = rows
        self.sql = None

    def _execute(self, sql, row_limit=12000):
        self.sql = sql
        return self.rows

    def get_mrc_protected(self):
        return cs.CatalogSqlService.get_mrc_protected(self)


# --- flag ---------------------------------------------------------------

def test_flag_defaults_off(monkeypatch):
    monkeypatch.delenv("PRI_V4_KPIS", raising=False)
    monkeypatch.delenv("RESILIENCE_SCORECARD_V4_KPIS", raising=False)
    assert AppConfig().v4_kpis is False


@pytest.mark.parametrize("name", ["PRI_V4_KPIS", "RESILIENCE_SCORECARD_V4_KPIS"])
def test_flag_reads_env(monkeypatch, name):
    monkeypatch.setenv(name, "true")
    assert AppConfig().v4_kpis is True


def test_app_yaml_ships_flag_off():
    with open(os.path.join(APP_SRC, os.pardir, "app.yaml"), encoding="utf-8") as f:
        text = f.read()
    assert re.search(r'name: PRI_V4_KPIS\s+value: "false"', text)


def test_feature_flags_endpoint():
    assert r.get_feature_flags(config=_Cfg(False)) == {"v4_kpis": False}
    assert r.get_feature_flags(config=_Cfg(True)) == {"v4_kpis": True}


# --- endpoint -----------------------------------------------------------

def test_endpoint_404_when_flag_off():
    with pytest.raises(HTTPException) as exc:
        r.get_mrc_protected(config=_Cfg(False), csql=_Rows([LIVE_ROW]))
    assert exc.value.status_code == 404


def test_endpoint_503_without_warehouse_no_mock():
    with pytest.raises(HTTPException) as exc:
        r.get_mrc_protected(config=_Cfg(True), csql=_Unavailable())
    assert exc.value.status_code == 503


@pytest.mark.parametrize("row", [
    LIVE_ROW | {"mrc_protected_usd": None},
    LIVE_ROW | {"mrc_protected_usd": 0.0},
    LIVE_ROW | {"services_protected": 0},
])
def test_null_or_zero_hides_card(row):
    with pytest.raises(HTTPException) as exc:
        r.get_mrc_protected(config=_Cfg(True), csql=_Rows([row]))
    assert exc.value.status_code == 503


def test_empty_result_hides_card():
    with pytest.raises(HTTPException):
        r.get_mrc_protected(config=_Cfg(True), csql=_Rows([]))


def test_live_values_validate():
    out = MrcProtectedOut(**r.get_mrc_protected(config=_Cfg(True), csql=_Rows([LIVE_ROW])))
    assert out.services_protected == 4625
    assert f"${out.mrc_protected_usd / 1e6:.1f}M" == "$72.8M"
    assert f"{out.mrc_share * 100:.1f}%" == "57.8%"
    assert out.source == "mv_mrc_protected_v4_candidate"


def test_sql_uses_dedup_metric_view_not_action_sum():
    fake = _Rows([LIVE_ROW])
    fake.get_mrc_protected()
    assert "FROM mv_mrc_protected_v4_candidate" in fake.sql
    assert "MEASURE(`MRC Protected USD`)" in fake.sql
    assert "proactive_action" not in fake.sql  # no per-action fan-out ($76.45M bug)


def test_route_registered_before_action_id_route():
    paths = [getattr(rt, "path", "") for rt in r.router.routes]
    assert paths.index("/api/actions/mrc-protected") < paths.index("/api/actions/{action_id}")


# --- copy / brand -------------------------------------------------------

BANNED = re.compile(r"revenue (protected|at risk avoided|saved)", re.IGNORECASE)


def _source_files():
    for sub in ("ui", "backend"):
        for root, _dirs, files in os.walk(os.path.join(PKG, sub)):
            for name in files:
                if name.endswith((".ts", ".tsx", ".py", ".css", ".html", ".md")):
                    yield os.path.join(root, name)


def test_no_banned_strings_in_ui_or_backend():
    hits = []
    for path in _source_files():
        with open(path, encoding="utf-8") as f:
            for i, line in enumerate(f, 1):
                if BANNED.search(line):
                    hits.append(f"{path}:{i}")
    assert hits == []


def test_card_copy_and_brand():
    path = os.path.join(PKG, "ui", "components", "actions", "action-queue-table.tsx")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    assert "MRC Protected" in text
    assert 'label="About MRC Protected"' in text
    assert "per month across" in text and "with at least one completed action" in text
    assert "Each service is counted once." in text
    assert "{v4Kpis && <MrcProtectedCard />}" in text
    assert "lumen" not in text.lower()
