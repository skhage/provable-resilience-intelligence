"""Consolidated tests: action_queue (P379). Merged from 10 modules: test_action_label_acronym_dw191.py, test_action_queue_dw104.py, test_action_queue_focus.py, test_action_queue_residuals.py, test_action_queue_scroll_region.py, test_action_severity_dw167.py, test_action_status_breakdown_dw207.py, test_action_status_dismissed_app206.py, test_actions_dw122.py, test_dismissed_status_ui_dw206.py."""


# ======================================================================
# Section: test_action_label_acronym_dw191.py
# ======================================================================
"""BUG-DW-191: /actions Type label keeps the NOC acronym ('Escalate to NOC'), and the hazard
table 'Showing a-b of N' range is thousands-grouped with formatCount().

Node evaluation of the pure helper module plus static source checks.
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
_HZ = os.path.join(UI, "components", "hazards", "hazard-summary-table.tsx")
_AQ = os.path.join(UI, "components", "actions", "action-queue-table.tsx")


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


# ---------- (1) acronym-preserving action type label ----------

def test_escalate_noc_label():
    assert _node_ts(_COPY, "M.actionTypeLabel('escalate_noc')") == "Escalate to NOC"


def test_escalate_noc_label_case_and_whitespace_insensitive():
    d = _node_ts(_COPY, "[M.actionTypeLabel('ESCALATE_NOC'), M.actionTypeLabel(' escalate_noc ')]")
    assert d == ["Escalate to NOC", "Escalate to NOC"]


@pytest.mark.parametrize("raw,label", [
    ("reroute", "Reroute"),
    ("dispatch_crew", "Dispatch crew"),
    ("notify_customer", "Notify customer"),
    ("preposition_splice", "Preposition splice"),
])
def test_other_live_types_use_generic_rule(raw, label):
    assert _node_ts(_COPY, "M.actionTypeLabel(" + json.dumps(raw) + ")") == label


def test_null_empty_and_prototype_keys_safe():
    d = _node_ts(_COPY, "[M.actionTypeLabel(null), M.actionTypeLabel(''), "
                        "M.actionTypeLabel('toString'), M.actionTypeLabel('__proto__')]")
    # Own-property guard: prototype keys fall through to the generic rule, never an object.
    assert d == ["", "", "Tostring", "Proto"]


def test_known_label_map_exported_with_escalate_noc_only():
    d = _node_ts(_COPY, "M.ACTION_TYPE_LABEL")
    assert d == {"escalate_noc": "Escalate to NOC"}


def test_no_css_text_transform_used_for_label():
    s = _read(_AQ)
    assert "{actionTypeLabel(a.action_type)}" in s
    assert "text-transform" not in s


# ---------- (2) hazard 'Showing a-b of N' grouping ----------

def test_hazard_showing_total_grouped():
    s = _read(_HZ)
    assert "of {sorted.length}" not in s
    assert "of {formatCount(sorted.length)}" in s


def test_hazard_showing_range_grouped():
    s = _read(_HZ)
    assert "Showing {formatCount((safePage - 1) * pageSize + 1)}" in s
    assert "{formatCount(Math.min(safePage * pageSize, sorted.length))}" in s
    assert re.search(r"Showing \{\(safePage", s) is None


def test_hazard_page_counter_still_grouped():
    s = _read(_HZ)
    assert "Page {formatCount(safePage)} of {formatCount(totalPages)}" in s


# ---------- brand guard ----------

@pytest.mark.parametrize("path", [_COPY, _HZ], ids=os.path.basename)
def test_brand_guard(path):
    assert "lum" + "en" not in _read(path).lower()



# ======================================================================
# Section: test_action_queue_scroll_region.py
# ======================================================================
"""BUG-DW-103: /actions table scroll region (2.1.1), pagination reflow (1.4.10), border contrast (1.4.11).

