import { html } from "./runtime.js?v=20260409";
import { arraysEqual, buildImplicationGraphFromEvent, buildGraphLayout, formatAssignmentOrigin, formatClause, formatLiteral, formatResultLabel, formatRuntime, formatStatusLabel, formatTruthValue, formatVariableName, getRunMetrics, getRunSolverName, getSolverUiMeta, metricValue, resultTone, toSubscript } from "./helpers.js?v=20260409";

/** Render a small inline icon used by playback and disclosure controls. */
function Icon({ name }) {
  const icons = {
    chevron: "M8 10l4 4 4-4",
    first: "M6 6v12M18 7l-7 5 7 5V7z",
    previous: "M15 7l-6 5 6 5V7z",
    play: "M9 7l8 5-8 5V7z",
    pause: "M9 7h3v10H9V7zm5 0h3v10h-3V7z",
    next: "M9 7l6 5-6 5V7z",
    last: "M18 6v12M6 7l7 5-7 5V7z",
  };

  const path = icons[name] || icons.play;
  return html`
    <svg className="ui-icon" viewBox="0 0 24 24" aria-hidden="true">
      <path d=${path}></path>
    </svg>
  `;
}

/** Show a reusable empty-state block for sections with no data yet. */
function EmptyState({ title, body }) {
  return html`
    <div className="empty-state">
      <strong>${title}</strong>
      <p>${body}</p>
    </div>
  `;
}

/** Display SAT/UNSAT/pending status with the matching visual tone. */
function ResultChip({ result, extraClass = "" }) {
  const label = formatResultLabel(result, "Pending");
  return html`
    <span className=${`status-chip ${resultTone(result)} ${extraClass}`.trim()}>
      ${label}
    </span>
  `;
}

/** Wrap content in a collapsible card with a consistent header and chevron. */
function Disclosure({ title, defaultOpen = false, children, className = "" }) {
  return html`
    <details className=${`collapse-card ${className}`.trim()} open=${defaultOpen}>
      <summary>
        <span>${title}</span>
        <span className="collapse-chevron">
          <${Icon} name="chevron" />
        </span>
      </summary>
      <div className="collapse-body">${children}</div>
    </details>
  `;
}

/** Compare a metric across runs using relative horizontal bars. */
function MetricBarChart({ runs, metricKey, label, formatter }) {
  const values = runs.map((run) =>
    metricValue(metricKey === "runtime_ms" ? run.runtime_ms : run.summary?.metrics?.[metricKey])
  );
  const maxValue = Math.max(...values, 1);

  return html`
    <div className="metric-chart-card">
      <div className="panel-subhead compact">
        <div>
          <h4>${label}</h4>
        </div>
        <span className="detail-note">Relative comparison</span>
      </div>
      <div className="metric-chart-body">
        ${runs.map((run) => {
          const rawValue =
            metricKey === "runtime_ms" ? run.runtime_ms : run.summary?.metrics?.[metricKey];
          const width = `${Math.max((metricValue(rawValue) / maxValue) * 100, 6)}%`;
          return html`
            <div className="metric-bar-row" key=${`${metricKey}-${run.solver_id}`}>
              <div className="metric-bar-head">
                <strong>${getSolverUiMeta(run.solver_id, run.solver_name).name}</strong>
                <span>${formatter(rawValue)}</span>
              </div>
              <div className="metric-bar-track">
                <div className="metric-bar-fill" style=${{ width }}></div>
              </div>
            </div>
          `;
        })}
      </div>
    </div>
  `;
}

