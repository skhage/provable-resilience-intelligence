/**
 * Lakelink Fiber — Proactive Action Queue Table
 * Shows pending/in-progress actions with status update buttons.
 * State is persisted in Lakebase Postgres.
 */
import { useState, useCallback, useEffect, useRef, useTransition, Fragment } from "react";
import { QueryErrorResetBoundary } from "@tanstack/react-query";
import { RetryBoundary } from "@/components/ui/retry-boundary";
import { Skeleton } from "@/components/ui/skeleton";
import { LoadingRegion } from "@/components/ui/loading-region";
import {
  useListActionsSuspense,
  useGetActionSummarySuspense,
  useUpdateActionStatus,
  useV4Kpis,
  useGetMrcProtected,
} from "@/lib/api";
import { InfoTooltip } from "@/components/ui/info-tooltip";
import { formatMonthlyUsd } from "@/lib/v4-delta-format";
import { formatCount } from "@/lib/bb-srlg-disclosure";
import { useQueryClient } from "@tanstack/react-query";
import selector from "@/lib/selector";
import {
  Shuffle,
  Wrench,
  Mail,
  AlertTriangle,
  Scissors,
  HelpCircle,
  ChevronDown,
  ChevronUp,
  MapPin,
  X,
  type LucideIcon,
} from "lucide-react";
import { HazardTypeCell, severityBadgeClass, severityLabel } from "@/components/hazards";
import {
  pageWindow,
  queueResultMessage,
  viewKey,
  pickFocusTarget,
  idsAfter,
  paginationSummary,
  pageBoundary,
  withInFlight,
  withoutInFlight,
  focusRequestFor,
  type FocusContext,
} from "@/lib/action-queue-focus";
import {
  statusLabel,
  statusToast,
  actionTypeLabel,
  formatHazardTime,
  actionKpiSkeletonCount,
  ACTION_QUEUE_LOAD_ERROR,
  priorityLabel,
  priorityAria,
  priorityBadgeClass,
  statusBreakdownCaption,
} from "@/lib/action-queue-copy";

/** Lucide icon per action type — brand guide §6: 1.5px stroke, 16px inline */
const ICON_PROPS = { size: 16, strokeWidth: 1.5, "aria-hidden": true as const } as const;

const ACTION_TYPE_ICONS: Record<string, LucideIcon> = {
  reroute: Shuffle,
  dispatch: Wrench,
  dispatch_crew: Wrench,
  notify: Mail,
  notify_customer: Mail,
  escalate_noc: AlertTriangle,
  preposition_splice: Scissors,
};

/** V4-KPI-COPY-SPEC §1 definition (verbatim; tooltip + README). */
const MRC_PROTECTED_DEFINITION =
  "Monthly recurring charge of distinct services with at least one completed proactive action. Each service is counted once.";

// BUG-DW-130: formatMonthlyUsd lives in @/lib/v4-delta-format (branch on the
// rounded value, so $999,500+ reads $1.0M, never $1000K).

/**
 * P36-APP-V4-MRC-PROTECTED-KPI: 5th Action Queue card, after Completed.
 * Source: mv_mrc_protected_v4_candidate (distinct service_id, never summed per action).
 * Null / error / zero: render nothing (never $0).
 * Pending: same-size decorative skeleton card (BUG-DW-092) so the other 4
 * cards in the auto-fit .kpi-row do not resize when the value arrives.
 */
function MrcProtectedCard() {
  const { data, isError, isPending } = useGetMrcProtected(true);
  if (isPending) {
    return (
      <div className="kpi-card kpi-card-skeleton" aria-hidden="true">
        <Skeleton className="kpi-skel-label" />
        <Skeleton className="kpi-skel-value" />
        <Skeleton className="kpi-skel-caption" />
      </div>
    );
  }
  if (isError || !data || !(data.mrc_protected_usd > 0) || !(data.services_protected > 0)) {
    return null;
  }
  const [value, spoken] = formatMonthlyUsd(data.mrc_protected_usd);
  const services = data.services_protected.toLocaleString("en-US");
  const share = (data.mrc_share * 100).toFixed(1);
  return (
    <div className="kpi-card success"
         role="group"
         aria-label={`MRC Protected: ${spoken} per month across ${services} services with at least one completed action`}>
      <div className="kpi-label kpi-label-row">
        <span>MRC Protected</span>
        <InfoTooltip label="About MRC Protected" text={MRC_PROTECTED_DEFINITION} />
      </div>
      <div className="kpi-value">
        {value}<span className="kpi-sub">/mo</span>
      </div>
      {/* BUG-DW-093 (3): the middle dot is visual only; screen readers read
          "4,625 services 57.8% of MRC", never "dot". The spaces stay OUTSIDE
          the hidden span so the spoken text never runs together
          ("services57.8%"). */}
      <div className="kpi-caption">
        {services} services{" "}<span aria-hidden="true">·</span>{" "}{share}% of MRC
      </div>
    </div>
  );
}