Static source checks (no npm on serverless). Project: Lakelink Fiber - Provable Resilience Intelligence
"""

import os
import re

UI_action_queue_scroll_region = os.path.abspath(os.path.join(
    os.path.dirname(__file__), os.pardir, "apps", "resilience-scorecard", "src",
    "resilience_scorecard", "ui"))
_TSX = os.path.join(UI_action_queue_scroll_region, "components", "actions", "action-queue-table.tsx")
_CSS = os.path.join(UI_action_queue_scroll_region, "styles", "lakelink-theme.css")


def _read_action_queue_scroll_region(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def _region_open_tag(s):
    m = re.search(r'<div\s+className="data-table table-scroll"(.*?)>', s, re.S)
    assert m, "populated action table is not a .table-scroll region"
    return m


def test_region_is_named_focusable_scroll_region():
    attrs = _region_open_tag(_read_action_queue_scroll_region(_TSX)).group(1)
    assert 'role="region"' in attrs
    assert 'aria-label="Action queue table, scrolls horizontally"' in attrs
    assert "tabIndex={0}" in attrs
    # Remains the BUG-DW-102 programmatic focus fallback.
    assert "ref={tableRegionRef}" in attrs
    assert "aria-busy={isFiltering || undefined}" in attrs


def test_scroll_hint_precedes_region():
    s = _read_action_queue_scroll_region(_TSX)
    hint = s.index('<p className="text-caption table-scroll-hint" aria-hidden="true">')
    assert hint < _region_open_tag(s).start()
    assert "Scroll for more columns" in s


def test_pagination_outside_scroll_region():
    s = _read_action_queue_scroll_region(_TSX)
    region = _region_open_tag(s)
    table_close = s.index("</table>", region.end())
    nav = s.index('<nav className="pagination-bar pagination-bar-detached"')
    # The region's closing </div> comes right after </table>, before the nav.
    between = s[table_close:nav]
    assert re.match(r"</table>\s*</div>", between), "nav is still inside the scroll wrapper"
    assert s.count('<nav className="pagination-bar') == 1


def _rule(css, selector):
    # Base (top-level) rule: selector at line start, so media-query overrides are skipped.
    m = re.search(r"(?m)^" + re.escape(selector) + r"\s*\{([^}]*)\}", css)
    assert m, selector
    return m.group(1)


def test_pagination_borders_iron():
    css = _read_action_queue_scroll_region(_CSS)
    assert "border: 1px solid var(--lf-iron)" in _rule(css, ".pagination-bar select")
    assert "border: 1px solid var(--lf-iron)" in _rule(css, ".pagination-bar button")
    assert "--lf-platinum" not in _rule(css, ".pagination-bar select")


def test_pagination_wraps_on_mobile():
    css = _read_action_queue_scroll_region(_CSS)
    blocks = re.findall(r"@media \(max-width: 767px\) \{(.*?)\n\}", css, re.S)
    joined = "\n".join(blocks)
    m = re.search(r"\.pagination-bar \{([^}]*)\}", joined)
    assert m and "flex-wrap: wrap" in m.group(1) and "row-gap: var(--space-sm)" in m.group(1)
    assert re.search(r"\.pagination-bar \.page-controls \{[^}]*flex-wrap: wrap", joined)


def test_detached_card_and_focus_ring():
    css = _read_action_queue_scroll_region(_CSS)
    assert "background: var(--lf-white)" in _rule(css, ".pagination-bar-detached")
    assert "outline: 2px solid var(--lf-dark-teal)" in _rule(css, ".data-table.table-scroll:focus-visible")
    assert re.search(r"\.pagination-bar select,\s*\.pagination-bar button \{ border-color: ButtonText; \}", css)


def test_no_old_brand_token():
    for p in (_TSX, _CSS):
        assert "lu" "men" not in _read_action_queue_scroll_region(p).lower()


# --- BUG-DW-110: cascade-order checks -------------------------------------------------------
# Minimal cascade resolver: walks top-level rules and simple @media (max-width: Npx) blocks in
# source order and returns the last declaration that applies at a given viewport width for an
# exact selector. Good enough for this stylesheet (no nesting beyond one @media level).

def _strip_comments(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def _iter_rules(css):
    """Yield (media_max_width_or_None, media_raw_or_None, selector_list, body) in source order."""
    css = _strip_comments(css)
    i, n = 0, len(css)
    while i < n:
        j = css.find("{", i)
        if j < 0:
            return
        head = css[i:j].strip()
        if head.startswith("@"):  # @media recurses; @keyframes/@supports/etc. are skipped whole
            depth, k = 1, j + 1
            while depth:
                depth += {"{": 1, "}": -1}.get(css[k], 0)
                k += 1
            inner = css[j + 1:k - 1]
            m = re.fullmatch(r"@media \(max-width: (\d+)px\)", head)
            if head.startswith("@media"):
                for _, _, sel, body in _iter_rules(inner):
                    yield (int(m.group(1)) if m else None, head, sel, body)
            i = k
        else:
            k = css.find("}", j)
            yield (None, None, [s.strip() for s in head.split(",")], css[j + 1:k])
            i = k + 1


def _computed(css, selector, prop, width):
    val = None
    for mw, raw, sels, body in _iter_rules(css):
        if selector not in sels:
            continue
        if raw is not None and (mw is None or width > mw):
            continue  # non-width media (forced-colors, motion) or not matching this width
        for decl in body.split(";"):
            if ":" in decl:
                p, v = decl.split(":", 1)
                if p.strip() == prop:
                    val = v.strip()
    return val


def test_resolver_sanity_known_case():
    # Known answer: the old buggy ordering must resolve to 32px on mobile.
    css = (".pagination-bar button { min-height: 32px; }\n"
           "@media (max-width: 767px) {\n  .x { a: b; }\n}\n")
    old = ("@media (max-width: 767px) {\n  .pagination-bar button { min-height: 44px; }\n}\n" + css)
    assert _computed(old, ".pagination-bar button", "min-height", 375) == "32px"
    new = css + "@media (max-width: 767px) {\n  .pagination-bar button { min-height: 44px; }\n}\n"
    assert _computed(new, ".pagination-bar button", "min-height", 375) == "44px"
    assert _computed(new, ".pagination-bar button", "min-height", 1280) == "32px"


def test_mobile_pagination_targets_44px():
    css = _read_action_queue_scroll_region(_CSS)
    for w in (320, 375, 767):
        assert _computed(css, ".pagination-bar button", "min-height", w) == "44px", w
        assert _computed(css, ".pagination-bar button", "min-width", w) == "44px", w
        assert _computed(css, ".pagination-bar select", "min-height", w) == "44px", w
    # Desktop keeps the compact 32px base.
    assert _computed(css, ".pagination-bar button", "min-height", 1280) == "32px"


def test_mobile_override_after_base_rule():
    css = _strip_comments(_read_action_queue_scroll_region(_CSS))
    base = re.search(r"(?m)^\.pagination-bar button \{[^}]*min-height: 32px", css).start()
    override = [m.start() for m in re.finditer(r"\.pagination-bar button \{\s*min-height: 44px", css)]
    assert len(override) == 1, "exactly one 44px override (dead copy removed)"
    assert override[0] > base


def test_scroll_hint_visible_through_tablet():
    css = _read_action_queue_scroll_region(_CSS)
    assert _computed(css, ".table-scroll-hint", "display", 320) == "block"
    assert _computed(css, ".table-scroll-hint", "display", 900) == "block"
    assert _computed(css, ".table-scroll-hint", "display", 1023) == "block"
    assert _computed(css, ".table-scroll-hint", "display", 1024) == "none"


def test_scroll_hint_stays_aria_hidden_on_both_routes():
    conduits = os.path.join(UI_action_queue_scroll_region, "routes", "conduits.tsx")
    for p in (_TSX, conduits):
        s = _read_action_queue_scroll_region(p)
        assert s.count("table-scroll-hint") == s.count('table-scroll-hint" aria-hidden="true"') >= 1, p



# ======================================================================
# Section: test_action_queue_dw104.py
# ======================================================================
"""BUG-DW-104: /actions copy + polish (labels, label-in-name, mobile target, error alert,
hazard time zone, skeleton count, cancelled badge on zebra, route comment).

