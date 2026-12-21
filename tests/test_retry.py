"""Consolidated tests: retry (P379). Merged from 3 modules: test_retry_feedback.py, test_retry_focus_dw178.py, test_retry_focus_qa171.py."""


# ======================================================================
# Section: test_retry_feedback.py
# ======================================================================
"""BUG-DW-105: /topology Retry focus, feedback, in-flight guard, persistent status region.

Pure helpers in ui/lib/topology-data-state.ts are evaluated with Node (>= 22.18 strips
TS types). JSX wiring in routes/topology.tsx is checked statically (no npm on serverless).
Project: Lakelink Fiber - Provable Resilience Intelligence
"""

import json
import os
import re
import shutil
import subprocess

import pytest

UI = os.path.abspath(os.path.join(
    os.path.dirname(__file__), os.pardir, "apps", "resilience-scorecard", "src",
    "resilience_scorecard", "ui"))
_LIB = os.path.join(UI, "lib", "topology-data-state.ts")
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="node not installed")


def _read(*parts):
    with open(os.path.join(UI, *parts), encoding="utf-8") as f:
        return f.read()


def _node(body):
    """Run an ES module body with `m` = the real TS module; body must set `out`."""
    js = (f"import * as m from {json.dumps('file://' + _LIB)};\nlet out;\n{body}\n"
          "process.stdout.write(JSON.stringify(out));")
    r = subprocess.run([NODE, "--input-type=module", "-e", js],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# --- stillUnavailableMsg --------------------------------------------------

@needs_node
def test_still_unavailable_msg_format():
    """The message includes HH:MM in 24h format."""
    out = _node("out = m.stillUnavailableMsg(new Date(2026, 9, 28, 14, 5));")
    assert out == "Path data is still unavailable. Last checked 14:05."  # BUG-DW-111 item 5


@needs_node
def test_still_unavailable_msg_midnight():
    out = _node("out = m.stillUnavailableMsg(new Date(2026, 0, 1, 0, 0));")
    assert out == "Path data is still unavailable. Last checked 00:00."


@needs_node
def test_still_unavailable_msg_single_digit_hour():
    out = _node("out = m.stillUnavailableMsg(new Date(2026, 0, 1, 9, 7));")
    assert out == "Path data is still unavailable. Last checked 09:07."


# --- RETRYING_LABEL exported ----------------------------------------------

@needs_node
def test_retrying_label_exported():
    out = _node("out = m.RETRYING_LABEL;")
    assert out == "Retrying\u2026"


# --- JSX wiring: PathTraceBanner non-live block (static) ------------------

def _get_topology_src():
    return _read("routes", "topology.tsx")


def test_banner_accepts_busy_prop():
    src = _get_topology_src()
    assert "busy?: boolean;" in src
    assert "busy = false," in src


def test_banner_accepts_retry_feedback_prop():
    src = _get_topology_src()
    assert "retryFeedback?: string | null;" in src
    assert "retryFeedback = null," in src


def test_banner_accepts_banner_ref_prop():
    src = _get_topology_src()
    # P297: React 18 RefObject<T> already allows null in .current; the | null form is not
    # assignable to the div ref prop under @types/react 18.3 (tsc TS2322).
    assert "bannerRef?: React.RefObject<HTMLDivElement>;" in src


def test_nonlive_banner_has_aria_busy():
    """The non-live block sets aria-busy={busy || undefined} on the container."""
    src = _get_topology_src()
    # Find the non-live block
    start = src.index("if (nonLiveMessage) {")
    end = src.index("// V4-KPI-COPY-SPEC", start)
    block = src[start:end]
    assert "aria-busy={busy || undefined}" in block


def test_nonlive_banner_has_tabindex_minus1():
    """The non-live container has tabIndex={-1} for programmatic focus."""
    src = _get_topology_src()
    start = src.index("if (nonLiveMessage) {")
    end = src.index("// V4-KPI-COPY-SPEC", start)
    block = src[start:end]
    assert "tabIndex={-1}" in block


def test_nonlive_banner_has_ref():
    """The non-live container has ref={bannerRef}."""
    src = _get_topology_src()
    start = src.index("if (nonLiveMessage) {")
    end = src.index("// V4-KPI-COPY-SPEC", start)
    block = src[start:end]
    assert "ref={bannerRef}" in block


def test_retry_button_aria_disabled_when_busy():
    """The Retry button uses aria-disabled (not disabled) when busy, with a click guard."""
    src = _get_topology_src()
    start = src.index("if (nonLiveMessage) {")
    end = src.index("// V4-KPI-COPY-SPEC", start)
    block = src[start:end]
    assert "aria-disabled={busy || undefined}" in block
    assert "onClick={busy ? undefined : onRetry}" in block


def test_retry_button_shows_retrying_label_when_busy():
    """The Retry button shows RETRYING_LABEL when busy."""
    src = _get_topology_src()
    start = src.index("if (nonLiveMessage) {")
    end = src.index("// V4-KPI-COPY-SPEC", start)
    block = src[start:end]
    assert "{busy ? RETRYING_LABEL : RETRY_LABEL}" in block


def test_display_message_uses_retry_feedback():
    """The non-live block shows retryFeedback over the static message when set."""
    src = _get_topology_src()
    assert "const displayMessage = retryFeedback ?? nonLiveMessage;" in src
    assert "{displayMessage}" in src


def test_nonlive_banner_no_role_status_inline():
    """The visible banner div no longer has role=status (moved to persistent sr-only region)."""
    src = _get_topology_src()
    start = src.index("if (nonLiveMessage) {")
    end = src.index("// V4-KPI-COPY-SPEC", start)
    block = src[start:end]
    # Should NOT have role="status" on the banner div
    assert 'role="status"' not in block


def test_live_banner_no_role_status_inline():
    """The live banner div also no longer has inline role=status."""
    src = _get_topology_src()
    # The live div now has ref and tabIndex but no role
    assert '<div className="path-trace-banner" ref={bannerRef} tabIndex={-1}>' in src


# --- Persistent sr-only status region (issue 4) --------------------------

def test_persistent_status_region_mounted():
    """A persistent sr-only role=status region is mounted when tracedServiceId is set."""
    src = _get_topology_src()
    # Find the persistent region
    assert 'BUG-DW-105: persistent sr-only status region' in src
    idx = src.index('BUG-DW-105: persistent sr-only status region')
    block = src[idx:idx+500]
    assert 'role="status"' in block
    assert 'aria-live="polite"' in block
    assert 'aria-atomic="true"' in block
    assert 'className="sr-only"' in block


def test_persistent_region_shows_retrying_when_busy():
    """The persistent region shows RETRYING_LABEL when retryBusy is true.
    BUG-DW-112 (b): the region passes the real retryBusy to traceStatusText, which returns
    RETRYING_LABEL first (priority pinned in test_topology_dw112)."""
    src = _get_topology_src()
    idx = src.index('BUG-DW-105: persistent sr-only status region')
    block = src[idx:src.index('</div>', idx)]
    assert "busy: retryBusy," in block
    assert "traceStatusText({" in block


def test_persistent_region_shows_retry_feedback():
    """The persistent region shows retryFeedback when set (BUG-DW-112 (b): via traceStatusText)."""
    src = _get_topology_src()
    idx = src.index('BUG-DW-105: persistent sr-only status region')
    block = src[idx:src.index('</div>', idx)]
    assert "retryFeedback," in block
    assert "retryFeedback: null" not in block


# --- TopologyPage state and effects (issue 1, 3) --------------------------

def test_retry_busy_state_declared():
    src = _get_topology_src()
    assert "const [retryBusy, setRetryBusy] = useState(false);" in src


def test_retry_feedback_state_declared():
    src = _get_topology_src()
    assert 'const [retryFeedback, setRetryFeedback] = useState<string | null>(null);' in src


def test_retry_count_ref_declared():
    src = _get_topology_src()
    assert "const retryCountRef = useRef(0);" in src


def test_banner_focus_ref_declared():
    src = _get_topology_src()
    assert "const bannerFocusRef = useRef<HTMLDivElement | null>(null);" in src


def test_prev_trace_mode_ref_declared():
    src = _get_topology_src()
    assert 'const prevTraceModeRef = useRef<TraceBannerMode>("pending");' in src


def test_reset_effect_clears_retry_state():
    """When tracedServiceId changes, retryBusy/retryFeedback/retryCountRef reset."""
    src = _get_topology_src()
    # Find the reset effect
    reset_idx = src.index("BUG-DW-105: also reset retry tracking")
    block = src[reset_idx:reset_idx+300]
    assert "setRetryBusy(false)" in block
    assert "setRetryFeedback(null)" in block
    assert "retryCountRef.current = 0" in block
    assert 'prevTraceModeRef.current = "pending"' in block


def test_fetch_effect_sets_busy_on_retry():
    """The fetch effect sets retryBusy=true when isRetry is true."""
    src = _get_topology_src()
    assert "const isRetry = retryCountRef.current > 0;" in src
    assert "if (isRetry) setRetryBusy(true);" in src


def test_fetch_effect_sets_feedback_on_repeat_failure():
    """On retry failure, stillUnavailableMsg is called."""
    src = _get_topology_src()
    assert "setRetryFeedback(stillUnavailableMsg(new Date()));" in src


def test_focus_management_effect_exists():
    """Focus effect moves focus to banner after retry success."""
    src = _get_topology_src()
    assert 'BUG-DW-105: move focus to the banner container after a successful retry' in src
    idx = src.index('BUG-DW-105: move focus to the banner container')
    block = src[idx:idx+700]
    assert 'prev === "unavailable"' in block
    assert 'traceMode === "live"' in block
    assert 'traceMode === "not_found"' in block
    assert "retryCountRef.current > 0" in block
    assert "bannerFocusRef.current?.focus()" in block


def test_retry_handler_increments_ref():
    """The onRetry handler increments retryCountRef before bumping traceRetry."""
    src = _get_topology_src()
    assert "retryCountRef.current += 1; setTraceRetry" in src


def test_banner_render_passes_new_props():
    """PathTraceBanner render passes busy, retryFeedback, bannerRef."""
    src = _get_topology_src()
    assert "busy={retryBusy}" in src
    assert "retryFeedback={retryFeedback}" in src
    assert "bannerRef={bannerFocusRef}" in src


# --- CSS rules (static) --------------------------------------------------

def test_css_retry_aria_disabled():
    css = open(os.path.join(UI, "styles", "lakelink-theme.css"), encoding="utf-8").read()
    assert ".path-trace-retry[aria-disabled]" in css
    assert "opacity: 0.6" in css
    assert "pointer-events: none" in css


def test_css_banner_nodata_focus_visible():
    # BUG-DW-111 item 6: the duplicate hardcoded rule is gone; the global
    # [tabindex]:focus-visible ring (var(--lf-dark-teal)) covers the banner.
    css = open(os.path.join(UI, "styles", "lakelink-theme.css"), encoding="utf-8").read()
    assert re.search(r"\[tabindex\]:focus-visible\s*\{\s*outline: 2px solid var\(--lf-dark-teal\)", css)
    assert not re.search(r"(?m)^\.path-trace-banner-nodata:focus-visible\s*\{", css)


def test_css_tabular_nums_on_busy():
    # BUG-DW-111 item 6: tabular-nums applies unconditionally (timestamp shows while NOT busy)
    css = open(os.path.join(UI, "styles", "lakelink-theme.css"), encoding="utf-8").read()
    m = re.search(r"(?m)^\.path-trace-unavailable\s*\{([^}]*)\}", css)
    assert m and "font-variant-numeric: tabular-nums" in m.group(1)
    assert ".path-trace-banner-nodata[aria-busy" not in css


def test_css_forced_colors_disabled():
    css = open(os.path.join(UI, "styles", "lakelink-theme.css"), encoding="utf-8").read()
    idx = css.index("BUG-DW-105")
    block = css[idx:idx+600]
    assert "GrayText" in block


# --- Branding guard -------------------------------------------------------

def test_no_customer_real_name():
    for parts in (("lib", "topology-data-state.ts"), ("routes", "topology.tsx")):
        assert "lumen" not in _read(*parts).lower()



# ======================================================================
# Section: test_retry_focus_dw178.py
# ======================================================================
"""BUG-DW-178: error-boundary Retry must not drop focus to <body> (WCAG 2.4.3, 3.2.1).

All 9 react-error-boundary fallbacks now use the shared components/ui/retry-boundary.tsx,
which focuses the new Retry button after a repeat failure, or the boundary container after a
successful retry, and never moves focus on a first error or a resetKeys-driven reset.

Negative check: these tests fail on f6074e6 (9 bare onClick={resetErrorBoundary}, no shared component).
"""
import os
import re
from pathlib import Path

import pytest

REPO = Path(os.environ.get("PRI_REPO", Path(__file__).resolve().parents[1]))
UI_dw178 = REPO / "apps/resilience-scorecard/src/resilience_scorecard/ui"
COMPONENT = UI_dw178 / "components/ui/retry-boundary.tsx"
CSS = UI_dw178 / "styles/lakelink-theme.css"

SITES = {
    "routes/conduits.tsx": 1,
    "components/actions/action-queue-table.tsx": 1,
    "components/dashboard/product-catalog.tsx": 1,
    "components/dashboard/scorecard-header.tsx": 1,
    "components/dashboard/service-table.tsx": 1,
    "components/hazards/hazard-crosswalk-kpis.tsx": 1,
    "components/hazards/hazard-crosswalk-table.tsx": 1,
    "components/hazards/hazard-kpi-row.tsx": 1,
    "components/hazards/hazard-summary-table.tsx": 1,
}


def strip_comments(src: str) -> str:
    src = re.sub(r"\{/\*.*?\*/\}", "", src, flags=re.S)
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    return re.sub(r"(?<![:\w\"'])//[^\n]*", "", src)


def read(rel: str) -> str:
    return strip_comments((UI_dw178 / rel).read_text())


@pytest.mark.parametrize("rel,count", sorted(SITES.items()))
def test_site_uses_shared_retry_boundary(rel, count):
    src = read(rel)
    assert 'from "@/components/ui/retry-boundary"' in src
    assert len(re.findall(r"<RetryBoundary\b", src)) == count
    assert "{retryButton}" in src
    # The shared component owns ErrorBoundary + Suspense for these sites.
    assert "react-error-boundary" not in src
    assert "<ErrorBoundary" not in src


def test_no_bare_reset_error_boundary_anywhere():
    offenders = []
    for p in UI_dw178.rglob("*.tsx"):
        if p == COMPONENT:
            continue
        if re.search(r"onClick=\{resetErrorBoundary\}", strip_comments(p.read_text())):
            offenders.append(str(p.relative_to(UI_dw178)))
    assert offenders == []


def test_component_retry_pending_guard():
    src = strip_comments(COMPONENT.read_text())
    assert 'tabIndex={-1} className="retry-focus-target"' in src
    assert "retryPendingRef = useRef(false)" in src
    # BUG-QA-171: decisions moved to lib/retry-focus.ts (behaviour-tested in test_retry_focus_qa171.py).
    # Pending is set only by the user's Retry click, then the boundary resets.
    assert re.search(r"onClick=\{\(\) => \{\s*markRetryPending\(retryPendingRef\);\s*onRetry\(\);", src)
    # resetKeys resets (filter changes) never steal focus.
    assert "handleBoundaryReset(retryPendingRef, details.reason)" in src
    # Repeat failure: new Retry button focuses itself only when pending.
    assert "focusRetryButtonIfPending(retryPendingRef, buttonRef.current, containerRef.current, document)" in src
    # Success: probe inside Suspense focuses the container on the next frame.
    assert re.search(r"if \(!shouldScheduleRetryFocus\(retryPendingRef\)\) return;", src)
    assert "requestAnimationFrame" in src and "cancelAnimationFrame" in src
    assert "focusContainerAfterRetry(retryPendingRef, containerRef.current, document)" in src
    assert re.search(r"<Suspense fallback=\{loading\}>\s*<RetryFocusProbe", src)
    # No new live regions.
    assert "role=" not in src and "aria-live" not in src
    assert 'className="btn btn-outline"' in src and ">\n      Retry\n    </button>" in src


def test_roles_and_copy_preserved():
    assert 'role={announce ? "alert" : undefined}' in read("routes/conduits.tsx")
    for rel, copy in [
        ("components/dashboard/product-catalog.tsx", "Failed to load product catalog"),
        ("components/dashboard/scorecard-header.tsx", "Failed to load summary"),
        ("components/dashboard/service-table.tsx", "Failed to load service scores"),
        ("components/hazards/hazard-crosswalk-kpis.tsx", "Failed to load crosswalk summary"),
        ("components/hazards/hazard-crosswalk-table.tsx", "Failed to load crosswalk data"),
        ("components/hazards/hazard-kpi-row.tsx", "Failed to load hazard summary"),
        ("components/hazards/hazard-summary-table.tsx", "Failed to load hazard data"),
        ("components/actions/action-queue-table.tsx", "{ACTION_QUEUE_LOAD_ERROR}"),
    ]:
        src = read(rel)
        assert copy in src, rel
        assert 'role="alert"' in src, rel


def test_focus_ring_css():
    css = CSS.read_text()
    assert re.search(r"\.retry-focus-target:focus-visible \{\s*outline: 2px solid var\(--lf-dark-teal\);", css)
    assert ".retry-focus-target:focus-visible { outline-color: Highlight; }" in css


def test_lakelink_copy_only():
    assert "lumen" not in COMPONENT.read_text().lower()



# ======================================================================
# Section: test_retry_focus_qa171.py
# ======================================================================
"""BUG-QA-171: behavioural tests for RetryBoundary focus (follow-up to BUG-DW-178).

The focus decisions moved out of components/ui/retry-boundary.tsx into the pure module
lib/retry-focus.ts. These tests EXECUTE that module with Node (--experimental-strip-types;
no npm registry on serverless, so no React/jsdom) against a fake DOM with real
contains()/activeElement semantics, driving the same call sequence the component uses:

  click Retry  -> markRetryPending -> ErrorBoundary onReset -> handleBoundaryReset(reason)
  re-error     -> new RetryButton effect -> focusRetryButtonIfPending(flag, btn, container, document)
  success      -> RetryFocusProbe effect -> shouldScheduleRetryFocus -> rAF ->
                  focusContainerAfterRetry(flag, container, document)

The 4 QA cases + the late-resolve edge case (user moved focus outside while loading) +
StrictMode double effect. A wiring test pins the component to these helpers, so a refactor
that keeps strings but drops a helper call fails here.

Negative check: fails on 1e73b1d (no lib/retry-focus.ts; probe had no late-resolve guard).
Project: Lakelink Fiber - Provable Resilience Intelligence
"""

import json
import os
import re
import shutil
import subprocess
import tempfile

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
UI_qa171 = os.path.join(ROOT, "apps", "resilience-scorecard", "src", "resilience_scorecard", "ui")
LIB = os.path.join(UI_qa171, "lib", "retry-focus.ts")
COMPONENT_qa171 = os.path.join(UI_qa171, "components", "ui", "retry-boundary.tsx")

# Fake DOM + a harness that mirrors the component's lifecycle using the real module.
HARNESS = r"""
import * as F from './m.ts';

class El {
  constructor(doc, name, parent = null) { this.doc = doc; this.name = name; this.parent = parent; this.attached = true; }
  contains(o) { for (let n = o; n; n = n.parent) { if (n === this) return true; } return false; }
  focus() { if (this.attached) this.doc.activeElement = this; }
  remove() { this.attached = false; if (this.doc.activeElement === this) this.doc.activeElement = this.doc.body; }
}
function world() {
  const doc = { activeElement: null, body: null };
  doc.body = new El(doc, 'body');
  doc.activeElement = doc.body;
  const container = new El(doc, 'container', doc.body);
  const outside = new El(doc, 'outside-link', doc.body);
  const frames = [];
  const raf = (cb) => { frames.push(cb); return frames.length; };
  const flush = () => { while (frames.length) frames.shift()(); };
  const flag = { current: false };
  let button = null;
  const api = {
    doc, container, outside, flag,
    get button() { return button; },
    // Fallback renders a new Retry button; its mount effect runs.
    mountFallback() {
      button = new El(doc, 'retry-button', container);
      F.focusRetryButtonIfPending(flag, button, container, doc);
    },
    // User clicks Retry: flag set, then resetErrorBoundary unmounts the fallback.
    clickRetry() {
      button.focus();
      F.markRetryPending(flag);
      F.handleBoundaryReset(flag, 'imperative-api');
      button.remove();
    },
    resetKeys() { F.handleBoundaryReset(flag, 'keys'); if (button) button.remove(); },
    // Children resolved: RetryFocusProbe effect (optionally StrictMode mount/unmount/mount).
    resolve({ strict = false } = {}) {
      const effect = () => F.shouldScheduleRetryFocus(flag) ? raf(() => F.focusContainerAfterRetry(flag, container, doc)) : 0;
      let id = effect();
      if (strict && id) { frames.splice(id - 1, 1); id = effect(); }
      else if (strict) { effect(); }
    },
    flush,
    active() { return doc.activeElement.name; },
  };
  return api;
}

const out = {};

// 1. First error: focus must not move (user is wherever they were).
{ const w = world(); w.outside.focus(); w.mountFallback();
  out.first_error = { active: w.active(), pending: w.flag.current }; }

// 1b. First error while focus is on body: still no move.
{ const w = world(); w.mountFallback(); out.first_error_body = w.active(); }

// 2. Retry -> re-error: the NEW Retry button takes focus.
{ const w = world(); w.mountFallback(); const old = w.button; w.clickRetry();
  const afterClick = w.active(); w.mountFallback();
  out.retry_reerror = { afterClick, active: w.active(), isNew: w.button !== old, pending: w.flag.current }; }

// 3. Retry -> success: container takes focus on the next frame, not synchronously.
{ const w = world(); w.mountFallback(); w.clickRetry(); w.resolve();
  const beforeFrame = w.active(); w.flush();
  out.retry_success = { beforeFrame, active: w.active(), pending: w.flag.current }; }

// 4. resetKeys change (e.g. filter) after an error: no focus move on resolve.
{ const w = world(); w.mountFallback(); w.outside.focus(); w.resetKeys(); w.resolve(); w.flush();
  out.reset_keys = w.active(); }

// 4b. Retry clicked, then a resetKeys change before resolve: keys win, no focus move.
{ const w = world(); w.mountFallback(); w.clickRetry(); w.resetKeys(); w.resolve(); w.flush();
  out.retry_then_keys = { active: w.active(), pending: w.flag.current }; }

// 5. Late resolve: user moved focus OUTSIDE while loading -> focus left alone, flag consumed.
{ const w = world(); w.mountFallback(); w.clickRetry(); w.outside.focus(); w.resolve(); w.flush();
  out.late_resolve_moved = { active: w.active(), pending: w.flag.current }; }

// 5b. Late re-error after user moved outside -> new Retry button does not steal focus.
{ const w = world(); w.mountFallback(); w.clickRetry(); w.outside.focus(); w.mountFallback();
  out.late_reerror_moved = { active: w.active(), pending: w.flag.current }; }

// 5c. Focus moved to the container itself (inside) during load -> still focuses container.
{ const w = world(); w.mountFallback(); w.clickRetry(); w.container.focus(); w.resolve(); w.flush();
  out.inside_ok = w.active(); }

// 6. StrictMode double effect still focuses exactly once, and a later resolve does nothing.
{ const w = world(); w.mountFallback(); w.clickRetry(); w.resolve({ strict: true }); w.flush();
  const first = w.active(); w.outside.focus(); w.resolve(); w.flush();
  out.strict = { first, second: w.active() }; }

// 7. Initial load success with no Retry: nothing scheduled.
{ const w = world(); w.resolve(); out.initial_scheduled = F.shouldScheduleRetryFocus(w.flag); w.flush(); out.initial = w.active(); }

// Pure guard known answers.
{ const w = world();
  out.guard = {
    body: F.userMovedFocusAway(w.doc, w.container),
    nullDoc: F.userMovedFocusAway(null, w.container),
    self: (w.container.focus(), F.userMovedFocusAway(w.doc, w.container)),
    outside: (w.outside.focus(), F.userMovedFocusAway(w.doc, w.container)),
    noContainer: F.userMovedFocusAway(w.doc, null),
  }; }

console.log(JSON.stringify(out));
"""


def _read_qa171(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


@pytest.fixture(scope="module")
def run():
    assert os.path.exists(LIB), "lib/retry-focus.ts missing"
    node = shutil.which("node")
    if not node:
        pytest.skip("node not available")
    d = tempfile.mkdtemp()
    shutil.copy(LIB, os.path.join(d, "m.ts"))
    main = os.path.join(d, "main.ts")
    with open(main, "w") as f:
        f.write(HARNESS)
    r = subprocess.run([node, "--experimental-strip-types", "--no-warnings", main],
                       capture_output=True, text=True, timeout=20)
    if r.returncode != 0 and "strip-types" in r.stderr:
        pytest.skip("node lacks --experimental-strip-types")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip())


def test_first_error_does_not_move_focus(run):
    assert run["first_error"] == {"active": "outside-link", "pending": False}
    assert run["first_error_body"] == "body"


def test_retry_then_reerror_focuses_new_retry_button(run):
    r = run["retry_reerror"]
    assert r["afterClick"] == "body"  # old button unmounted: the bug DW-178 fixed
    assert r == {"afterClick": "body", "active": "retry-button", "isNew": True, "pending": False}


def test_retry_then_success_focuses_container_next_frame(run):
    assert run["retry_success"] == {"beforeFrame": "body", "active": "container", "pending": False}


def test_reset_keys_never_moves_focus(run):
    assert run["reset_keys"] == "outside-link"
    assert run["retry_then_keys"] == {"active": "body", "pending": False}


def test_late_resolve_respects_user_focus(run):
    assert run["late_resolve_moved"] == {"active": "outside-link", "pending": False}
    assert run["late_reerror_moved"] == {"active": "outside-link", "pending": False}
    assert run["inside_ok"] == "container"


def test_strict_mode_focuses_once(run):
    assert run["strict"] == {"first": "container", "second": "outside-link"}


def test_initial_load_schedules_nothing(run):
    assert run["initial_scheduled"] is False
    assert run["initial"] == "body"


def test_guard_known_answers(run):
    assert run["guard"] == {"body": False, "nullDoc": False, "self": False, "outside": True, "noContainer": True}


def test_component_wires_helpers():
    src = _read_qa171(COMPONENT_qa171)
    assert 'from "@/lib/retry-focus"' in src
    assert "handleBoundaryReset(retryPendingRef, details.reason)" in src
    assert re.search(r"onClick=\{\(\) => \{\s*markRetryPending\(retryPendingRef\);\s*onRetry\(\);", src)
    assert "focusRetryButtonIfPending(retryPendingRef, buttonRef.current, containerRef.current, document)" in src
    assert re.search(r"if \(!shouldScheduleRetryFocus\(retryPendingRef\)\) return;\s*const frame = requestAnimationFrame\(\(\) => \{\s*focusContainerAfterRetry\(retryPendingRef, containerRef\.current, document\);", src)
    # No inline flag writes or direct .focus() left in the component: all decisions go through the lib.
    assert "retryPendingRef.current =" not in src
    assert ".focus()" not in src


def test_lib_is_pure_and_on_brand():
    src = _read_qa171(LIB)
    assert "from \"react\"" not in src and "from 'react'" not in src
    assert "Lakelink Fiber" in src
    banned = "lu" + "men"
    assert banned not in src.lower() and banned not in _read_qa171(COMPONENT_qa171).lower()