function ActionSummaryCards() {
  const { data: summary } = useGetActionSummarySuspense(selector());
  const v4Kpis = useV4Kpis();
  // BUG-DW-137: §6.4 counts use thousands separators in both the value and the aria-label
  // (3159 -> 3,159). Unconditional, like /conduits; the MRC card keeps its own formatter.
  const criticalPending = formatCount(summary.critical_pending);
  const pendingCount = formatCount(summary.pending_count);
  const inProgressCount = formatCount(summary.in_progress_count);
  const completedCount = formatCount(summary.completed_count);
  // BUG-DW-207: the cards show 3 of the 5 status counts, so a plain-text caption under the
  // row lists all five plus the total and the queue reconciles. It is shown in both v3 and v4
  // modes (the v3 freeze is lifted, directive 5). It is not role=status, so it is not
  // announced on every refetch, and it follows the cards in DOM order.
  const breakdown = statusBreakdownCaption(summary, formatCount);

  return (
    <>
    <div className="kpi-row">
      <div className="kpi-card critical"
           role="group" aria-label={`Critical Pending: ${criticalPending}`}>
        <div className="kpi-label">Critical Pending</div>
        <div className="kpi-value">{criticalPending}</div>
      </div>
      <div className="kpi-card warning"
           role="group" aria-label={`Total Pending: ${pendingCount}`}>
        <div className="kpi-label">Total Pending</div>
        <div className="kpi-value">{pendingCount}</div>
      </div>
      <div className="kpi-card"
           role="group" aria-label={`In Progress: ${inProgressCount}`}>
        <div className="kpi-label">In Progress</div>
        <div className="kpi-value">{inProgressCount}</div>
      </div>
      <div className="kpi-card success"
           role="group" aria-label={`Completed: ${completedCount}`}>
        <div className="kpi-label">Completed</div>
        <div className="kpi-value">{completedCount}</div>
      </div>
      {v4Kpis && <MrcProtectedCard />}
    </div>
    <p className="kpi-caption action-status-breakdown">{breakdown}</p>
    </>
  );
}

const PAGE_SIZES = [10, 25, 50, 100] as const;