Static source checks plus Node evaluation of the pure helper module.
Project: Lakelink Fiber - Provable Resilience Intelligence
"""

import json
import os
import re
import shutil
import subprocess
import tempfile

import pytest

# (merged) names from test_action_queue_scroll_region defined above in this file
UI_dw104 = os.path.abspath(os.path.join(
    os.path.dirname(__file__), os.pardir, "apps", "resilience-scorecard", "src",
    "resilience_scorecard", "ui"))
_TSX_dw104 = os.path.join(UI_dw104, "components", "actions", "action-queue-table.tsx")
_ROUTE = os.path.join(UI_dw104, "routes", "actions.tsx")
_CSS_dw104 = os.path.join(UI_dw104, "styles", "lakelink-theme.css")
_COPY_dw104 = os.path.join(UI_dw104, "lib", "action-queue-copy.ts")


def _read_dw104(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def _node_ts_dw104(ts_path, expr):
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


# ---------- (1) one label map ----------

def test_status_label_map_known_answers():
    d = _node_ts_dw104(_COPY_dw104, "{m:M.STATUS_LABEL, all:M.statusLabel(undefined), "
                        "ip:M.statusLabel('in_progress'), odd:M.statusLabel('on_hold_by_noc')}")
    assert d["m"] == {"pending": "Pending", "in_progress": "In progress",
                      "completed": "Completed", "cancelled": "Cancelled",
                      "dismissed": "Dismissed"}  # BUG-APP-206 legacy read-only status
    assert d["all"] == "All"
    assert d["ip"] == "In progress"
    # Unknown enums: every underscore replaced (old bug replaced only the first).
    assert d["odd"] == "On hold by noc"


def test_toast_copy():
    d = _node_ts_dw104(_COPY_dw104, "[M.statusToast('in_progress','Acme Denver DIA'), M.statusToast('completed')]")
    assert d == ["Action marked In progress for Acme Denver DIA", "Action marked Completed"]


def test_tsx_has_no_first_underscore_replace_and_uses_label_map():
    s = _read_dw104(_TSX_dw104)
    assert '.replace("_", " ")' not in s
    assert "Action updated to" not in s
    assert "{statusLabel(s)}" in s
    assert "{statusLabel(a.status)}" in s
    assert "statusToast(variables.data.status, serviceName)" in s
    # Action type: global underscore replace now lives in actionTypeLabel() (BUG-DW-185).
    assert "{actionTypeLabel(a.action_type)}" in s


# ---------- (2) no raw snake_case tooltip ----------

def test_action_type_has_no_native_title():
    assert "title={a.action_type}" not in _read_dw104(_TSX_dw104)


# ---------- (3) label in name ----------

def test_previous_button_label_in_name():
    s = _read_dw104(_TSX_dw104)
    assert "\u2039 Prev\n" not in s
    m = re.search(r'aria-label="Previous page"\s*>(.*?)</button>', s, re.S)
    assert m, "Previous button not found"
    visible = re.sub(r"\{/\*.*?\*/\}", "", m.group(1), flags=re.S)
    assert '<span aria-hidden="true">\u2039</span> Previous' in visible
    m2 = re.search(r'aria-label="Next page"\s*>(.*?)</button>', s, re.S)
    assert m2 and '<span aria-hidden="true">\u203a</span>' in m2.group(1)


# ---------- (4) mobile expand target + decorative chevrons ----------

def test_expand_toggle_44px_on_mobile_only():
    css = _read_dw104(_CSS_dw104)
    for w in (320, 375, 767):
        assert _computed(css, ".expand-toggle", "min-width", w) == "44px", w
        assert _computed(css, ".expand-toggle", "min-height", w) == "44px", w
    assert _computed(css, ".expand-toggle", "min-height", 1280) == "24px"


def test_chevrons_aria_hidden():
    s = _read_dw104(_TSX_dw104)
    for icon in ("ChevronUp", "ChevronDown"):
        tags = re.findall(r"<" + icon + r"\b[^>]*/>", s)
        assert tags, icon
        assert all('aria-hidden="true"' in t for t in tags), tags


# ---------- (5) error fallback announced ----------

def test_error_fallback_is_alert_with_spec_copy():
    s = _read_dw104(_TSX_dw104)
    assert '<div className="error-fallback" role="alert">' in s
    assert "<p>{ACTION_QUEUE_LOAD_ERROR}</p>" in s
    assert "Failed to load action queue" not in s
    d = _node_ts_dw104(_COPY_dw104, "M.ACTION_QUEUE_LOAD_ERROR")
    assert d == "Couldn\u2019t load the action queue. Check your connection and retry."


# ---------- (6) hazard time zone ----------

def test_hazard_time_has_zone_and_does_not_throw():
    # dateStyle/timeStyle + timeZoneName throws in ECMA-402; the helper must not.
    d = _node_ts_dw104(_COPY_dw104, "[M.formatHazardTime('2026-10-30T14:05:00Z','en-US','America/Denver'), "
                        "M.formatHazardTime('2026-10-30T14:05:00Z','en-US','UTC'), "
                        "M.formatHazardTime('not-a-date','en-US','UTC'), "
                        "'dateStyle' in M.HAZARD_TIME_FORMAT]")
    assert d[0] == "Oct 30, 2026, 8:05 AM MDT"
    assert d[1] == "Oct 30, 2026, 2:05 PM UTC"
    assert d[2] == "not-a-date"
    assert d[3] is False
    s = _read_dw104(_TSX_dw104)
    assert "toLocaleString()" not in s
    assert "{formatHazardTime(a.hazard_last_update)}" in s


# ---------- (7) skeleton count ----------

def test_skeleton_count_matches_kpi_row():
    assert _node_ts_dw104(_COPY_dw104, "[M.actionKpiSkeletonCount(true), M.actionKpiSkeletonCount(false)]") == [5, 4]
    s = _read_dw104(_TSX_dw104)
    assert "const skeletonCards = actionKpiSkeletonCount(useV4Kpis());" in s
    assert "Array.from({ length: skeletonCards })" in s
    assert "Array.from({ length: 4 })" not in s


# ---------- (8) cancelled badge on zebra ----------

def test_cancelled_badge_outline():
    css = _read_dw104(_CSS_dw104)
    assert _computed(css, ".badge.cancelled", "border-color", 1280) == "var(--lf-platinum-shade)"
    # v3 fill/text unchanged.
    assert _computed(css, ".badge.cancelled", "background", 1280) == "var(--lf-platinum)"
    assert _computed(css, ".badge.cancelled", "color", 1280) == "var(--lf-iron)"


# ---------- (9) route comment ----------

def test_route_comment_uses_cancelled():
    s = _read_dw104(_ROUTE)
    # BUG-DW-206 (8) documents 'dismissed' as a legacy read-only terminal state, but it must
    # never appear as a transition target on the transitions line.
    transitions = [ln for ln in s.splitlines() if "Status transitions:" in ln]
    assert len(transitions) == 1
    assert "dismissed" not in transitions[0]
    assert "completed | cancelled" in transitions[0]


def test_brand_no_old_name():
    for p in (_TSX_dw104, _ROUTE, _COPY_dw104):
        assert "lu" "men" not in _read_dw104(p).lower(), p



# ======================================================================
# Section: test_action_queue_focus.py
# ======================================================================
"""BUG-DW-102: /actions focus retention (filter + Start/Complete) and result announcement.

