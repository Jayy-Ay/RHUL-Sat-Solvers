"""
Shared trace helpers for solver visualisation.

The website wants snapshots that are a bit richer than the raw solver tables,
so this file converts "internal solver state" into "UI-friendly state".
"""
from copy import deepcopy


"""Defensive clause copy for trace payloads."""
def clone_clauses(clauses):
    return [list(clause) for clause in clauses]


"""Sorted copy so the frontend gets stable var ordering."""
def clone_assignment_table(assignment_table):
    return {int(var): value for var, value in sorted(assignment_table.items())}


"""Evaluate one lit under the current assignment table."""
def _literal_is_true(lit, assignment_table):
    var = abs(lit)
    value = assignment_table.get(var)
    if value is None:
        return None
    return value if lit > 0 else not value


"""
Build a clause-by-clause view of the current formula state.
This is what lets the website say whether a clause is satisfied, still
unresolved, currently unit, or already conflicting
"""
def build_formula_state(clauses, assignment_table):
    formula_state = []

    # Inspect each clause and its lits under the curr assignment
    for index, clause in enumerate(clauses, start=1):
        literal_states = []
        true_count = 0       # Count how many lits are currently true under assignment table
        false_count = 0      # Count how many lits are currently false under assignment table
        unassigned_count = 0 # Count how many lits are unassigned under assignment table

        for lit in clause: # Evaluate the lit's cur truth val under the assignment table
            truth_value = _literal_is_true(lit, assignment_table)
            if truth_value is True: 
                true_count += 1
            elif truth_value is False:
                false_count += 1
            else:
                unassigned_count += 1
            literal_states.append( # Keep track of each lit's individual state for frontend.
                {
                    "lit": lit,
                    "var": abs(lit),
                    "truth_value": truth_value,
                }
            )

        # Clause status follows the usual CNF reading: any true lit satisfies it, a full-false clause is a conflict, and one-free-rest-false is a unit clause.
        if true_count:
            status = "satisfied"
        elif unassigned_count == 0:
            status = "conflict"
        elif unassigned_count == 1 and false_count == max(len(clause) - 1, 0):
            status = "unit"
        else:
            status = "unresolved"
        formula_state.append(
            {
                "index": index,
                "clause": list(clause),
                "status": status,
                "literal_states": literal_states,
            }
        )
    return formula_state


"""
Find lits that currently appear in only one polarity.We only inspect clauses that are still active under the current assignment.
"""
def find_current_pure_literals(clauses, assignment_table):
    pos_seen = set() # Track vars that have been seen as +ve lits in active clauses
    neg_seen = set() # Track vars that have been seen as -ve lits in active clauses

    # Inspect each clause and its lits under the curr assignment, but skip already-satisfied clauses since they don't contribute to pure-lit status.
    for clause in clauses:
        # If any lit is already true under the current assignment, the clause is satisfied and can't contribute to pure literal status, so skip it.
        if any(_literal_is_true(lit, assignment_table) is True for lit in clause):
            continue
        
        for lit in clause:
            var = abs(lit)
            if assignment_table.get(var) is not None:
                continue

            if lit > 0:
                pos_seen.add(var)
            else:
                neg_seen.add(var)

    # A pure lit appears in only one polarity across all active clauses. If it's seen in only one polarity, we can record it as a pure lit
    pure_literals = {}
    for var in sorted(pos_seen | neg_seen):
        if var in pos_seen and var not in neg_seen:
            pure_literals[var] = var
        elif var in neg_seen and var not in pos_seen:
            pure_literals[var] = -var
    return pure_literals


"""Reconstruct DPLL decision levels from the assignment history."""
def build_dpll_decision_levels(partial_assignment):
    levels = {}
    current_level = 0

    # If its a decision, we step up the decision level. Else If it's a propagated assignment, it inherits the current decision level.
    for var, is_decision in partial_assignment:
        if is_decision:
            current_level += 1
        levels[var] = current_level
    return levels


"""Turn the raw DPLL assignment stack into frontend-friendly rows."""
def build_dpll_assignment_sequence(partial_assignment, assignment_table, reason_table=None):
    levels = build_dpll_decision_levels(partial_assignment)
    reason_table = reason_table or {}
    return [
        {
            "var": var,
            "value": assignment_table.get(var),
            "decision": is_decision,
            "decision_level": levels.get(var, 0),
            "reason_clause": list(reason_table[var]) if reason_table.get(var) else None,
            "origin": "decision" if is_decision else "propagated" if reason_table.get(var) else "derived",
        }
        for var, is_decision in partial_assignment
    ]


"""Turn the raw CDCL assignment stack into frontend-friendly rows."""
def build_cdcl_assignment_sequence(partial_assignment, assignment_table, decision_level_table):
    assignments = []

    for var, is_decision, forced_clause in partial_assignment:
        inferred_origin = (
            "decision" if is_decision else "propagated" if forced_clause else "derived"
        )
        assignments.append(
            {
                "var": var,
                "value": assignment_table.get(var),
                "decision": is_decision,
                "decision_level": decision_level_table.get(var, 0),
                "reason_clause": list(forced_clause) if forced_clause else None,
                "origin": inferred_origin,
            }
        )
    return assignments


