import { SOLVER_UI_META, SUBSCRIPT_DIGITS } from "./config.js?v=20260409";

function escapeHtml(value) {
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function showBootError(errorLike) {
  const mountNode = document.getElementById("app");
  if (!mountNode) {
    return;
  }

  const message =
    errorLike?.stack ||
    errorLike?.message ||
    (typeof errorLike === "string" ? errorLike : "Unknown frontend error");

  mountNode.innerHTML = `
    <div class="boot-card error">
      <strong>Frontend failed to load</strong>
      <p>The backend is running, but the React app hit an error while booting.</p>
      <pre>${escapeHtml(message)}</pre>
    </div>
  `;
}

function installGlobalErrorHandlers() {
  if (typeof window?.addEventListener !== "function") {
    return;
  }

  window.addEventListener("error", (event) => {
    if (event?.error) {
      showBootError(event.error);
    }
  });

  window.addEventListener("unhandledrejection", (event) => {
    showBootError(event?.reason || "Unhandled promise rejection");
  });
}

function metricValue(value) {
  return value ?? 0;
}

function formatRuntime(value) {
  if (value == null) {
    return "--";
  }
  return `${Number(value).toFixed(value >= 10 ? 1 : 3)} ms`;
}

function toSubscript(value) {
  return String(value)
    .split("")
    .map((character) => SUBSCRIPT_DIGITS[character] || character)
    .join("");
}

function formatVariableName(variable) {
  if (variable == null) {
    return "--";
  }
  return `x${toSubscript(variable)}`;
}

function formatLiteral(literal) {
  if (literal == null) {
    return "--";
  }
  return literal < 0 ? `¬${formatVariableName(Math.abs(literal))}` : formatVariableName(literal);
}

function formatClause(clause) {
  if (!clause || clause.length === 0) {
    return "(empty clause)";
  }
  return `(${clause.map((literal) => formatLiteral(literal)).join(" ∨ ")})`;
}

function formatTruthValue(value) {
  if (value === true) {
    return "True";
  }
  if (value === false) {
    return "False";
  }
  return "--";
}

function formatAssignmentOrigin(origin) {
  const labels = {
    decision: "Decision",
    unit_propagate: "Unit Propagation",
    pure_literal: "Pure Literal",
    backtrack: "Backtrack",
    propagated: "Propagation",
    derived: "Derived",
  };

  return labels[origin] || "Derived";
}

function prettifyStepType(stepType) {
  if (!stepType) {
    return "No event";
  }

  const labels = {
    formula_loaded: "Formula Loaded",
    pure_literal: "Pure Literal Elimination",
    unit_propagate: "Unit Propagation",
    implication: "Unit Propagation",
    decision: "Decision",
    conflict_detected: "Conflict Detected",
    conflict_analysis: "Conflict Analysis",
    learned_clause: "Learned Clause",
    backtrack: "Backtrack",
    backjump: "Backjump",
    restart: "Restart",
    result: "Result",
  };

  if (labels[stepType]) {
    return labels[stepType];
  }

  return stepType
    .replace(/_/g, " ")
    .replace(/\b\w/g, (character) => character.toUpperCase());
}

function formatStatusLabel(status) {
  if (!status) {
    return "--";
  }
  return status.charAt(0).toUpperCase() + status.slice(1);
}

function formatResultLabel(result, fallback = "--") {
  if (result === "SAT") {
    return "Satisfiable";
  }
  if (result === "UNSAT") {
    return "Unsatisfiable";
  }
  return result || fallback;
}

function formatFormulaExpression(clauses) {
  if (!clauses || clauses.length === 0) {
    return "No formula loaded";
  }

  return clauses.map((clause) => formatClause(clause)).join(" ∧ ");
}

function formatAssignmentExpression(assignmentTable) {
  const entries = Object.entries(assignmentTable || {}).sort(
    ([left], [right]) => Number(left) - Number(right)
  );

  if (!entries.length) {
    return "No final assignment recorded";
  }

  return entries
    .map(([variable, value]) =>
      value ? formatVariableName(variable) : `¬${formatVariableName(variable)}`
    )
    .join(" ∧ ");
}

function formatVariableMapping(variableMap) {
  const entries = Object.entries(variableMap || {});
  if (!entries.length) {
    return "--";
  }

  return entries
    .map(([name, index]) => `${name} → ${formatVariableName(index)}`)
    .join(", ");
}

function formatPartialAssignmentFormulaView(currentEvent) {
  if (!currentEvent) {
    return "--";
  }

  const assignmentExpression = formatAssignmentExpression(currentEvent.assignment_table || {});
  const formulaExpression = formatFormulaExpression(
    (currentEvent.formula_state || []).map((clause) => clause.clause)
  );
  return `${assignmentExpression}  |  ${formulaExpression}`;
}

function normaliseTrace(trace) {
  return trace || [];
}

function resultTone(result) {
  if (result === "SAT") {
    return "SAT";
  }
  if (result === "UNSAT") {
    return "UNSAT";
  }
  return "unresolved";
}

function buildPreviewFormulaState(clauses) {
  return (clauses || []).map((clause, index) => ({
    index: index + 1,
    clause,
    status: "unresolved",
    literal_states: clause.map((literal) => ({
      lit: literal,
      var: Math.abs(literal),
      truth_value: null,
    })),
  }));
}

function countClauseStatuses(formulaState) {
  const counts = {
    satisfied: 0,
    unresolved: 0,
    unit: 0,
    conflict: 0,
  };

  (formulaState || []).forEach((clause) => {
    const key = counts[clause.status] != null ? clause.status : "unresolved";
    counts[key] += 1;
  });

  return counts;
}

function changedVariablesBetween(previousEvent, currentEvent) {
  if (!currentEvent) {
    return [];
  }

  const currentAssignments = currentEvent.assignment_table || {};
  const previousAssignments = previousEvent?.assignment_table || {};
  const changed = [];
  const variables = new Set([
    ...Object.keys(currentAssignments),
    ...Object.keys(previousAssignments),
  ]);

  Array.from(variables)
    .sort((left, right) => Number(left) - Number(right))
    .forEach((variable) => {
      if (currentAssignments[variable] !== previousAssignments[variable]) {
        changed.push(Number(variable));
      }
    });

  return changed;
}

function arraysEqual(left, right) {
  if (!left || !right || left.length !== right.length) {
    return false;
  }
  return left.every((entry, index) => entry === right[index]);
}

function getSolverUiMeta(solverId, fallbackName, fallbackDescription = "") {
  const meta = SOLVER_UI_META[solverId] || {};
  return {
    name: meta.name || fallbackName,
    era: meta.era || "SAT era",
    historical_note: meta.historical_note || fallbackDescription,
    detail: meta.detail || fallbackDescription,
    teaching_points: meta.teaching_points || [],
  };
}

function getRunSolverName(run) {
  return getSolverUiMeta(run?.solver_id, run?.solver_name || "Solver").name;
}

function getRunMetrics(run) {
  return run?.summary?.metrics || {};
}

function buildCurrentStepHeadline(currentEvent) {
  if (!currentEvent) {
    return "";
  }

  const literal =
    currentEvent.reason_lit != null
      ? formatLiteral(currentEvent.reason_lit)
      : currentEvent.lit != null
      ? formatLiteral(currentEvent.lit)
      : "";
  const clause = currentEvent.reason_clause ? formatClause(currentEvent.reason_clause) : "";

  if (currentEvent.type === "decision") {
    return literal ? `Decision made on ${literal}` : "Decision made";
  }
  if (currentEvent.type === "unit_propagate" || currentEvent.type === "implication") {
    return literal ? `Unit propagation forced ${literal}` : "Unit propagation";
  }
  if (currentEvent.type === "pure_literal") {
    return literal ? `Pure literal elimination assigned ${literal}` : "Pure literal elimination";
  }
  if (currentEvent.type === "conflict_detected") {
    return clause ? `Conflict detected in ${clause}` : "Conflict detected";
  }
  if (currentEvent.type === "conflict_analysis") {
    return "Conflict analysis";
  }
  if (currentEvent.type === "learned_clause") {
    return currentEvent.learned_clause
      ? `Learned ${formatClause(currentEvent.learned_clause)}`
      : "Learned clause added";
  }
  if (currentEvent.type === "restart") {
    return "Restart triggered";
  }
  if (currentEvent.type === "backjump") {
    return "Backjump performed";
  }
  if (currentEvent.type === "backtrack") {
    return "Backtrack performed";
  }
  if (currentEvent.type === "result") {
    return currentEvent.result === "SAT"
      ? "Solver proved satisfiable"
      : "Solver proved unsatisfiable";
  }
  if (currentEvent.type === "formula_loaded") {
    return "Formula loaded";
  }
  return prettifyStepType(currentEvent.type);
}

function getAssignmentLiteral(entry) {
  const variable = Number(entry?.var);
  if (!entry || !Number.isFinite(variable) || entry.value == null) {
    return null;
  }
  return entry.value ? variable : -variable;
}

function buildReasonSourceLiterals(reasonClause, assignmentLookup, targetVariable) {
  if (!Array.isArray(reasonClause) || !reasonClause.length) {
    return [];
  }

  const sourceLiterals = [];
  const unassignedClauseLiterals = [];

  for (const rawClauseLiteral of reasonClause) {
    const clauseLiteral = Number(rawClauseLiteral);
    const clauseVariable = Math.abs(clauseLiteral);
    if (!Number.isFinite(clauseLiteral) || !Number.isFinite(clauseVariable)) {
      continue;
    }

    if (clauseVariable === targetVariable) {
      unassignedClauseLiterals.push(clauseLiteral);
      continue;
    }

    const sourceEntry = assignmentLookup.get(clauseVariable);
    const assignedLiteral = getAssignmentLiteral(sourceEntry);
    if (assignedLiteral == null) {
      unassignedClauseLiterals.push(clauseLiteral);
      continue;
    }

    if (assignedLiteral === clauseLiteral) {
      return [];
    }

    if (assignedLiteral === -clauseLiteral) {
      sourceLiterals.push(assignedLiteral);
    }
  }

  if (unassignedClauseLiterals.length !== 1) {
    return [];
  }

  if (Math.abs(unassignedClauseLiterals[0]) !== targetVariable) {
    return [];
  }

  return sourceLiterals;
}

function ensureLiteralGraphNode(nodes, nodeLookup, entry, introducedOrder) {
  const literal = getAssignmentLiteral(entry);
  const variable = Number(entry?.var);
  if (literal == null || !Number.isFinite(variable)) {
    return null;
  }

  const nodeId = `lit:${literal}`;
  const existingNode = nodeLookup.get(nodeId);
  if (existingNode) {
    existingNode.var = variable;
    existingNode.lit = literal;
    existingNode.decision = Boolean(entry?.decision);
    existingNode.decision_level = Number(entry?.decision_level ?? 0);
    existingNode.label = formatLiteral(literal);
    return nodeId;
  }

  const node = {
    id: nodeId,
    kind: "lit",
    lit: literal,
    var: variable,
    decision: Boolean(entry?.decision),
    decision_level: Number(entry?.decision_level ?? 0),
    label: formatLiteral(literal),
    introduced_order: introducedOrder,
  };
  nodes.push(node);
  nodeLookup.set(nodeId, node);
  return nodeId;
}

function buildImplicationGraphFromSequence(sequence) {
  const nodes = [];
  const edges = [];
  const nodeLookup = new Map();
  const assignedByVariable = new Map();
  const seenEdgeIds = new Set();

  sequence.forEach((entry, index) => {
    const variable = Number(entry?.var);
    const literal = getAssignmentLiteral(entry);
    if (!Number.isFinite(variable) || literal == null) {
      return;
    }

    const previousAssignments = new Map(assignedByVariable);
    const nodeId = ensureLiteralGraphNode(nodes, nodeLookup, entry, index + 1);
    if (!nodeId) {
      return;
    }

    const reasonClause = Array.isArray(entry?.reason_clause)
      ? entry.reason_clause.map((clauseLiteral) => Number(clauseLiteral)).filter(Number.isFinite)
      : [];

    if (!entry?.decision && reasonClause.length) {
      const providedSourceLiterals = Array.isArray(entry?.source_literals)
        ? entry.source_literals.map((sourceLiteral) => Number(sourceLiteral)).filter(Number.isFinite)
        : [];
      const sourceLiterals = providedSourceLiterals.length
        ? providedSourceLiterals
        : buildReasonSourceLiterals(reasonClause, previousAssignments, variable);

      sourceLiterals.forEach((sourceLiteral) => {
        const sourceVariable = Math.abs(sourceLiteral);
        const sourceEntry = previousAssignments.get(sourceVariable);
        if (!sourceEntry) {
          return;
        }

        const sourceNodeId = ensureLiteralGraphNode(nodes, nodeLookup, sourceEntry, index + 1);
        if (!sourceNodeId) {
          return;
        }

        const edgeId = `implication:${sourceNodeId}->${nodeId}:${reasonClause.join(",")}`;
        if (seenEdgeIds.has(edgeId)) {
          return;
        }

        edges.push({
          id: edgeId,
          kind: "implication",
          source: sourceNodeId,
          target: nodeId,
          source_var: sourceVariable,
          target_var: variable,
          source_lit: sourceLiteral,
          target_lit: literal,
          clause: [...reasonClause],
          introduced_order: index + 1,
        });
        seenEdgeIds.add(edgeId);
      });
    }

    assignedByVariable.set(variable, entry);
  });

  return { nodes, edges };
}

function normaliseImplicationGraph(graph) {
  const nodes = Array.isArray(graph?.nodes)
    ? graph.nodes
        .map((node, index) => {
          const literal = Number(node?.lit);
          const variable = Number(node?.var ?? Math.abs(literal));
          if (!Number.isFinite(literal) || !Number.isFinite(variable)) {
            return null;
          }

          return {
            id: node?.id || `lit:${literal}`,
            kind: "lit",
            lit: literal,
            var: variable,
            decision: Boolean(node?.decision),
            decision_level: Number(node?.decision_level ?? 0),
            label: node?.label || formatLiteral(literal),
            introduced_order: Number(node?.introduced_order ?? index + 1),
          };
        })
        .filter(Boolean)
    : [];

  const validNodeIds = new Set(nodes.map((node) => node.id));
  const edges = Array.isArray(graph?.edges)
    ? graph.edges
        .map((edge, index) => {
          const source = edge?.source;
          const target = edge?.target;
          if (!validNodeIds.has(source) || !validNodeIds.has(target)) {
            return null;
          }

          return {
            id: edge?.id || `edge:${source}:${target}:${index}`,
            kind: edge?.kind || "implication",
            source,
            target,
            source_var: Number(edge?.source_var),
            target_var: Number(edge?.target_var),
            source_lit: Number(edge?.source_lit),
            target_lit: Number(edge?.target_lit),
            clause: Array.isArray(edge?.clause) ? edge.clause.map((literal) => Number(literal)) : [],
            introduced_order: Number(edge?.introduced_order ?? index + 1),
          };
        })
        .filter(Boolean)
    : [];

  return { nodes, edges };
}

function buildImplicationGraphFromEvent(currentEvent) {
  const sequence = Array.isArray(currentEvent?.assignment_sequence)
    ? currentEvent.assignment_sequence
    : [];

  if (currentEvent && Object.prototype.hasOwnProperty.call(currentEvent, "implication_graph")) {
    const graph = normaliseImplicationGraph(currentEvent.implication_graph);
    if (graph.nodes.length || !sequence.length) {
      return graph;
    }
  }

  if (sequence.length) {
    return buildImplicationGraphFromSequence(sequence);
  }
  return normaliseImplicationGraph(currentEvent?.implication_graph);
}

function edgePointDistance(start, end) {
  return Math.hypot(end.x - start.x, end.y - start.y);
}

function buildArrowHeadPoints(start, end, size = 12, spread = 7) {
  const length = edgePointDistance(start, end);
  if (!length) {
    return "";
  }

  const unitX = (end.x - start.x) / length;
  const unitY = (end.y - start.y) / length;
  const baseX = end.x - unitX * size;
  const baseY = end.y - unitY * size;
  const perpX = -unitY;
  const perpY = unitX;

  const left = {
    x: baseX + perpX * spread,
    y: baseY + perpY * spread,
  };
  const right = {
    x: baseX - perpX * spread,
    y: baseY - perpY * spread,
  };

  return [
    `${Math.round(end.x)},${Math.round(end.y)}`,
    `${Math.round(left.x)},${Math.round(left.y)}`,
    `${Math.round(right.x)},${Math.round(right.y)}`,
  ].join(" ");
}

function getNodeEdgeSocket(node, side, socketIndex, socketCount) {
  const x = side === "left" ? node.x : node.x + node.width;
  const centerY = node.y + node.height / 2;
  if (!socketCount || socketCount <= 1) {
    return { x, y: centerY };
  }

  const maxSpread = Math.min(node.height * 0.26, 18);
  const startY = centerY - maxSpread;
  const step = (maxSpread * 2) / Math.max(socketCount - 1, 1);
  return {
    x,
    y: startY + step * socketIndex,
  };
}

function buildGraphEdgeGeometry(source, target, socketMeta = {}) {
  const start = getNodeEdgeSocket(
    source,
    "right",
    socketMeta.outgoingIndex ?? 0,
    socketMeta.outgoingCount ?? 1
  );
  const end = getNodeEdgeSocket(
    target,
    "left",
    socketMeta.incomingIndex ?? 0,
    socketMeta.incomingCount ?? 1
  );
  const horizontalGap = Math.max(end.x - start.x, 48);
  const controlOffset = Math.min(Math.max(horizontalGap * 0.42, 56), 132);
  const controlOne = { x: start.x + controlOffset, y: start.y };
  const controlTwo = { x: end.x - controlOffset, y: end.y };

  return {
    path: [
      `M ${Math.round(start.x)} ${Math.round(start.y)}`,
      `C ${Math.round(controlOne.x)} ${Math.round(controlOne.y)}, ${Math.round(controlTwo.x)} ${Math.round(controlTwo.y)}, ${Math.round(end.x)} ${Math.round(end.y)}`,
    ].join(" "),
    arrowPoints: buildArrowHeadPoints(controlTwo, end),
  };
}

function buildGraphLayout(graph, currentEvent) {
  const nodes = graph?.nodes || [];
  const edges = graph?.edges || [];
  const nodeWidth = 152;
  const nodeHeight = 72;
  const columnGap = 106;
  const rowGap = 30;
  const padding = 34;

  if (!nodes.length) {
    return {
      width: 760,
      height: 300,
      nodes: [],
      edges: [],
    };
  }

  const nodeLookup = new Map(nodes.map((node) => [node.id, node]));
  const incomingByTarget = new Map();
  edges.forEach((edge) => {
    if (!incomingByTarget.has(edge.target)) {
      incomingByTarget.set(edge.target, []);
    }
    incomingByTarget.get(edge.target).push(edge);
  });

  const columnCache = new Map();
  function graphColumn(node) {
    if (columnCache.has(node.id)) {
      return columnCache.get(node.id);
    }

    const incoming = incomingByTarget.get(node.id) || [];
    const column = incoming.length
      ? incoming.reduce((maxColumn, edge) => {
          const source = nodeLookup.get(edge.source);
          if (!source) {
            return maxColumn;
          }
          return Math.max(maxColumn, graphColumn(source) + 1);
        }, 0)
      : 0;

    columnCache.set(node.id, column);
    return column;
  }

  const columns = new Map();
  nodes.forEach((node) => {
    const column = graphColumn(node);
    if (!columns.has(column)) {
      columns.set(column, []);
    }
    columns.get(column).push(node);
  });

  const orderedColumns = Array.from(columns.entries()).sort(([left], [right]) => left - right);
  const laidOutNodes = [];
  const positions = new Map();
  let maxRows = 0;

  orderedColumns.forEach(([column, columnNodes]) => {
    columnNodes
      .sort((left, right) => {
        function rowWeight(node) {
          const incoming = incomingByTarget.get(node.id) || [];
          if (!incoming.length) {
            return node.introduced_order ?? 0;
          }

          const parentRows = incoming
            .map((edge) => positions.get(edge.source)?.row_index)
            .filter((value) => Number.isFinite(value));
          if (parentRows.length) {
            return parentRows.reduce((sum, value) => sum + value, 0) / parentRows.length;
          }
          return node.introduced_order ?? 0;
        }

        const leftWeight = rowWeight(left);
        const rightWeight = rowWeight(right);
        if (leftWeight !== rightWeight) {
          return leftWeight - rightWeight;
        }

        const leftOrder = left.introduced_order ?? 0;
        const rightOrder = right.introduced_order ?? 0;
        return leftOrder - rightOrder;
      })
      .forEach((node, rowIndex) => {
        const x = padding + column * (nodeWidth + columnGap);
        const y = padding + rowIndex * (nodeHeight + rowGap);
        maxRows = Math.max(maxRows, rowIndex + 1);
        const laidOutNode = {
          ...node,
          x,
          y,
          width: nodeWidth,
          height: nodeHeight,
          row_index: rowIndex,
          highlighted:
            node.var != null && Number(node.var) === Number(Math.abs(currentEvent?.reason_lit ?? currentEvent?.lit)),
        };
        laidOutNodes.push(laidOutNode);
        positions.set(node.id, laidOutNode);
      });
  });

  const width =
    padding * 2 +
    Math.max(...orderedColumns.map(([column]) => column), 0) * (nodeWidth + columnGap) +
    nodeWidth;
  const height = Math.max(
    320,
    padding * 2 + Math.max(maxRows, 1) * nodeHeight + Math.max(maxRows - 1, 0) * rowGap
  );

  const outgoingBySource = new Map();
  const edgeIncomingByTarget = new Map();
  edges.forEach((edge) => {
    if (!outgoingBySource.has(edge.source)) {
      outgoingBySource.set(edge.source, []);
    }
    outgoingBySource.get(edge.source).push(edge);

    if (!edgeIncomingByTarget.has(edge.target)) {
      edgeIncomingByTarget.set(edge.target, []);
    }
    edgeIncomingByTarget.get(edge.target).push(edge);
  });

  const edgeSocketLookup = new Map();
  outgoingBySource.forEach((group, sourceId) => {
    group
      .slice()
      .sort((left, right) => {
        const leftTarget = positions.get(left.target);
        const rightTarget = positions.get(right.target);
        const leftRow = leftTarget?.row_index ?? 0;
        const rightRow = rightTarget?.row_index ?? 0;
        if (leftRow !== rightRow) {
          return leftRow - rightRow;
        }
        return (left.introduced_order ?? 0) - (right.introduced_order ?? 0);
      })
      .forEach((edge, index) => {
        edgeSocketLookup.set(`${edge.id}:outgoing`, {
          sourceId,
          index,
          count: group.length,
        });
      });
  });

  edgeIncomingByTarget.forEach((group, targetId) => {
    group
      .slice()
      .sort((left, right) => {
        const leftSource = positions.get(left.source);
        const rightSource = positions.get(right.source);
        const leftRow = leftSource?.row_index ?? 0;
        const rightRow = rightSource?.row_index ?? 0;
        if (leftRow !== rightRow) {
          return leftRow - rightRow;
        }
        return (left.introduced_order ?? 0) - (right.introduced_order ?? 0);
      })
      .forEach((edge, index) => {
        edgeSocketLookup.set(`${edge.id}:incoming`, {
          targetId,
          index,
          count: group.length,
        });
      });
  });

  const laidOutEdges = edges
    .map((edge) => {
      const source = positions.get(edge.source);
      const target = positions.get(edge.target);
      if (!source || !target) {
        return null;
      }

      const outgoingMeta = edgeSocketLookup.get(`${edge.id}:outgoing`) || {
        index: 0,
        count: 1,
      };
      const incomingMeta = edgeSocketLookup.get(`${edge.id}:incoming`) || {
        index: 0,
        count: 1,
      };

      return {
        ...edge,
        ...buildGraphEdgeGeometry(source, target, {
          outgoingIndex: outgoingMeta.index,
          outgoingCount: outgoingMeta.count,
          incomingIndex: incomingMeta.index,
          incomingCount: incomingMeta.count,
        }),
      };
    })
    .filter(Boolean);

  return {
    width: Math.max(width, 760),
    height,
    nodes: laidOutNodes,
    edges: laidOutEdges,
  };
}

export {
  escapeHtml,
  showBootError,
  installGlobalErrorHandlers,
  metricValue,
  formatRuntime,
  toSubscript,
  formatVariableName,
  formatLiteral,
  formatClause,
  formatTruthValue,
  formatAssignmentOrigin,
  prettifyStepType,
  formatStatusLabel,
  formatResultLabel,
  formatFormulaExpression,
  formatAssignmentExpression,
  formatVariableMapping,
  formatPartialAssignmentFormulaView,
  normaliseTrace,
  resultTone,
  buildPreviewFormulaState,
  countClauseStatuses,
  changedVariablesBetween,
  arraysEqual,
  getSolverUiMeta,
  getRunSolverName,
  getRunMetrics,
  buildCurrentStepHeadline,
  getAssignmentLiteral,
  buildReasonSourceLiterals,
  ensureLiteralGraphNode,
  buildImplicationGraphFromSequence,
  normaliseImplicationGraph,
  buildImplicationGraphFromEvent,
  edgePointDistance,
  buildArrowHeadPoints,
  getNodeEdgeSocket,
  buildGraphEdgeGeometry,
  buildGraphLayout,
};