Pure helpers in ui/lib/action-queue-focus.ts are evaluated with Node (TS type stripping).
JSX wiring in action-queue-table.tsx is checked statically (no npm on serverless).
Project: Lakelink Fiber - Provable Resilience Intelligence
"""

import json
import os
import re
import shutil
import subprocess

import pytest

UI_action_queue_focus = os.path.abspath(os.path.join(
    os.path.dirname(__file__), os.pardir, "apps", "resilience-scorecard", "src",
    "resilience_scorecard", "ui"))
_LIB = os.path.join(UI_action_queue_focus, "lib", "action-queue-focus.ts")
_TSX_action_queue_focus = os.path.join(UI_action_queue_focus, "components", "actions", "action-queue-table.tsx")
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="node not installed")


def _src():
    with open(_TSX_action_queue_focus, encoding="utf-8") as f:
        return f.read()


def _node(body):
    js = (f"import * as m from {json.dumps('file://' + _LIB)};\nlet out;\n{body}\n"
          "process.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE, "--input-type=module", "-e", js],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# --- pure helpers -----------------------------------------------------------------

@needs_node
@pytest.mark.parametrize("total,page,size,exp", [
    (42, 1, 25, {"totalPages": 2, "page": 1, "first": 1, "last": 25}),
    (42, 2, 25, {"totalPages": 2, "page": 2, "first": 26, "last": 42}),
    (42, 9, 25, {"totalPages": 2, "page": 2, "first": 26, "last": 42}),  # clamp
    (0, 3, 25, {"totalPages": 1, "page": 1, "first": 0, "last": 0}),
    (5, 0, 10, {"totalPages": 1, "page": 1, "first": 1, "last": 5}),
])
def test_page_window(total, page, size, exp):
    assert _node(f"out = m.pageWindow({total}, {page}, {size});") == exp


@needs_node
@pytest.mark.parametrize("args,exp", [
    ((42, 1, 25, None), "42 actions \u00b7 showing 1\u201325"),
    ((42, 2, 25, None), "42 actions \u00b7 showing 26\u201342"),
    ((1, 1, 25, "pending"), "1 pending action \u00b7 showing 1\u20131"),
    ((12, 1, 10, "in_progress"), "12 in progress actions \u00b7 showing 1\u201310"),
    ((0, 1, 25, "completed"), "No completed actions"),
    ((0, 1, 25, None), "No actions"),
    ((1234, 1, 25, None), "1,234 actions \u00b7 showing 1\u201325"),
    ((3, 1, 25, "toString"), "3 actions \u00b7 showing 1\u20133"),  # prototype key must not leak
])
def test_result_message(args, exp):
    t, p, s, f = args
    assert _node(f"out = m.queueResultMessage({t}, {p}, {s}, {json.dumps(f)} ?? undefined);") == exp


@needs_node
def test_result_message_sentence_case():
    out = _node("out = [m.queueResultMessage(5,1,25,'cancelled'), m.queueResultMessage(0,1,25,'pending')];")
    for s in out:
        assert s[0].isupper() or s[0].isdigit()
        assert s[1:] == s[1:].lower()


@needs_node
def test_view_key():
    out = _node("out = [m.viewKey(undefined,1,25), m.viewKey('pending',1,25), m.viewKey('pending',2,25)];")
    assert out == ["all|1|25", "pending|1|25", "pending|2|25"]
    assert len(set(out)) == 3


@needs_node
@pytest.mark.parametrize("present,exp", [
    (["A", "B", "C"], "A"),        # (a) row still visible: Start -> Complete in place
    (["B", "C"], "B"),             # (b) row left the filtered view -> next row
    (["C"], "C"),                  # (b) next row has no button (completed) -> skip to the one after
    ([], None),                    # (c) nothing left -> caller focuses the table
    (["Z"], None),                 # rows BEFORE the clicked one are not used
])
def test_pick_focus_target(present, exp):
    out = _node(f"const s = new Set({json.dumps(present)});"
                " out = m.pickFocusTarget('A', ['B','C'], (id) => s.has(id));")
    assert out == exp


@needs_node
def test_ids_after():
    out = _node("out = [m.idsAfter(['Z','A','B','C'],'A'), m.idsAfter(['A'],'A'), m.idsAfter(['B'],'A')];")
    assert out == [["B", "C"], [], []]


# --- JSX wiring (static) ------------------------------------------------------------

def test_filter_and_paging_run_in_transition():
    s = _src()
    assert "useTransition" in s
    assert re.search(r"startFilterTransition\(\(\) => \{ setStatusFilter\(s\); setPage\(1\); \}\)", s)
    assert "onClick={() => changeFilter(s)}" in s
    assert "changePage((p) => Math.max(1, p - 1))" in s
    assert "changePage((p) => Math.min(totalPages, p + 1))" in s
    assert "changePageSize(Number(e.target.value))" in s
    # No direct (non-transition) filter/page setters left in handlers.
    assert "onClick={() => { setStatusFilter" not in s
    assert "onClick={() => setPage(" not in s


def test_table_busy_not_whole_region():
    s = _src()
    assert s.count("aria-busy={isFiltering || undefined}") == 2  # table + empty-state wrapper


def test_action_buttons_row_scoped_and_focusable():
    s = _src()
    assert "disabled={isPending}" not in s
    assert s.count("aria-disabled={isRowBusy(a.action_id) || undefined}") == 2
    assert s.count("ref={setActionButtonRef(a.action_id)}") == 2
    # BUG-DW-109 item 4: per-row in-flight set replaced useMutation isPending/variables.
    assert "inFlight.has(actionId)" in s
    assert "if (isRowBusy(actionId)) return;" in s


def test_focus_effect_and_fallback():
    s = _src()
    assert re.search(r"pickFocusTarget\(req\.actionId, req\.following,", s)
    assert "tableRegionRef.current?.focus()" in s
    # Empty state: programmatic-only target. Populated table: BUG-DW-103 made it a focusable
    # scroll region (tabIndex=0), which still accepts programmatic focus.
    assert s.count("ref={tableRegionRef} tabIndex={-1}") == 1
    assert s.count("ref={tableRegionRef}") == 2
    assert "}, [actions]);" in s


def test_persistent_status_region():
    s = _src()
    m = re.search(r'<p className="sr-only" role="status" aria-live="polite" aria-atomic="true">\s*'
                  r'\{resultMessage\}\s*</p>', s)
    assert m, "persistent result-count status region missing"
    # Region is outside the empty/table conditional (rendered before it).
    assert m.start() < s.index("{actions.length === 0 ? (")
    # Initial message is empty (no announcement on first load).
    assert 'useState("")' in s
    assert "announcedKeyRef = useRef(viewKey(" in s


def test_kpi_cards_stay_in_same_boundary():
    # Cards and table share the outer Suspense; the transition keeps both mounted.
    s = _src()
    assert re.search(r"<ActionSummaryCards />\s*<ActionTableContent />", s)


def test_css_busy_and_focus_rules():
    with open(os.path.join(UI_action_queue_focus, "styles", "lakelink-theme.css"), encoding="utf-8") as f:
        css = f.read()
    assert '.btn[aria-disabled="true"]' in css
    assert '.data-table[tabindex="-1"]:focus-visible' in css


def test_no_old_brand_token_action_queue_focus():
    for p in (_TSX_action_queue_focus, _LIB):
        with open(p, encoding="utf-8") as f:
            assert "lu" "men" not in f.read().lower()



# ======================================================================
# Section: test_action_queue_residuals.py
# ======================================================================
"""BUG-DW-109: /actions residuals after BUG-DW-102.

1) Pagination boundary keeps focus (aria-disabled + guard, never native disabled).
2) Filter pressed state + busy styling update immediately (requestedFilter, aria-busy CSS).
3) Grouped number formatting in the SR line and visible pagination text.
4) Concurrent row mutations: per-row in-flight set + per-row focus contexts; only the most
   recent user-initiated row moves focus.