function ActionTableContent() {
  const [statusFilter, setStatusFilter] = useState<string | undefined>(undefined);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState<number>(25);
  const [toasts, setToasts] = useState<Array<{ id: number; message: string; variant: string }>>([]);
  const [expandedActions, setExpandedActions] = useState<Set<string>>(new Set());

  const toggleExpand = useCallback((actionId: string) => {
    setExpandedActions((prev) => {
      const next = new Set(prev);
      if (next.has(actionId)) next.delete(actionId);
      else next.add(actionId);
      return next;
    });
  }, []);
  const { data: actions } = useListActionsSuspense({
    params: { status_filter: statusFilter },
    ...selector(),
  });
  const queryClient = useQueryClient();

  // BUG-DW-102 (WCAG 2.4.3): filter/page changes run in a transition, so React keeps
  // the current KPI cards, filter bar and table mounted (no Suspense fallback) while
  // the new list loads. The focused filter button therefore keeps focus.
  const [isFiltering, startFilterTransition] = useTransition();
  // BUG-DW-109 item 2 (WCAG 4.1.2): the requested filter is set urgently (outside the
  // transition) so aria-pressed / btn-primary reflect the click immediately, while the
  // committed statusFilter still drives the query. They converge when the transition commits.
  const [requestedFilter, setRequestedFilter] = useState<string | undefined>(undefined);
  const changeFilter = (s: string | undefined) => {
    setRequestedFilter(s);
    startFilterTransition(() => { setStatusFilter(s); setPage(1); });
  };
  const changePage = (next: number | ((p: number) => number)) => {
    startFilterTransition(() => setPage(next));
  };
  const changePageSize = (n: number) => {
    startFilterTransition(() => { setPageSize(n); setPage(1); });
  };

  const win = pageWindow(actions.length, page, pageSize);
  const visibleActions = actions.slice((win.page - 1) * pageSize, win.page * pageSize);

  // BUG-DW-102 (WCAG 2.4.3): focus management after Start/Complete.
  const actionButtonRefs = useRef<Map<string, HTMLButtonElement>>(new Map());
  const tableRegionRef = useRef<HTMLDivElement | null>(null);
  // BUG-DW-109 item 4: per-row focus contexts + the most recent user-initiated row, so
  // concurrent PATCHes on different rows never overwrite each other's context and an
  // earlier row finishing late cannot pull focus back after the user has moved on.
  const clickContextsRef = useRef<Map<string, FocusContext>>(new Map());
  const latestClickRef = useRef<string | null>(null);
  const pendingFocusRef = useRef<FocusContext | null>(null);
  const setActionButtonRef = (actionId: string) => (el: HTMLButtonElement | null) => {
    if (el) actionButtonRefs.current.set(actionId, el);
    else actionButtonRefs.current.delete(actionId);
  };

  useEffect(() => {
    const req = pendingFocusRef.current;
    if (!req) return;
    pendingFocusRef.current = null;
    const target = pickFocusTarget(req.actionId, req.following,
      (id) => actionButtonRefs.current.has(id));
    if (target) actionButtonRefs.current.get(target)?.focus();
    else tableRegionRef.current?.focus();
  }, [actions]);

  // BUG-DW-102 (WCAG 4.1.3): persistent status region. Mounted empty, then written only
  // after a filter/page change has resolved (the transition commits state + data together).
  const [resultMessage, setResultMessage] = useState("");
  const announcedKeyRef = useRef(viewKey(statusFilter, win.page, pageSize));
  useEffect(() => {
    const key = viewKey(statusFilter, win.page, pageSize);
    if (key === announcedKeyRef.current) return;
    announcedKeyRef.current = key;
    setResultMessage(queueResultMessage(actions.length, win.page, pageSize, statusFilter));
  }, [actions.length, statusFilter, win.page, pageSize]);

  // BUG-DW-074: monotonic counter avoids Date.now() id collisions on rapid clicks
  const toastIdRef = useRef(0);
  const toastTimersRef = useRef<Map<number, ReturnType<typeof setTimeout>>>(new Map());

  const dismissToast = useCallback((id: number) => {
    const timer = toastTimersRef.current.get(id);
    if (timer) {
      clearTimeout(timer);
      toastTimersRef.current.delete(id);
    }
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const addToast = useCallback((message: string, variant = "success") => {
    toastIdRef.current += 1;
    const id = toastIdRef.current;
    setToasts((prev) => [...prev, { id, message, variant }]);
    // BUG-DW-074 (WCAG 2.2.1 / 4.1.3): error toasts persist until dismissed;
    // only success/status toasts auto-dismiss after 5s.
    if (variant !== "error") {
      const timer = setTimeout(() => {
        toastTimersRef.current.delete(id);
        setToasts((prev) => prev.filter((t) => t.id !== id));
      }, 5000);
      toastTimersRef.current.set(id, timer);
    }
  }, []);

  // Clear pending timers on unmount
  useEffect(() => {
    const timers = toastTimersRef.current;
    return () => {
      timers.forEach((t) => clearTimeout(t));
      timers.clear();
    };
  }, []);

  // BUG-DW-109 item 4: in-flight set (not useMutation isPending/variables, which only
  // track the latest call) so every row keeps its own re-entry guard.
  const [inFlight, setInFlight] = useState<ReadonlySet<string>>(() => new Set());
  const settle = (actionId: string) => {
    setInFlight((prev) => withoutInFlight(prev, actionId));
    clickContextsRef.current.delete(actionId);
    if (latestClickRef.current === actionId) latestClickRef.current = null;
  };

  const { mutate: updateStatus } = useUpdateActionStatus({
    mutation: {
      onSuccess: (_data, variables) => {
        // Focus moves once the refetched list renders (effect on [actions]), and only
        // for the most recent user-initiated row.
        const req = focusRequestFor(variables.actionId, latestClickRef.current,
          clickContextsRef.current);
        settle(variables.actionId);
        if (req) pendingFocusRef.current = req;
        // If the refetch returns an identical list (no re-render), drop the stale request
        // so it cannot steal focus on a later, unrelated refresh. Focus is still on the
        // clicked button in that case because it was never disabled.
        queryClient.invalidateQueries({ queryKey: ["listActions"] }).finally(() => {
          setTimeout(() => {
            if (req && pendingFocusRef.current === req) pendingFocusRef.current = null;
          }, 250);
        });
        queryClient.invalidateQueries({ queryKey: ["getActionSummary"] });
        queryClient.invalidateQueries({ queryKey: ["getMrcProtected"] });
        // BUG-DW-104 (1): one label map for filter, badge and toast.
        const serviceName = actions.find((x) => x.action_id === variables.actionId)?.service_name;
        addToast(statusToast(variables.data.status, serviceName));
      },
      onError: (_err, variables) => {
        // Button was never disabled, so focus stays on it; nothing to restore.
        settle(variables.actionId);
        addToast("Failed to update action", "error");
      },
    },
  });

  const isRowBusy = (actionId: string) => inFlight.has(actionId);

  const handleStatusChange = (actionId: string, newStatus: string) => {
    // Ignore repeat activation while this row's PATCH is in flight.
    if (isRowBusy(actionId)) return;
    clickContextsRef.current.set(actionId, {
      actionId,
      following: idsAfter(visibleActions.map((v) => v.action_id), actionId),
    });
    latestClickRef.current = actionId;
    setInFlight((prev) => withInFlight(prev, actionId));
    updateStatus({
      actionId,
      data: { status: newStatus },
    });
  };

  return (
    <>
      {/* Status filter tabs (UX-REM-A11Y-LANDMARKS §5 + UX-REM-A11Y-FILTER-PRESSED) */}
      <div role="group" aria-label="Status filters" className="filter-bar">
        {[undefined, "pending", "in_progress", "completed", "cancelled", "dismissed"].map((s) => (
          <button
            key={s ?? "all"}
            type="button"
            className={`btn ${requestedFilter === s ? "btn-primary" : "btn-outline"}`}
            onClick={() => changeFilter(s)}
            aria-pressed={requestedFilter === s}
          >
            {statusLabel(s)}
          </button>
        ))}
      </div>

      {/* BUG-DW-102 (WCAG 4.1.3): always mounted; text written only after data resolves. */}
      <p className="sr-only" role="status" aria-live="polite" aria-atomic="true">
        {resultMessage}
      </p>

      {/* BUG-QA-020: Pagination state derived from filtered actions */}
      {actions.length === 0 ? (
        <div className="data-table" ref={tableRegionRef} tabIndex={-1} aria-busy={isFiltering || undefined}>
          <div className="empty-state">
            <div className="empty-icon" aria-hidden="true"><svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg></div>
            <p>No actions match this filter</p>
            <p className="empty-hint">Try selecting a different status or view all actions.</p>
          </div>
        </div>
      ) : (
        // BUG-DW-103 (WCAG 2.1.1 / 1.4.10): reuse the /conduits scroll-region pattern (BUG-DW-089/094).
        // The wrapper is a named, keyboard-focusable region (tabIndex=0) so arrow keys scroll the
        // 760px table; it stays the BUG-DW-102 programmatic focus fallback via tableRegionRef.
        // Pagination lives OUTSIDE the scroll wrapper so it never scrolls off-screen with the table.
        <>
        <p className="text-caption table-scroll-hint" aria-hidden="true">
          Scroll for more columns →
        </p>
        <div
          className="data-table table-scroll"
          ref={tableRegionRef}
          role="region"
          aria-label="Action queue table, scrolls horizontally"
          tabIndex={0}
          aria-busy={isFiltering || undefined}
        >
          <table aria-label="Proactive action queue">
            <thead>
              <tr>
                <th scope="col">Type</th>
                <th scope="col">Service</th>
                <th scope="col">Risk Trigger</th>
                <th scope="col">Priority</th>
                <th scope="col">Status</th>
                <th scope="col">Assigned To</th>
                <th scope="col">Actions</th>
              </tr>
            </thead>
            <tbody>
              {visibleActions.map((a) => {
                const hasHazard = !!a.hazard_type;
                const isExpanded = expandedActions.has(a.action_id);
                return (
                  <Fragment key={a.action_id}>
                    <tr>
                      <td>
                        {/* BUG-DW-104 (2): no native title; it duplicated the visible label in snake_case. */}
                        <span className="action-type-cell">
                          {(() => {
                            const Icon = ACTION_TYPE_ICONS[a.action_type] ?? HelpCircle;
                            return <Icon {...ICON_PROPS} />;
                          })()}
                          {" "}{actionTypeLabel(a.action_type)}
                        </span>
                      </td>
                      <td className="text-medium">
                        {a.service_name}
                        {hasHazard && (
                          <button
                            className="expand-toggle ml-auto"
                            onClick={() => toggleExpand(a.action_id)}
                            aria-expanded={isExpanded}
                            aria-label={`${isExpanded ? "Collapse" : "Expand"} hazard details for ${a.service_name}`}
                          >
                            {isExpanded
                              ? <ChevronUp size={14} strokeWidth={1.5} aria-hidden="true" />
                              : <ChevronDown size={14} strokeWidth={1.5} aria-hidden="true" />}
                          </button>
                        )}
                      </td>
                      <td className="text-sm max-w-280">{a.risk_trigger}</td>
                      <td>
                        {/* P363 §8.3: urgency text P1 Urgent..P4 Low, never a risk word; colour supplementary. */}
                        <span className={`badge ${priorityBadgeClass(a.priority)}`} aria-label={priorityAria(a.priority)}>
                          {priorityLabel(a.priority)}
                        </span>
                      </td>
                      <td>
                        <span className={`badge ${a.status}`}>
                          {statusLabel(a.status)}
                        </span>
                      </td>
                      <td>{a.assigned_to ?? "—"}</td>
                      <td>
                        {a.status === "pending" && (
                          <button
                            ref={setActionButtonRef(a.action_id)}
                            className="btn btn-primary"
                            aria-disabled={isRowBusy(a.action_id) || undefined}
                            onClick={() => handleStatusChange(a.action_id, "in_progress")}
                            aria-label={`Start action for ${a.service_name}`}
                          >
                            Start
                          </button>
                        )}
                        {a.status === "in_progress" && (
                          <button
                            ref={setActionButtonRef(a.action_id)}
                            className="btn btn-primary"
                            aria-disabled={isRowBusy(a.action_id) || undefined}
                            onClick={() => handleStatusChange(a.action_id, "completed")}
                            aria-label={`Complete action for ${a.service_name}`}
                          >
                            Complete
                          </button>
                        )}
                      </td>
                    </tr>
                    {/* HAZARD-VIS-SPEC §5: Expandable hazard detail row */}
                    {hasHazard && isExpanded && (
                      <tr className="hazard-detail-row">
                        <td colSpan={7}>
                          <div className="hazard-detail-content">
                            <div>
                              <div className="detail-label">Hazard</div>
                              <div className="detail-value">
                                <HazardTypeCell type={a.hazard_type!} />
                              </div>
                            </div>
                            <div>
                              <div className="detail-label">Event</div>
                              <div className="detail-value">{a.hazard_name ?? "—"}</div>
                            </div>
                            <div>
                              <div className="detail-label">Severity</div>
                              <div className="detail-value">
                                {a.hazard_severity ? (
                                  <span
                                    className={`badge ${severityBadgeClass(a.hazard_severity)}`}
                                    data-severity={a.hazard_severity}
                                  >
                                    {severityLabel(a.hazard_severity)}
                                  </span>
                                ) : (
                                  "—"
                                )}
                              </div>
                            </div>
                            <div>
                              <div className="detail-label">Spans Affected</div>
                              <div className="detail-value">{a.hazard_spans_affected ?? "—"}</div>
                            </div>
                            {a.hazard_latitude != null && a.hazard_longitude != null && (
                              <div>
                                <div className="detail-label">Coordinates</div>
                                <div className="detail-value mono">
                                  <MapPin size={12} strokeWidth={1.5} aria-hidden className="" />{" "}
                                  {a.hazard_latitude.toFixed(2)}°, {a.hazard_longitude.toFixed(2)}°
                                </div>
                              </div>
                            )}
                            {a.hazard_containment_pct != null && (
                              <div>
                                <div className="detail-label">Containment</div>
                                <div className="detail-value">{a.hazard_containment_pct}%</div>
                              </div>
                            )}
                            {a.hazard_last_update && (
                              <div>
                                <div className="detail-label">Last Update</div>
                                <div className="detail-value">
                                  <time dateTime={String(a.hazard_last_update)}>
                                    {formatHazardTime(a.hazard_last_update)}
                                  </time>
                                </div>
                              </div>
                            )}
                          </div>
                        </td>
                      </tr>
                    )}
                  </Fragment>
                );
              })}
            </tbody>
          </table>
        </div>

          {/* BUG-QA-020: Pagination controls (ported from ServiceTable).
              BUG-DW-103: sibling of the scroll region (not inside it); wraps at <=767px. */}
          {(() => {
            const { totalPages, page: safeCurrentPage } = win;
            // BUG-DW-109 item 1 (WCAG 2.4.3): aria-disabled + onClick guard instead of native
            // `disabled`, so reaching page 1 / the last page never drops focus to <body>.
            const { atFirst, atLast } = pageBoundary(safeCurrentPage, totalPages);
            return (
              <nav className="pagination-bar pagination-bar-detached" aria-label="Action queue pagination">
                {/* BUG-DW-109 item 3: grouped numbers, same window as the SR status line. */}
                <span>{paginationSummary(actions.length, safeCurrentPage, pageSize)}</span>
                <div className="page-controls">
                  <label>
                    Rows:
                    <select
                      value={pageSize}
                      onChange={(e) => changePageSize(Number(e.target.value))}
                      aria-label="Rows per page"
                    >
                      {PAGE_SIZES.map((s) => (
                        <option key={s} value={s}>{s}</option>
                      ))}
                    </select>
                  </label>
                  <button
                    type="button"
                    onClick={() => { if (!atFirst) changePage((p) => Math.max(1, p - 1)); }}
                    aria-disabled={atFirst || undefined}
                    aria-label="Previous page"
                  >
                    {/* BUG-DW-104 (3) WCAG 2.5.3: visible 'Previous' is inside the name 'Previous page'. */}
                    <span aria-hidden="true">‹</span> Previous
                  </button>
                  <span>Page {formatCount(safeCurrentPage)} of {formatCount(totalPages)}</span>
                  <button
                    type="button"
                    onClick={() => { if (!atLast) changePage((p) => Math.min(totalPages, p + 1)); }}
                    aria-disabled={atLast || undefined}
                    aria-label="Next page"
                  >
                    Next <span aria-hidden="true">›</span>
                  </button>
                </div>
              </nav>
            );
          })()}
        </>
      )}

      {/* BUG-QA-021 + BUG-DW-074 (WCAG 4.1.3): live regions are ALWAYS mounted (empty when
          no toasts) so assistive tech registers them before content is injected.
          Errors -> role=alert (assertive, persistent until dismissed); success -> role=status (polite). */}
      <div className="toast-stack">
        <div className="toast-container" role="alert" aria-atomic="true">
          {toasts.filter((t) => t.variant === "error").map((t) => (
            <div key={t.id} className={`toast-item ${t.variant}`}>
              <span className="toast-message">{t.message}</span>
              <button
                type="button"
                className="toast-dismiss"
                onClick={() => dismissToast(t.id)}
                aria-label="Dismiss notification"
              >
                <X size={16} strokeWidth={1.5} aria-hidden="true" />
              </button>
            </div>
          ))}
        </div>
        <div className="toast-container" role="status" aria-live="polite" aria-atomic="true">
          {toasts.filter((t) => t.variant !== "error").map((t) => (
            <div key={t.id} className={`toast-item ${t.variant}`}>
              <span className="toast-message">{t.message}</span>
            </div>
          ))}
        </div>
      </div>
    </>
  );
}

export function ActionQueueTable() {
  // BUG-DW-104 (7): match the resolved KPI row (5 cards with the v4 MRC card) to avoid reflow.
  const skeletonCards = actionKpiSkeletonCount(useV4Kpis());
  return (
    <QueryErrorResetBoundary>
      {({ reset }) => (
        <RetryBoundary
          onReset={reset}
          fallback={(retryButton) => (
            // BUG-DW-104 (5) WCAG 4.1.3: announced on mount. BUG-DW-178: shared Retry focus.
            <div className="error-fallback" role="alert">
              <p>{ACTION_QUEUE_LOAD_ERROR}</p>
              {retryButton}
            </div>
          )}
          loading={
            <LoadingRegion label="Loading action queue">
              <div className="kpi-row">
                {Array.from({ length: skeletonCards }).map((_, i) => (
                  <Skeleton key={i} className="h-24 w-full rounded-lg" />
                ))}
              </div>
              <Skeleton className="h-96 w-full rounded-lg" />
            </LoadingRegion>
          }
        >
          <ActionSummaryCards />
          <ActionTableContent />
        </RetryBoundary>
      )}
    </QueryErrorResetBoundary>
  );
}