/** Render the implication graph panel for the currently selected trace event. */
function ImplicationGraph({ currentEvent }) {
  const graph = buildImplicationGraphFromEvent(currentEvent);
  const layout = buildGraphLayout(graph, currentEvent);
  const hasNodes = layout.nodes.length > 0;
  const stageStyle = hasNodes
    ? { width: `${layout.width}px`, height: `${layout.height}px` }
    : { width: "100%", height: "100%" };

  return html`
    <div className="graph-shell">
      <div className="graph-legend">
        <span className="legend-chip graph-decision">Decision</span>
        <span className="legend-chip graph-implied">Propagation</span>
      </div>
      <div className="graph-stage-wrap">
        <div className="graph-stage" style=${stageStyle}>
          ${hasNodes
            ? html`
                <svg
                  className="graph-svg graph-diagram"
                  viewBox=${`0 0 ${layout.width} ${layout.height}`}
                  preserveAspectRatio="xMinYMin meet"
                >
                  ${layout.edges.map(
                    (edge) => html`
                      <path
                        key=${edge.id}
                        className=${`graph-edge-path ${edge.kind}`.trim()}
                        d=${edge.path}
                      ></path>
                    `
                  )}
                  ${layout.nodes.map(
                    (node) => html`
                      <g
                        key=${node.id}
                        className=${`graph-node ${node.kind} ${node.decision ? "decision" : ""} ${node.highlighted ? "highlighted" : ""}`.trim()}
                        transform=${`translate(${node.x}, ${node.y})`}
                      >
                        <rect
                          className="graph-node-rect"
                          width=${node.width}
                          height=${node.height}
                          rx="14"
                          ry="14"
                        ></rect>
                        <text
                          className="graph-node-label"
                          x=${node.width / 2}
                          y="30"
                          textAnchor="middle"
                        >
                          ${formatLiteral(node.lit)}
                        </text>
                        <text
                          className="graph-node-meta"
                          x=${node.width / 2}
                          y="50"
                          textAnchor="middle"
                        >
                          ${`Level ${metricValue(node.decision_level)}`}
                        </text>
                      </g>
                    `
                  )}
                  ${layout.edges.map((edge) =>
                    edge.arrowPoints
                      ? html`
                          <polygon
                            key=${`arrow-${edge.id}`}
                            className=${`graph-edge-arrow ${edge.kind}`.trim()}
                            points=${edge.arrowPoints}
                          ></polygon>
                        `
                      : null
                  )}
                </svg>
              `
            : html`
                <div className="graph-empty-state">
                  The implication graph will appear here step-by-step as decisions and propagations are made.
                </div>
              `}
        </div>
      </div>
    </div>
  `;
}

/** Present high-level summary metrics for the active solver run. */
function SummaryMetricsTable({ run }) {
  const metrics = getRunMetrics(run);
  return html`
    <div className="summary-table-wrap compact-summary-table-wrap">
      <table className="summary-table compact-summary-table">
        <tbody>
          <tr>
            <th>Result</th>
            <td>${formatResultLabel(run?.result)}</td>
            <th>Runtime</th>
            <td>${formatRuntime(run?.runtime_ms)}</td>
          </tr>
          <tr>
            <th>Steps</th>
            <td>${metricValue(run?.summary?.steps)}</td>
            <th>Decisions</th>
            <td>${metricValue(metrics.decisions)}</td>
          </tr>
          <tr>
            <th>Propagations</th>
            <td>${metricValue(metrics.propagations)}</td>
            <th>Conflicts</th>
            <td>${metricValue(metrics.conflicts)}</td>
          </tr>
          <tr>
            <th>Backtracks / jumps</th>
            <td>${metricValue(metrics.backtracks)} / ${metricValue(metrics.backjumps)}</td>
            <th>Learned clauses</th>
            <td>${metricValue(metrics.learned_clauses)}</td>
          </tr>
        </tbody>
      </table>
    </div>
  `;
}

/** Render solver run tabs used to switch active run context. */
function RunTabs({ runs, activeRunId, onSelect, prefix }) {
  return html`
    <div className="summary-run-tabs">
      ${runs.map(
        (run) => html`
          <button
            type="button"
            key=${`${prefix}-${run.solver_id}`}
            className=${`solver-tab ${run.solver_id === activeRunId ? "active" : ""}`.trim()}
            onClick=${() => onSelect(run.solver_id)}
          >
            <strong>${getRunSolverName(run)}</strong>
            <span>${formatResultLabel(run.result)} | ${formatRuntime(run.runtime_ms)}</span>
          </button>
        `
      )}
    </div>
  `;
}

/** Show assignment rows with value, decision level, and origin metadata. */
function AssignmentTable({ rows, changedVariables = [], className = "" }) {
  if (!rows.length) {
    return html`
      <${EmptyState}
        title="No assignments yet"
        body="Assignments will appear here as the selected trace advances."
      />
    `;
  }

  return html`
    <div className=${`assignment-table ${className}`.trim()}>
      <div className="assignment-row assignment-head">
        <span>Variable</span>
        <span>Value</span>
        <span>Level</span>
        <span>Origin</span>
      </div>
      ${rows.map(
        (row) => {
          const variable = Number(row?.var);
          return html`
            <div
              key=${`assignment-${Number.isFinite(variable) ? variable : "unknown"}`}
              className=${`assignment-row ${Number.isFinite(variable) && changedVariables.includes(variable) ? "changed" : ""}`.trim()}
            >
              <span>${Number.isFinite(variable) ? formatVariableName(variable) : "--"}</span>
            <span>${formatTruthValue(row.value)}</span>
            <span>${metricValue(row.decision_level)}</span>
            <span>${formatAssignmentOrigin(row.origin)}</span>
            </div>
          `;
        }
      )}
    </div>
  `;
}

