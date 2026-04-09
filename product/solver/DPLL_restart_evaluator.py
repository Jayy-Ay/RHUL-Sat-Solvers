"""
Modern DPLL Algorithm Implementation with Restart Rule.

- Uses chronological backtracking
- Uses pure lit elimination as pre-processing
- Adds periodic restarts after repeated conflicts
- Keeps the trace hooks the website needs
"""
from product.util.trace_schema import TraceCollector, build_dpll_snapshot, build_summary, find_current_pure_literals
from product.util.utils import clone_formula, create_trace_collector, emit_trace, scan_dimacs_file

formula = []                 # List of clauses, -ve means negation
assignment_table = {}        # Table for lit and their assignments
partial_assignment = []      # (lit, is_decision) pairs for the current assignment stack
reason_table = {}            # Table mapping each lit to the clause that caused its assignment
origin_table = {}            # Table mapping each lit to assignment origin (decision/propagation/etc.)
trace_collector = None       # To trace events for the website visualiser
RESTART_THRESHOLD = 5        # Restart after this many conflicts


"""Clear all module-level solver state so each run starts fresh."""
def reset_state():
    global formula, assignment_table, partial_assignment, reason_table, origin_table, trace_collector
    formula = []
    assignment_table = {}
    partial_assignment = []
    reason_table = {}
    origin_table = {}
    trace_collector = None


"""Build the current website snapshot from the live solver state. This is called by the trace collector when capturing events for the visualiser"""
def _snapshot_state():
    return build_dpll_snapshot(formula, assignment_table, partial_assignment, reason_table, origin_table)


"""Initialize tracing for this solver run."""
def _set_trace_collector():
    global trace_collector
    trace_collector = create_trace_collector(True, "dpll_modern_restart", "DPLL Modern Restart", _snapshot_state, TraceCollector)


"""Small wrapper so solver code can emit events in one line"""
def _trace(event_type, message, **payload): # Payload: any additional data relevant to the event
    emit_trace(trace_collector, event_type, message, **payload)


"""Scan a DIMACS .cnf file into the global formula list."""
def scan_file(file_path):
    global formula
    formula = scan_dimacs_file(file_path)
    return formula


"""Load an in-memory formula. We clone it so solving can mutate safely."""
def load_formula(clauses):
    global formula
    formula = clone_formula(clauses)
    return formula


"""Create the assignment/reason/origin tables for every var seen."""
def initialize_assignment():
    global assignment_table, reason_table, origin_table

    reason_table = {}
    origin_table = {}
    for clause in formula: # Iterate over all clauses and lits to find all vars
        for lit in clause: # Iterate over lits in the clause
            var = abs(lit)
            assignment_table[var] = None
            reason_table[var] = None
            origin_table[var] = None
    return assignment_table


"""Add an assignment and record how it happened. raw=True means assign directly to the var without interpreting the lit sign. trace_type/message override the default trace event for this assignment."""
def assign(lit, polarity, decision=False, raw=False, *, trace_type=None, message=None, reason_clause=None):
    var = abs(lit)

    # If raw=True, assign directly to the var. Otherwise handle negation so -x with True means x=False.
    if raw:
        assignment_table[var] = polarity
    elif lit > 0:
        assignment_table[var] = polarity
    else:
        assignment_table[var] = not polarity

    # Record the assignment in the partial assignment stack, and update reason/origin tables.
    partial_assignment.append((var, decision))
    reason_table[var] = list(reason_clause) if reason_clause else None
    origin_table[var] = (
        trace_type or ("decision" if decision else "unit_propagate" if reason_clause else "derived")
    )

    if trace_type:
        _trace(
            trace_type,
            message or f"Assigned x{var}.",
            affected_literal=lit,
            val=assignment_table[var],  # The actual value assigned to the var after handling polarity
            reason_clause=list(reason_clause) if reason_clause else None,
            is_decision=decision,
        )

    return assignment_table, partial_assignment


"""Modern DPLL keeps pure lit elimination as pre-processing only. The helper still works on the current assignment, but the main loop only calls it during initialization and after restart."""
def pure_literal():
    # find_current_pure_literals returns a dict mapping var -> polarity (+ve means var appears only as +ve lit, -ve means var appears only as -ve lit)
    pure_literals = find_current_pure_literals(formula, assignment_table)

    for var, pure_literal_value in pure_literals.items():
        if assignment_table[var] is not None:
            continue
        if pure_literal_value > 0:
            assign(var, True, raw=True, reason_clause=[var],
                trace_type="pure_literal",
                message=f"Pure lit elimination set x{var} = True because only x{var} remains in the current formula.")
        else:
            assign(pure_literal_value, False, raw=True, reason_clause=[pure_literal_value],
                trace_type="pure_literal",
                message=f"Pure lit elimination set x{var} = False because only ~x{var} remains in the current formula.")

    return partial_assignment, assignment_table

"""Repeatedly apply unit propagation until nothing new can be forced. Cases we care about: an actual unit clause like [3], or a clause where every lit is false except one lonely unassigned one."""
def unit_propagate():
    while True:
        is_clause_modified = False

        for clause in formula:
            if len(clause) == 1:
                var = abs(clause[0])
                if assignment_table.get(var) is None:
                    assign(clause[0], True, reason_clause=clause,
                        trace_type="unit_propagate",
                        message=f"Unit propagation forced x{var}.")
                    is_clause_modified = True
                    break

            num_false = 0
            lonely_lit = None        # Tracks lonely lits
            clause_satisfied = False # Track if clause is already satisfied

            for lit in clause:
                var = abs(lit)
                val = assignment_table.get(var)
                if val is None: # If we see an unassigned lit, track it as a potential lonely lit
                    lonely_lit = lit
                elif (lit > 0 and val is True) or (lit < 0 and val is False): # If we see a satisfied lit, stop
                    clause_satisfied = True
                    break
                else: # Else it's a false lit, count it and keep going
                    num_false += 1

            if clause_satisfied:
                continue

            if (
                num_false == len(clause) - 1
                and lonely_lit is not None
                and assignment_table[abs(lonely_lit)] is None
            ):
                assign(lonely_lit, True, reason_clause=clause,
                    trace_type="unit_propagate",
                    message=f"Unit propagation forced x{abs(lonely_lit)} from clause {clause}.")
                is_clause_modified = True
                break

        if not is_clause_modified: # If whole formula no unit propagation opportunity, we are done
            break

    return partial_assignment, assignment_table