Pure helpers are evaluated with Node (TS type stripping); JSX/CSS wiring is checked statically.
Project: Lakelink Fiber - Provable Resilience Intelligence
"""

import json
import os
import re
import shutil
import subprocess

import pytest

UI_action_queue_residuals = os.path.abspath(os.path.join(
    os.path.dirname(__file__), os.pardir, "apps", "resilience-scorecard", "src",
    "resilience_scorecard", "ui"))
_LIB_action_queue_residuals = os.path.join(UI_action_queue_residuals, "lib", "action-queue-focus.ts")
_TSX_action_queue_residuals = os.path.join(UI_action_queue_residuals, "components", "actions", "action-queue-table.tsx")
_CSS_action_queue_residuals = os.path.join(UI_action_queue_residuals, "styles", "lakelink-theme.css")
NODE_action_queue_residuals = shutil.which("node")
needs_node_action_queue_residuals = pytest.mark.skipif(NODE_action_queue_residuals is None, reason="node not installed")


def _read_action_queue_residuals(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def _node_action_queue_residuals(body):
    js = (f"import * as m from {json.dumps('file://' + _LIB_action_queue_residuals)};\nlet out;\n{body}\n"
          "process.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE_action_queue_residuals, "--input-type=module", "-e", js],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _pagination_block(s):
    i = s.index('aria-label="Action queue pagination"')
    return s[i:s.index("</nav>", i)]


# --- item 3: number formatting ------------------------------------------------------

@needs_node_action_queue_residuals
def test_sr_line_acceptance_string():
    # 1,234 actions at 25/page -> last page 50 shows 1,226-1,234.
    assert _node_action_queue_residuals("out = m.queueResultMessage(1234, 50, 25, undefined);") == \
        "1,234 actions \u00b7 showing 1,226\u20131,234"


@needs_node_action_queue_residuals
@pytest.mark.parametrize("args,exp", [
    ((1234, 50, 25), "Showing 1,226\u20131,234 of 1,234"),
    ((42, 2, 25), "Showing 26\u201342 of 42"),
    ((42, 9, 25), "Showing 26\u201342 of 42"),            # clamped like pageWindow
    ((12000, 1, 100), "Showing 1\u2013100 of 12,000"),
])
def test_pagination_summary(args, exp):
    assert _node_action_queue_residuals(f"out = m.paginationSummary({args[0]}, {args[1]}, {args[2]});") == exp


@needs_node_action_queue_residuals
def test_format_range_and_count():
    out = _node_action_queue_residuals("out = [m.formatRange(1001, 2000), m.fmtCount(1234567), m.fmtCount(-3)];")
    assert out == ["1,001\u20132,000", "1,234,567", "0"]


def test_visible_pagination_uses_formatter():
    blk = _pagination_block(_read_action_queue_residuals(_TSX_action_queue_residuals))
    assert "paginationSummary(actions.length, safeCurrentPage, pageSize)" in blk
    # Old unformatted arithmetic is gone.
    assert "(safeCurrentPage - 1) * pageSize + 1" not in blk
    assert "of {actions.length}" not in blk


# --- item 1: pagination boundary focus ----------------------------------------------

@needs_node_action_queue_residuals
def test_page_boundary():
    out = _node_action_queue_residuals("out = [m.pageBoundary(1,3), m.pageBoundary(2,3), m.pageBoundary(3,3), m.pageBoundary(1,1)];")
    assert out == [
        {"atFirst": True, "atLast": False},
        {"atFirst": False, "atLast": False},
        {"atFirst": False, "atLast": True},
        {"atFirst": True, "atLast": True},
    ]


def test_pagination_buttons_never_natively_disabled():
    blk = _pagination_block(_read_action_queue_residuals(_TSX_action_queue_residuals))
    assert not re.search(r"\bdisabled=\{", blk.replace("aria-disabled=", ""))
    assert "aria-disabled={atFirst || undefined}" in blk
    assert "aria-disabled={atLast || undefined}" in blk
    # onClick guards so an aria-disabled button is inert.
    assert "if (!atFirst) changePage(" in blk
    assert "if (!atLast) changePage(" in blk
    assert blk.count('type="button"') >= 2


def test_pagination_aria_disabled_css():
    css = _read_action_queue_residuals(_CSS_action_queue_residuals)
    assert re.search(r'\.pagination-bar button\[aria-disabled="true"\]\s*\{[^}]*opacity', css)
    assert ':not([aria-disabled="true"]):hover' in css
    assert re.search(r"\.pagination-bar button:focus-visible\s*\{[^}]*outline:", css)
    # forced-colors: dimmed state must not rely on opacity alone.
    fc = css[css.index(".pagination-bar button { border-color: ButtonText; }"):]
    assert 'button[aria-disabled="true"] { color: GrayText' in fc[:400]


# --- item 2: immediate filter feedback ----------------------------------------------

def test_requested_filter_drives_pressed_state():
    s = _read_action_queue_residuals(_TSX_action_queue_residuals)
    assert "aria-pressed={requestedFilter === s}" in s
    assert 'requestedFilter === s ? "btn-primary" : "btn-outline"' in s
    assert "aria-pressed={statusFilter === s}" not in s
    # Set urgently, BEFORE (outside) the transition.
    m = re.search(r"const changeFilter = \(s: string \| undefined\) => \{\s*"
                  r"setRequestedFilter\(s\);\s*startFilterTransition\(", s)
    assert m, "setRequestedFilter must run before startFilterTransition"
    # The committed filter still drives the query.
    assert "params: { status_filter: statusFilter }" in s


def test_busy_css_and_reduced_motion():
    css = _read_action_queue_residuals(_CSS_action_queue_residuals)
    m = re.search(r'\.data-table\[aria-busy="true"\]\s*\{([^}]*)\}', css)
    assert m and "opacity: 0.6" in m.group(1) and "cursor: progress" in m.group(1)
    # Any transition is gated on no-preference.
    for t in re.finditer(r"transition: opacity 120ms", css):
        head = css[:t.start()]
        assert head.rfind("@media (prefers-reduced-motion: no-preference)") > head.rfind("}\n}")


def test_scroll_region_focus_ring_still_applies():
    # Coordination note: populated wrapper is role=region tabIndex=0 (DW-103).
    css = _read_action_queue_residuals(_CSS_action_queue_residuals)
    assert ".data-table.table-scroll:focus-visible" in css


# --- item 4: concurrent mutations ---------------------------------------------------

@needs_node_action_queue_residuals
def test_in_flight_set_is_per_row():
    out = _node_action_queue_residuals(
        "let s = new Set();"
        "s = m.withInFlight(s, 'A'); s = m.withInFlight(s, 'B');"
        "const both = [s.has('A'), s.has('B')];"
        "const s2 = m.withoutInFlight(s, 'B');"
        "const same = m.withoutInFlight(s2, 'Z') === s2;"
        "out = {both, afterB: [s2.has('A'), s2.has('B')], same, origUntouched: s.has('B')};")
    assert out == {"both": [True, True], "afterB": [True, False], "same": True,
                   "origUntouched": True}


@needs_node_action_queue_residuals
def test_two_rapid_clicks_focus_second_row():
    # Click A then B; A settles first, then B. Only B produces a focus request.
    out = _node_action_queue_residuals(
        "const ctx = new Map([['A',{actionId:'A',following:['B','C']}],"
        "                     ['B',{actionId:'B',following:['C']}]]);"
        "let latest = 'B';"
        "const a = m.focusRequestFor('A', latest, ctx);"
        "const b = m.focusRequestFor('B', latest, ctx);"
        "out = {a, b};")
    assert out["a"] is None
    assert out["b"] == {"actionId": "B", "following": ["C"]}


@needs_node_action_queue_residuals
def test_b_settles_before_a():
    out = _node_action_queue_residuals(
        "const ctx = new Map([['A',{actionId:'A',following:[]}],['B',{actionId:'B',following:[]}]]);"
        "out = [m.focusRequestFor('B','B',ctx), m.focusRequestFor('A', null, ctx)];")
    assert out == [{"actionId": "B", "following": []}, None]


@needs_node_action_queue_residuals
def test_single_click_keeps_dw102_behavior():
    out = _node_action_queue_residuals("out = m.focusRequestFor('A','A', new Map());")
    assert out == {"actionId": "A", "following": []}


def test_mutation_wiring():
    s = _read_action_queue_residuals(_TSX_action_queue_residuals)
    # No latest-call-only busy tracking from useMutation.
    assert "const { mutate: updateStatus } = useUpdateActionStatus({" in s
    assert "mutatingVars" not in s
    assert "clickContextRef" not in s  # single shared context replaced
    assert "clickContextsRef.current.set(actionId," in s
    assert "latestClickRef.current = actionId;" in s
    assert "setInFlight((prev) => withInFlight(prev, actionId));" in s
    assert re.search(r"focusRequestFor\(variables\.actionId, latestClickRef\.current,", s)
    # Both success and error release the row.
    assert s.count("settle(variables.actionId);") == 2
    assert "const isRowBusy = (actionId: string) => inFlight.has(actionId);" in s


def test_no_old_brand_token_action_queue_residuals():
    for p in (_TSX_action_queue_residuals, _LIB_action_queue_residuals):
        assert "lu" "men" not in _read_action_queue_residuals(p).lower()



# ======================================================================
# Section: test_action_severity_dw167.py
# ======================================================================
"""BUG-DW-167 regression tests: /actions hazard severity badge reuses SEVERITY_BADGE_CLASS.