/** Show per-clause truth status and literal-level highlighting for the current step. */
function ClauseBreakdown({ formulaState, currentEvent }) {
  return html`
    <div className="clause-breakdown-shell">
      <div className="formula-toolbar compact-formula-toolbar">
        <span className="legend-chip satisfied">Satisfied</span>
        <span className="legend-chip unit">Unit</span>
        <span className="legend-chip conflict">Conflict</span>
        <span className="legend-chip unresolved">Unresolved</span>
      </div>
      <div className="clause-grid clause-breakdown-grid">
        ${formulaState.map(
          (clause) => html`
            <div
              key=${`clause-${clause.index}`}
              className=${`clause-card ${clause.status} ${arraysEqual(clause.clause, currentEvent?.reason_clause) ? "focused" : ""}`.trim()}
            >
              <div className="clause-head">
                <strong>Clause ${toSubscript(clause.index)}</strong>
                <span className=${`status-chip ${clause.status}`.trim()}>
                  ${formatStatusLabel(clause.status)}
                </span>
              </div>
              <p className="clause-code">${formatClause(clause.clause)}</p>
              <div className="literal-row">
                ${clause.literal_states.map(
                  (literalState) => {
                    const literal = Number(literalState?.lit);
                    const affectedLiteral = Number(currentEvent?.reason_lit ?? currentEvent?.lit);
                    return html`
                      <span
                        key=${`${clause.index}-${Number.isFinite(literal) ? literal : "unknown"}`}
                        className=${`literal-badge ${literalState.truth_value === true ? "true" : literalState.truth_value === false ? "false" : "unassigned"} ${Number.isFinite(literal) && literal === affectedLiteral ? "affected" : ""}`.trim()}
                      >
                        ${Number.isFinite(literal) ? formatLiteral(literal) : "--"}
                      </span>
                    `;
                  }
                )}
              </div>
            </div>
          `
        )}
      </div>
    </div>
  `;
}

/** Show propagation reasons and source literals for implied assignments. */
function ReasonTable({ rows }) {
  if (!rows.length) {
    return html`
      <${EmptyState}
        title="No reason clauses yet"
        body="Reason clauses are shown once propagation steps introduce implied assignments."
      />
    `;
  }

  return html`
    <div className="assignment-table reason-table">
      <div className="assignment-row assignment-head">
        <span>Variable</span>
        <span>Reason clause</span>
        <span>Source literals</span>
        <span>Level</span>
      </div>
      ${rows.map((row, index) => {
        const variable = Number(row?.var);
        const sourceLiterals = Array.isArray(row?.source_literals)
          ? row.source_literals
              .map((literal) => Number(literal))
              .filter(Number.isFinite)
              .map((literal) => formatLiteral(literal))
          : [];

        return html`
          <div
            key=${`reason-${Number.isFinite(variable) ? variable : "unknown"}-${index}`}
            className="assignment-row"
          >
            <span>${Number.isFinite(variable) ? formatVariableName(variable) : "--"}</span>
            <span>${row?.reason_clause ? formatClause(row.reason_clause) : "--"}</span>
            <span>${sourceLiterals.length ? sourceLiterals.join(", ") : "--"}</span>
            <span>${metricValue(row?.decision_level)}</span>
          </div>
        `;
      })}
    </div>
  `;
}

/** Show variable-to-decision-level mapping for the current trace event. */
function DecisionLevelTable({ entries }) {
  if (!entries.length) {
    return html`
      <${EmptyState}
        title="No decision levels recorded"
        body="Decision-level assignments appear after a run starts generating trace events."
      />
    `;
  }

  return html`
    <div className="assignment-table decision-level-table">
      <div className="assignment-row assignment-head">
        <span>Variable</span>
        <span>Decision level</span>
      </div>
      ${entries.map(([variable, level]) => html`
        <div key=${`level-${variable}`} className="assignment-row">
          <span>${formatVariableName(variable)}</span>
          <span>${metricValue(level)}</span>
        </div>
      `)}
    </div>
  `;
}

export {
  Icon,
  EmptyState,
  ResultChip,
  Disclosure,
  MetricBarChart,
  ImplicationGraph,
  SummaryMetricsTable,
  RunTabs,
  AssignmentTable,
  ReasonTable,
  DecisionLevelTable,
  ClauseBreakdown,
};