"""Pick the first unassigned var and make a decision on it."""
def decide(default_polarity=True):
    for lit, val in assignment_table.items():
        if val is None:
            assign(lit, default_polarity, decision=True,
                trace_type="decision",
                message=f"The solver decided x{lit} = {default_polarity}.")
            break

    return partial_assignment, assignment_table


"""Chronological backtracking. We pop assignments until we reach the most recent decision lit, then flip it and continue from there"""
def backtrack():
    revert_vars = []
    while partial_assignment:
        lit, is_decision = partial_assignment.pop() # Get the most recent assignment and whether it was a decision
        if is_decision:
            flipped_value = not bool(assignment_table[lit]) # Flip the val of the decision lit for backtracking
            assign(lit, flipped_value, decision=False,
                trace_type="backtrack",
                message=f"Backtracking flipped x{lit} to {flipped_value}.")
            # If we have emitted any events, add the list of reverted vars to the latest event for the visualiser to show which assignments were undone by this backtrack
            if trace_collector.events:
                trace_collector.events[-1]["revert_vars"] = revert_vars
            break

        assignment_table[lit] = None
        reason_table.pop(lit, None)
        origin_table[lit] = None
        revert_vars.append(lit)

    return partial_assignment, assignment_table


"""Restart search by clearing current assignments. This reset throws away the current branch but keeps the formula intact so pre-processing can be applied again from the root state."""
def restart():
    global partial_assignment

    revert_vars = [var for var, _ in partial_assignment]
    partial_assignment = []
    for var in assignment_table:
        # Clear every assignment and its metadata before re-running preprocessing.
        assignment_table[var] = None
        reason_table[var] = None
        origin_table[var] = None

    _trace(
        "restart",
        "Restarted the search from the root state.",
        revert_vars=revert_vars,
        backjump_level=0,
    )
    return partial_assignment, assignment_table


"""Check any clause is fully assigned and false In the older wording. "did we hit a conflict clause?" step"""
def fail():
    for clause in formula:
        all_assigned = True
        clause_satisfied = False

        for lit in clause: # Iterate over lits in the clause to check if it's satisfied or if there are unassigned lits
            var = abs(lit)
            val = assignment_table.get(var)
            if val is None: # If unassigned lit,  keep checking the rest of the clause in case it's satisfied
                all_assigned = False
                break
            if (lit > 0 and val is True) or (lit < 0 and val is False):
                clause_satisfied = True
                break

        if all_assigned and not clause_satisfied:
            _trace(
                "conflict_detected",
                f"Conflict detected in clause {clause}.",
                reason_clause=clause,
                res=None,
            )
            return True, partial_assignment, assignment_table
    return False, partial_assignment, assignment_table


"""Build a standard payload where SAT maps to True and UNSAT maps to False."""
def _build_solver_result(satisfiable, trace):
    return {
        "solver_id": "dpll_modern_restart",
        "solver_name": "DPLL Modern Restart",
        "satisfiable": satisfiable,
        "res": satisfiable,
        "trace": trace,
        "summary": build_summary("dpll_modern_restart", "DPLL Modern Restart", trace, satisfiable, assignment_table, formula),
    }


"""Main modern DPLL loop with periodic restart. Pure lit elimination remains a pre-processing step. After enough conflicts, the solver restarts from the root assignment and keeps searching"""
def solve_formula(clauses):
    reset_state()
    load_formula(clauses)
    initialize_assignment()
    _set_trace_collector()

    _trace(
        "formula_loaded",
        f"Loaded formula with {len(formula)} clauses and {len(assignment_table)} vars.",
        reason_clause=None,
        solved=False,
        res=None,
    )
    pure_literal()
    unit_propagate()

    num_conflicts_since_restart = 0
    decision_polarity = True
    while True:
        fail_state, _, _ = fail()
        if fail_state:
            num_conflicts_since_restart += 1

            # If conflict with no decision lits to backtrack to, formula is UNSAT.
            if not any(is_decision for _, is_decision in partial_assignment):
                _trace(
                    "res",
                    "The formula is unsatisfiable because a conflict remained with no decision lits.",
                    solved=True,
                    res="UNSAT",
                )
                return _build_solver_result(False, trace_collector.events)

            backtrack()
            unit_propagate()

            # Restart if hit conflict threshold since the last restart
            if num_conflicts_since_restart >= RESTART_THRESHOLD:
                restart()
                pure_literal()
                unit_propagate()
                num_conflicts_since_restart = 0
                decision_polarity = not decision_polarity
            continue
        
        # If didn't fail, but all vars are assigned, we found a satisfying assignment
        if all(assignment_table[var] is not None for var in assignment_table):
            _trace(
                "res",
                "The formula is satisfiable.",
                solved=True,
                res="SAT",
            )
            return _build_solver_result(True, trace_collector.events)

        decide(default_polarity=decision_polarity)
        unit_propagate()


"""Convenience wrapper for file-based solving."""
def solve_file(file_path):
    clauses = scan_file(file_path)
    return solve_formula(clauses)