Acceptance (from @designer S118, P173):
  * No raw `severity-${` interpolation anywhere in ui/ (grep = 0).
  * The /actions badge resolves to a CSS-defined class for all 4 values
    (critical/high/medium/low), and null renders an em dash with no badge.
  * The visible label is capitalized (severityLabel).
  * The map is not duplicated. It is defined once and imported via the hazards barrel.
  * grep lu""" """men = 0.
The TSX is parsed as text because serverless has no JSX transpiler.
These tests fail on HEAD 9186cb9 (and 30ceb9e) and pass after the fix.
"""
import pathlib
import re

import pytest

_UI = pathlib.Path(__file__).resolve().parent.parent / (
    "apps/resilience-scorecard/src/resilience_scorecard/ui"
)
_HAZ = _UI / "components/hazards"
_CSS_dw167 = _UI / "styles/lakelink-theme.css"
_TABLE = _HAZ / "hazard-summary-table.tsx"
_BARREL = _HAZ / "index.ts"
_ACTIONS = _UI / "components/actions/action-queue-table.tsx"
LIVE_SEVERITIES = ["critical", "high", "medium", "low"]


def _read_dw167(p: pathlib.Path) -> str:
    return p.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def actions_src() -> str:
    return _read_dw167(_ACTIONS)


def _severity_block(src: str) -> str:
    i = src.find('<div className="detail-label">Severity</div>')
    assert i >= 0, "Severity detail block not found in action-queue-table.tsx"
    j = src.find('<div className="detail-label">', i + 10)
    return src[i : j if j > 0 else i + 1200]


def _badge_map() -> dict:
    m = re.search(r"SEVERITY_BADGE_CLASS[^=]*=\s*\{([^}]*)\}", _read_dw167(_TABLE))
    assert m
    return dict(re.findall(r"(\w+)\s*:\s*\"(severity-[a-z]+)\"", m.group(1)))


def test_no_raw_severity_interpolation_in_ui():
    hits = [
        f"{p.relative_to(_UI)}:{n}"
        for p in _UI.rglob("*")
        if p.suffix in {".ts", ".tsx", ".css"} and p.is_file()
        for n, line in enumerate(_read_dw167(p).splitlines(), 1)
        if "severity-${" in line
    ]
    assert hits == [], hits


def test_helpers_exported_from_summary_table():
    src = _read_dw167(_TABLE)
    assert re.search(r"export function severityBadgeClass\(", src)
    assert re.search(r"export function severityLabel\(", src)


def test_helpers_null_safe_signature():
    src = _read_dw167(_TABLE)
    for fn in ("severityBadgeClass", "severityLabel"):
        assert re.search(fn + r"\(severity: string \| null \| undefined\)", src), fn
    assert "(severity ?? \"\").toLowerCase()" in src


def test_barrel_reexports_helpers():
    b = _read_dw167(_BARREL)
    for name in ("SEVERITY_BADGE_CLASS", "severityBadgeClass", "severityLabel"):
        assert re.search(r"\b" + name + r"\b", b), name


def test_actions_imports_from_hazards_barrel(actions_src):
    m = re.search(r"import\s*\{([^}]*)\}\s*from\s*\"@/components/hazards\"", actions_src)
    assert m
    names = {s.strip() for s in m.group(1).split(",")}
    assert {"severityBadgeClass", "severityLabel"} <= names


def test_map_not_duplicated():
    hits = [p.name for p in _UI.rglob("*.ts*") if re.search(r"SEVERITY_BADGE_CLASS[^=\n]*=\s*\{", _read_dw167(p))]
    assert hits == ["hazard-summary-table.tsx"], hits
    assert "severity-major" not in _read_dw167(_ACTIONS)


def test_actions_badge_uses_helpers(actions_src):
    blk = _severity_block(actions_src)
    assert "className={`badge ${severityBadgeClass(a.hazard_severity)}`}" in blk
    assert "{severityLabel(a.hazard_severity)}" in blk
    assert "data-severity={a.hazard_severity}" in blk


def test_actions_null_renders_em_dash_without_badge(actions_src):
    blk = _severity_block(actions_src)
    m = re.search(r"\{a\.hazard_severity\s*\?\s*\((.*?)\)\s*:\s*\(\s*\"\u2014\"\s*\)\s*\}", blk, re.S)
    assert m, "null branch must render an em dash"
    assert "badge" in m.group(1)
    after_colon = blk[blk.find(":", m.start(1) + len(m.group(1))):]
    assert "badge" not in after_colon.split("}")[0]


@pytest.mark.parametrize("sev", LIVE_SEVERITIES)
def test_every_value_resolves_to_css_class(sev):
    css = _read_dw167(_CSS_dw167)
    cls = _badge_map()[sev]
    assert re.search(r"\.badge\." + cls + r"\s*\{", css), cls
    assert re.search(r"\." + cls + r"\s*\{[^}]*border", css), f"forced-colors rule missing for {cls}"


def test_no_oldbrand():
    for p in (_ACTIONS, _TABLE, _BARREL):
        assert "lu" "men" not in _read_dw167(p).lower(), p.name



# ======================================================================
# Section: test_action_status_breakdown_dw207.py
# ======================================================================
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

UI_dw207 = os.path.abspath(os.path.join(
    os.path.dirname(__file__), os.pardir, "apps", "resilience-scorecard", "src",
    "resilience_scorecard", "ui"))
_COPY_dw207 = os.path.join(UI_dw207, "lib", "action-queue-copy.ts")
_FMT = os.path.join(UI_dw207, "lib", "bb-srlg-disclosure.ts")
_AQ_dw207 = os.path.join(UI_dw207, "components", "actions", "action-queue-table.tsx")
_CSS_dw207 = os.path.join(UI_dw207, "styles", "lakelink-theme.css")

LIVE = {
    "total_actions": 10801, "pending_count": 2684, "in_progress_count": 0,
    "completed_count": 6181, "cancelled_count": 0, "dismissed_count": 1936,
}
EXPECTED = ("10,801 actions: 2,684 pending, 0 in progress, 6,181 completed, "
            "0 cancelled, 1,936 dismissed (read-only)")


def _read_dw207(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def _node_dw207(expr):
    """Evaluate expr with M = action-queue-copy.ts and F = bb-srlg-disclosure.ts."""
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    d = tempfile.mkdtemp()
    shutil.copy(_COPY_dw207, os.path.join(d, "m.ts"))
    # formatCount is a one-liner; copy only it so bb-srlg-disclosure imports are not needed.
    fmt_src = _read_dw207(_FMT)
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
    assert _node_dw207(f"M.statusBreakdownCaption({json.dumps(LIVE)}, F.formatCount)") == EXPECTED


def test_live_fixture_reconciles():
    parts = [LIVE[k] for k in ("pending_count", "in_progress_count", "completed_count",
                               "cancelled_count", "dismissed_count")]
    assert sum(parts) == LIVE["total_actions"] == 10801


def test_caption_numbers_all_go_through_fmt():
    # A marker formatter proves every one of the six numbers is passed through fmt.
    out = _node_dw207(f"M.statusBreakdownCaption({json.dumps(LIVE)}, (n) => '<' + n + '>')")
    assert re.findall(r"<(\d+)>", out) == ["10801", "2684", "0", "6181", "0", "1936"]


def test_caption_large_counts_grouped_en_us_under_other_locale():
    big = {k: 1234567 for k in LIVE}
    out = _node_dw207(f"M.statusBreakdownCaption({json.dumps(big)}, F.formatCount)")
    assert out.count("1,234,567") == 6 and "1.234.567" not in out


def test_missing_or_bad_counts_render_zero():
    out = _node_dw207("M.statusBreakdownCaption({total_actions: 5, pending_count: null, "
                "in_progress_count: undefined, completed_count: NaN}, F.formatCount)")
    assert out == ("5 actions: 0 pending, 0 in progress, 0 completed, "
                   "0 cancelled, 0 dismissed (read-only)")


def test_copy_module_stays_import_free():
    assert not re.search(r"^\s*import\s", _read_dw207(_COPY_dw207), re.M)


# ---------- component wiring ----------

def _summary_cards_src():
    src = _read_dw207(_AQ_dw207)
    start = src.index("function ActionSummaryCards()")
    end = src.index("const PAGE_SIZES", start)
    return src[start:end]


def test_component_imports_and_uses_helper_with_formatcount():
    src = _read_dw207(_AQ_dw207)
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
    css = _read_dw207(_CSS_dw207)
    m = re.search(r"\.kpi-row \+ \.action-status-breakdown \{([^}]*)\}", css)
    assert m, "missing .kpi-row + .action-status-breakdown rule"
    rule = m.group(1)
    assert "color" not in rule and "#" not in rule, "no new hues: inherit .kpi-caption iron"
    cap = re.search(r"\n\.kpi-caption \{([^}]*)\}", css).group(1)
    assert "#4D4D4D" in cap and "font-size: 12px" in cap and "white-space: normal" in cap
    assert _contrast("#4D4D4D", "#E8E8E8") >= 6.89  # 6.899 -> reported as 6.90:1
    assert _contrast("#4D4D4D", "#FFFFFF") >= 8.4


def test_brand_guard_dw207():
    banned = "lu" + "men"
    for p in (_COPY_dw207, _AQ_dw207, _CSS_dw207, os.path.abspath(__file__)):
        assert banned not in _read_dw207(p).lower(), p



# ======================================================================
# Section: test_action_status_dismissed_app206.py
# ======================================================================
"""BUG-APP-206: /api/actions returned HTTP 500 on live data.