"""Convert a var/value pair back into a signed lit."""
def _assignment_literal(entry):
    if entry is None:
        return None

    value = entry.get("value")
    var = entry.get("var")
    if var is None or value is None:
        return None
    return int(var) if value else -int(var)


"""Pretty label used by the implication graph."""
def _format_graph_literal(lit):
    if lit is None:
        return "--"
    return f"x{lit}" if lit > 0 else f"~x{abs(lit)}"


"""
Figure out which assigned lits actually forced a propagated lit.

In plain words: if a clause became unit, which already-assigned lits
are the reason the target lit had to be chosen?
"""
def _unit_reason_source_literals(reason_clause, assignment_lookup, target_variable):
    if not reason_clause:
        return []

    source_literals = []
    unassigned_literals = []
    for clause_literal in reason_clause:
        var = abs(clause_literal)
        if var == target_variable:
            unassigned_literals.append(clause_literal)
            continue

        source_entry = assignment_lookup.get(var)
        assigned_literal = _assignment_literal(source_entry)
        if assigned_literal is None:
            unassigned_literals.append(clause_literal)
            continue

        # If another literal already satisfies the clause, this was not unit-forcing.
        if assigned_literal == clause_literal:
            return []

        if assigned_literal == -clause_literal:
            source_literals.append(assigned_literal)

    if len(unassigned_literals) != 1:  # A unit clause must leave exactly one unassigned literal.
        return []

    if abs(unassigned_literals[0]) != target_variable:
        return []

    return source_literals


"""Decorate assignment rows with signed lits and implication sources."""
def _annotate_source_literals(assignment_sequence):
    assignment_lookup = {}
    for entry in assignment_sequence:
        entry["lit"] = _assignment_literal(entry)
        entry["source_literals"] = _unit_reason_source_literals(
            entry.get("reason_clause"),
            assignment_lookup,
            int(entry["var"]),
        )
        assignment_lookup[int(entry["var"])] = entry
    return assignment_sequence


"""Keep just the propagated rows that have an actual reason clause."""
def build_reason_rows(assignment_sequence):
    return [
        {
            "var": int(entry["var"]),
            "lit": entry.get("lit"),
            "decision_level": int(entry.get("decision_level", 0) or 0),
            "reason_clause": list(entry.get("reason_clause") or []),
            "source_literals": list(entry.get("source_literals") or []),
        }
        for entry in assignment_sequence
        if not entry.get("decision") and entry.get("reason_clause")
    ]


"""Ensure a lit node exists and refresh its displayed state."""
def _ensure_literal_node(nodes, node_lookup, *, lit, value=None, decision_level=0, decision=False, order_index, current_step):
    node_id = f"lit:{lit}"
    node = node_lookup.get(node_id)
    if node is None:
        node = {
            "id": node_id,
            "kind": "lit",
            "label": _format_graph_literal(lit),
            "lit": lit,
            "var": abs(lit),
            "value": value,
            "decision_level": decision_level,
            "decision": decision,
            "introduced_order": order_index,
            "introduced_step": current_step,
        }
        nodes.append(node)
        node_lookup[node_id] = node
        return node_id

    node["value"] = value
    node["decision_level"] = decision_level
    node["decision"] = decision

    return node_id


"""
Build a lightweight implication graph for the UI.

Decision lits become starting nodes; propagated lits get edges from
the lits that forced them.
"""
def build_implication_graph(assignment_sequence, *, current_step=None):
    nodes = []
    edges = []
    assigned_entries = {}
    node_lookup = {}
    seen_edge_ids = set()

    for order_index, entry in enumerate(assignment_sequence, start=1):
        previous_assigned_entries = dict(assigned_entries)
        lit = _assignment_literal(entry)
        if lit is None:
            continue

        assigned_entries[entry["var"]] = entry
        node_id = _ensure_literal_node(
            nodes,
            node_lookup,
            lit=lit,
            value=entry["value"],
            decision_level=entry["decision_level"],
            decision=entry["decision"],
            order_index=order_index,
            current_step=current_step,
        )

        reason_clause = entry.get("reason_clause")
        if not entry.get("decision") and reason_clause:
            source_literals = list(entry.get("source_literals") or [])
            if not source_literals:
                source_literals = _unit_reason_source_literals(
                    reason_clause,
                    previous_assigned_entries,
                    entry["var"],
                )
            for source_literal in source_literals:
                source_variable = abs(source_literal)
                source_node_id = _ensure_literal_node(
                    nodes,
                    node_lookup,
                    lit=source_literal,
                    value=previous_assigned_entries[source_variable]["value"],
                    decision_level=previous_assigned_entries[source_variable]["decision_level"],
                    decision=previous_assigned_entries[source_variable]["decision"],
                    order_index=order_index,
                    current_step=current_step,
                )
                edge_id = f"implication:{source_node_id}->{entry['var']}:{','.join(str(clause_literal) for clause_literal in reason_clause)}"
                if edge_id in seen_edge_ids:  # Avoid duplicated edges across repeated snapshots.
                    continue

                edges.append(
                    {
                        "id": edge_id,
                        "kind": "implication",
                        "source": source_node_id,
                        "target": node_id,
                        "source_var": source_variable,
                        "target_var": entry["var"],
                        "source_lit": source_literal,
                        "target_lit": lit,
                        "source_literals": list(source_literals),
                        "clause": list(reason_clause),
                        "introduced_order": order_index,
                        "introduced_step": current_step,
                    }
                )
                seen_edge_ids.add(edge_id)

    return {
        "nodes": nodes,
        "edges": edges,
    }