1,936 Lakebase proactive_actions rows have status='dismissed', which was not in ActionStatus,
so response_model=list[ProactiveActionOut] validation failed for the whole list.
Fix: 'dismissed' is a readable legacy status; writes still reject it (BUG-DW-030 guard).

Project: Lakelink Fiber - Provable Resilience Intelligence
"""

import os
import sys
from datetime import datetime, timezone

import pytest
from pydantic import TypeAdapter, ValidationError

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
APP_SRC = os.path.join(REPO, "apps", "resilience-scorecard", "src")
UI_app206 = os.path.join(APP_SRC, "resilience_scorecard", "ui")
if APP_SRC not in sys.path:
    sys.path.insert(0, APP_SRC)

from resilience_scorecard.backend.models import (  # noqa: E402
    ActionQueueSummaryOut,
    ActionStatus,
    ActionStatusUpdate,
    ProactiveActionOut,
)
from resilience_scorecard.backend.services.mock_data import (  # noqa: E402
    generate_mock_action_summary,
)


def _row(status: str, i: int = 1) -> dict:
    now = datetime(2026, 11, 30, tzinfo=timezone.utc)
    return {
        "action_id": f"ACT-{i:05d}",
        "action_type": "dispatch_crew",
        "service_id": f"SVC-{i:05d}",
        "service_name": f"Service {i}",
        "risk_trigger": "hazard proximity",
        "priority": "high",
        "status": status,
        "assigned_to": None,
        "description": "test row",
        "resolution_notes": None,
        "created_at": now,
        "updated_at": now,
    }


def _read_app206(rel: str) -> str:
    with open(os.path.join(UI_app206, rel), encoding="utf-8") as f:
        return f.read()


# ---------- backend: read path ----------

def test_dismissed_is_a_status_value():
    assert ActionStatus("dismissed") is ActionStatus.DISMISSED


@pytest.mark.parametrize("status", ["pending", "in_progress", "completed", "cancelled", "dismissed"])
def test_proactive_action_out_accepts_every_live_status(status):
    assert ProactiveActionOut(**_row(status)).status.value == status


def test_list_response_validates_with_mixed_live_statuses():
    """Same validation FastAPI runs for response_model=list[ProactiveActionOut]."""
    rows = [_row(s, i) for i, s in enumerate(["completed", "pending", "dismissed", "dismissed"])]
    out = TypeAdapter(list[ProactiveActionOut]).validate_python(rows)
    assert [a.status.value for a in out].count("dismissed") == 2


def test_router_list_actions_returns_lakebase_dismissed_rows():
    from resilience_scorecard.backend import router as r

    class FakeLb:
        is_connected = True

        def list_actions(self, status_filter=None, priority_filter=None):
            rows = [_row("dismissed", 1), _row("pending", 2)]
            return [x for x in rows if not status_filter or x["status"] == status_filter]

    class NoCsql:
        is_available = False

    out = r.list_actions(lb=FakeLb(), csql=NoCsql(), status_filter="dismissed", priority_filter=None)
    TypeAdapter(list[ProactiveActionOut]).validate_python(out)
    assert [a["status"] for a in out] == ["dismissed"]


# ---------- backend: write path stays strict ----------

def test_status_update_still_rejects_dismissed():
    with pytest.raises(ValidationError):
        ActionStatusUpdate(status="dismissed")


def test_status_update_accepts_cancelled():
    assert ActionStatusUpdate(status="cancelled").status is ActionStatus.CANCELLED


# ---------- backend: summary ----------

def test_summary_model_has_dismissed_count_with_default():
    base = dict(total_actions=3, pending_count=1, in_progress_count=0, completed_count=1,
                cancelled_count=0, critical_pending=0)
    assert ActionQueueSummaryOut(**base).dismissed_count == 0
    assert ActionQueueSummaryOut(**base, dismissed_count=1).dismissed_count == 1


def test_mock_summary_counts_dismissed():
    s = generate_mock_action_summary([{"status": "dismissed", "priority": "high"}])
    assert s["dismissed_count"] == 1 and s["total_actions"] == 1


def test_lakebase_and_uc_summaries_count_dismissed():
    svc = os.path.join(APP_SRC, "resilience_scorecard", "backend", "services")
    for name in ("lakebase.py", "catalog_sql.py"):
        with open(os.path.join(svc, name), encoding="utf-8") as f:
            src = f.read()
        assert "status = 'dismissed'" in src and "dismissed_count" in src, name


# ---------- UI ----------

def test_ui_status_label_and_filter_words():
    assert 'dismissed: "Dismissed"' in _read_app206("lib/action-queue-copy.ts")
    assert 'dismissed: "dismissed"' in _read_app206("lib/action-queue-focus.ts")


def test_ui_filter_tab_and_type_include_dismissed():
    assert '"cancelled", "dismissed"].map' in _read_app206("components/actions/action-queue-table.tsx")
    assert '| "cancelled" | "dismissed";' in _read_app206("lib/api.ts")


def test_ui_dismissed_badge_matches_cancelled_treatment():
    """BUG-DW-206 superseded the shared look: cancelled keeps platinum; dismissed is covered in test_dismissed_status_ui_dw206."""
    css = _read_app206("styles/lakelink-theme.css")
    rule = "{ background: var(--lf-platinum); color: var(--lf-iron); border-color: var(--lf-platinum-shade); }"
    assert f".badge.cancelled {rule}" in css
    assert ".badge.dismissed {" in css


def test_no_row_action_buttons_for_dismissed():
    """Dismissed is terminal: only pending/in_progress rows render Start/Complete."""
    tsx = _read_app206("components/actions/action-queue-table.tsx")
    assert 'a.status === "dismissed"' not in tsx



# ======================================================================
# Section: test_actions_dw122.py
# ======================================================================
"""BUG-DW-122: /actions PROVISIONAL page note must sit UNDER the h2.

.section-header is display:flex; justify-content:space-between (no wrap), so a
note that is a direct child of .section-header renders beside the h2 and is
squeezed at 320px (SC 1.4.10, V4-KPI-COPY-SPEC S7.4). The fix wraps the h2 and
the note in a plain <div>, the same structure hazards.tsx already uses. The
global .section-header rule must not change.
"""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI_dw122 = os.path.join(ROOT, "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui")
ACTIONS = os.path.join(UI_dw122, "routes", "actions.tsx")
HAZARDS = os.path.join(UI_dw122, "routes", "hazards.tsx")
THEME = os.path.join(UI_dw122, "styles", "lakelink-theme.css")

_TAG = re.compile(r"<(/?)([A-Za-z][A-Za-z0-9.]*)((?:[^<>{}]|\{[^{}]*\})*?)(/?)>")


def _tree(src):
    """Return a list of nodes {tag, attrs, parent, children} from JSX source.

    JSX comments are stripped first. Raises if the tag tree is unbalanced.
    """
    src = re.sub(r"\{/\*.*?\*/\}", "", src, flags=re.S)
    root = {"tag": "#root", "attrs": "", "parent": None, "children": []}
    stack = [root]
    nodes = []
    for m in _TAG.finditer(src):
        closing, tag, attrs, selfclose = m.groups()
        if closing:
            if stack[-1]["tag"] != tag:
                raise AssertionError(f"unbalanced </{tag}> vs <{stack[-1]['tag']}>")
            stack.pop()
            continue
        node = {"tag": tag, "attrs": attrs, "parent": stack[-1], "children": []}
        stack[-1]["children"].append(node)
        nodes.append(node)
        if not selfclose:
            stack.append(node)
    return nodes


def _section_body(path, fn):
    src = open(path, encoding="utf-8").read()
    start = src.index(f"function {fn}")
    ret = src.index("return (", start)
    return src[ret:]


def _note(nodes):
    hits = [n for n in nodes if n["tag"] == "p" and "provisional-page-note" in n["attrs"]]
    assert len(hits) == 1, f"expected 1 provisional-page-note, got {len(hits)}"
    return hits[0]


def _assert_note_under_heading(path, fn):
    nodes = _tree(_section_body(path, fn))
    note = _note(nodes)
    wrapper = note["parent"]
    assert wrapper["tag"] == "div", f"note parent is <{wrapper['tag']}>"
    assert "section-header" not in wrapper["attrs"], "note is a direct .section-header child"
    assert "className" not in wrapper["attrs"], "wrapper should be a plain <div>"
    assert any(c["tag"] == "h2" for c in wrapper["children"]), "wrapper must also contain the h2"
    h2_idx = next(i for i, c in enumerate(wrapper["children"]) if c["tag"] == "h2")
    note_idx = wrapper["children"].index(note)
    assert h2_idx < note_idx, "note must follow the h2"
    header = wrapper["parent"]
    assert header["tag"] == "div" and "section-header" in header["attrs"], \
        "wrapper must sit inside .section-header"


def test_actions_note_inside_plain_div_with_h2():
    _assert_note_under_heading(ACTIONS, "ActionsPage")


def test_hazards_reference_structure_unchanged():
    _assert_note_under_heading(HAZARDS, "HazardExposurePage")


def test_actions_note_copy_and_role_unchanged():
    src = open(ACTIONS, encoding="utf-8").read()
    assert '<p role="note" className="provisional-page-note">' in src
    # BUG-DW-123: copy now comes from constants (byte-identity is checked in test_provisional_dw123.py).
    assert "<strong>{PROVISIONAL_NOTE_LEAD}</strong>{PROVISIONAL_NOTE_BODY}" in src
    assert "showNote && (" in src


def test_section_header_rule_not_changed_globally():
    css = open(THEME, encoding="utf-8").read()
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    m = re.search(r"(?m)^\.section-header\s*\{([^}]*)\}", css)
    assert m, ".section-header base rule missing"
    body = m.group(1)
    assert "display: flex" in body or "display:flex" in body
    assert "space-between" in body
    assert "flex-wrap" not in body, "do not change .section-header globally (BUG-DW-122)"


def test_tree_scanner_known_answer():
    bad = 'function X() { return (<div className="section-header"><h2>T</h2>' \
          '<p role="note" className="provisional-page-note">n</p></div>); }'
    nodes = _tree(bad[bad.index("return ("):])
    note = _note(nodes)
    assert "section-header" in note["parent"]["attrs"]


def test_no_oldbrand_in_actions():
    assert "lu" "men" not in open(ACTIONS, encoding="utf-8").read().lower()



# ======================================================================
# Section: test_dismissed_status_ui_dw206.py
# ======================================================================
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

REPO_dw206 = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
APP_SRC_dw206 = os.path.join(REPO_dw206, "apps", "resilience-scorecard", "src")
PKG = os.path.join(APP_SRC_dw206, "resilience_scorecard")
UI_dw206 = os.path.join(PKG, "ui")
if APP_SRC_dw206 not in sys.path:
    sys.path.insert(0, APP_SRC_dw206)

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


def _read_dw206(path: str) -> str:
    with open(os.path.join(PKG, path), encoding="utf-8") as f:
        return f.read()


def _ui(rel: str) -> str:
    return _read_dw206(os.path.join("ui", rel))


# ---------- WCAG contrast helpers ----------

def _lum_dw206(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    chans = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in chans]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast_dw206(a: str, b: str) -> float:
    la, lb = sorted((_lum_dw206(a), _lum_dw206(b)), reverse=True)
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
    assert _contrast_dw206("#000000", "#FFFFFF") == pytest.approx(21.0, abs=0.01)
    assert _contrast_dw206("#777777", "#FFFFFF") == pytest.approx(4.48, abs=0.01)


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
    assert _contrast_dw206(iron, "#FFFFFF") >= 4.5
    # outline: dashed iron vs both zebra row colours (WCAG 1.4.11)
    assert _contrast_dw206(iron, "#FFFFFF") >= 3.0
    assert _contrast_dw206(iron, platinum) >= 3.0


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
    assert "dismissed_count" in _read_dw206(path)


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
        assert banned not in _read_dw206(rel).lower(), rel
    with open(__file__, encoding="utf-8") as f:
        assert banned not in f.read().lower().replace('"lu" + "men"', "")