"""Bundle the current DPLL state into the website snapshot shape."""
def build_dpll_snapshot(formula, assignment_table, partial_assignment, reason_table=None):
    decision_levels = build_dpll_decision_levels(partial_assignment)
    assignment_sequence = _annotate_source_literals(
        build_dpll_assignment_sequence(partial_assignment, assignment_table, reason_table)
    )
    return {
        "formula": clone_clauses(formula),
        "formula_state": build_formula_state(formula, assignment_table),
        "assignment_table": clone_assignment_table(assignment_table),
        "assignment_sequence": assignment_sequence,
        "reason_rows": build_reason_rows(assignment_sequence),
        "decision_levels": decision_levels,
        "decision_level": max(decision_levels.values(), default=0),
        "implication_graph": build_implication_graph(assignment_sequence),
    }


"""Bundle the current CDCL state into the website snapshot shape."""
def build_cdcl_snapshot(formula, assignment_table, partial_assignment, decision_level_table, reason_table, current_decision_level):
    assignment_sequence = _annotate_source_literals(
        build_cdcl_assignment_sequence(
            partial_assignment,
            assignment_table,
            decision_level_table,
        )
    )
    return {
        "formula": clone_clauses(formula),
        "formula_state": build_formula_state(formula, assignment_table),
        "assignment_table": clone_assignment_table(assignment_table),
        "assignment_sequence": assignment_sequence,
        "reason_rows": build_reason_rows(assignment_sequence),
        "decision_levels": {int(var): level for var, level in sorted(decision_level_table.items())},
        "decision_level": current_decision_level,
        "reason_table": {
            int(var): list(reason) if reason else None
            for var, reason in sorted(reason_table.items())
        },
        "implication_graph": build_implication_graph(assignment_sequence),
    }


"""Build summary metrics and final result payload from trace + state."""
def build_summary(solver_id, solver_name, trace, satisfiable, assignment_table, formula):
    event_counts = {}
    for event in trace:
        event_counts[event["type"]] = event_counts.get(event["type"], 0) + 1

    final_assignment = {
        int(var): value
        for var, value in sorted(assignment_table.items())
        if value is not None
    }

    max_decision_level = max((event.get("decision_level", 0) for event in trace), default=0)
    metrics = {
        "steps": len(trace),
        "decisions": event_counts.get("decision", 0),
        "propagations": event_counts.get("unit_propagate", 0) + event_counts.get("implication", 0),
        "pure_literals": event_counts.get("pure_literal", 0),
        "conflicts": event_counts.get("conflict_detected", 0),
        "conflict_analyses": event_counts.get("conflict_analysis", 0),
        "backtracks": event_counts.get("backtrack", 0),
        "backjumps": event_counts.get("backjump", 0),
        "learned_clauses": event_counts.get("learned_clause", 0),
        "restarts": event_counts.get("restart", 0),
    }

    return {
        "solver_id": solver_id,
        "solver_name": solver_name,
        "res": satisfiable,
        "satisfiable": satisfiable,
        "steps": len(trace),
        "event_counts": event_counts,
        "metrics": metrics,
        "final_assignment": final_assignment,
        "learned_clause_count": event_counts.get("learned_clause", 0),
        "final_formula_clause_count": len(formula),
        "max_decision_level": max_decision_level,
    }


class TraceCollector:
    def __init__(self, solver_id, solver_name, state_getter):
        self.solver_id = solver_id
        self.solver_name = solver_name
        self.state_getter = state_getter
        self.events = []
        self._step_counter = 0

    """Capture one trace event with merged payload and current solver snapshot."""
    def emit(self, event_type, message, **payload):
        self._step_counter += 1
        state = self.state_getter()
        event = {
            "step": self._step_counter,
            "type": event_type,
            "message": message,
            "res": None,
            "solved": False,
        }
        event.update(deepcopy(payload))
        event.update(deepcopy(state))
        if "reason_lit" in event and "lit" not in event:
            event["lit"] = event["reason_lit"]
        event["partial_assignment"] = deepcopy(state.get("assignment_sequence", []))
        if event.get("lit") is not None:
            event["source_literals"] = _unit_reason_source_literals(
                event.get("reason_clause"),
                {
                    int(entry["var"]): entry
                    for entry in event.get("assignment_sequence", [])
                    if entry.get("var") is not None
                },
                abs(event["lit"]),
            )
        event["implication_graph"] = build_implication_graph(
            event.get("assignment_sequence", []),
            current_step=event["step"],
        )
        event["current_solver_state"] = deepcopy(state)
        self.events.append(event)
        return event
