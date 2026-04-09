"""
Classical DPLL Algorithm Implementation.

- Uses chronological backtracking
- Uses pure lit elimination throughout the solving process (not just pre-processing)
"""
from product.util.trace_schema import TraceCollector, build_dpll_snapshot, build_summary, find_current_pure_literals
from product.util.utils import clone_formula, create_trace_collector, emit_trace, scan_dimacs_file

formula = []             # List of clauses, where each clause is a list of lits (integers)
assignment_table = {}    # Maps lits  to True/False for assigned, None for unassigned
partial_assignment = []  # (lit, is_decision) pairs
reason_table = {}        # Maps lits to clause that caused its assignment (for propagations)
origin_table = {}        # Maps lits to origin of its assignment
trace_collector = None   # Trace collector for this run (always initialized in solve entrypoints)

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
    trace_collector = create_trace_collector(True, "dpll_classical", "DPLL Classical", _snapshot_state, TraceCollector)


"""Small wrapper so solver code can emit events in one line"""
def _trace(event_type, message, **payload): # Payload: any additional data relevant to the event
    emit_trace(trace_collector, event_type, message, **payload)


"""This scans a DIMACS formatted CNF file and converts it into a 2D list
where each sub-list represents a clause and contains integers representing
lits. +ve integers represent lits (e.g., 1 for A). -ve integers
represent negated lits (e.g., -1 for NOT A). Each clause is terminated
by a 0 in the DIMACS format.
- file_path: Path to the .cnf DIMACS file"""
def scan_file(file_path):
    global formula
    formula = scan_dimacs_file(file_path)
    return formula


"""Load an in-memory formula. We clone it so solving can mutate safely."""
def load_formula(clauses):
    global formula
    formula = clone_formula(clauses)
    return formula


"""
Create an assignment table. It finds all unique lits in the formula and initializes them to None
(unassigned). This allows efficient tracking of lit assignments during
the DPLL process because the algorithm can quickly look up and update each
lit assignment status. Everything starts as `None` which means "not assigned yet".
"""
def initialize_assignment():
    global assignment_table, reason_table, origin_table
    assignment_table = {}
    reason_table = {}
    origin_table = {}
    for clause in formula: # Iterate over all clauses and lits to find all vars
        for lit in clause: # Iterate over lits in the clause
            assignment_table[abs(lit)] = None
            reason_table[abs(lit)] = None
            origin_table[abs(lit)] = None
    return assignment_table

"""Add an assignment and record how it happened.
`raw=True` means assign directly to the var without interpreting the lit sign.
`trace_type` / `message` override the default trace event for this assignment.
"""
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
            affected_literal=lit, # The lit that was assigned (with sign)
            val=assignment_table[var],  # The actual val assigned to the var after handling polarity
            reason_clause=list(reason_clause) if reason_clause else None, # The clause that caused this assignment
            is_decision=decision, # Whether this assignment was a decision or a propagation
        )
    return assignment_table, partial_assignment


"""
Classical DPLL uses pure lit elimination throughout the solving process. This function checks unsatisfied clauses under the current assignment to find lits that only appear in one polarity among those clauses. It skips already satisfied clauses and already assigned vars, then assigns pure lits accordingly
"""
def pure_literal():
    # find_current_pure_literals returns a dict mapping var -> polarity (+ve means var appears only as +ve lit, -ve means var appears only as -ve lit)
    pure_literals = find_current_pure_literals(formula, assignment_table)

    for var, pure_literal_value in pure_literals.items():
        if assignment_table[var] is not None:
            continue
        if pure_literal_value > 0: # If pure lit is +ve, we can assign it True. If it's -ve, we assign it False
            assign(var, True, raw=True, reason_clause=[var],
                trace_type="pure_literal",
                message=f"Pure lit elimination set x{var} = True because only x{var} remains in the current formula.")
        else: # If pure lit is -ve, we can assign it False. If it's +ve, we assign it True
            assign(pure_literal_value, False, raw=True, reason_clause=[pure_literal_value],
                trace_type="pure_literal",
                message=f"Pure lit elimination set x{var} = False because only ¬x{var} remains in the current formula.")
    return partial_assignment, assignment_table


""" Apply the Unit Propagation rule of DPLL repeatedly until nothing new can be
forced. Cases we care about:
- an actual unit clause like [3]
- a clause where all lits are false except one lonely unassigned one

Although formal definitions often focus on one propagation at a time, this implementation keeps propagating iteratively in a single pass loop until no further assignments can be made."""
def unit_propagate():
    while True:
        is_clause_modified = False

        for clause in formula:
            # CASE 1: actual unit clause.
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

            # CASE 2: all but one lit are false, so the lonely lit
            # must be set in the satisfying direction.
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


""" Make a decision on an unassigned lit by assigning a default polarity. This scans the assignment table for the first unassigned lit and marks it as a decision lit.
- default_polarity: The boolean val to assign to the chosen lit
"""
def decide(default_polarity=True):
    for lit, val in assignment_table.items(): # Scan for the first unassigned lit to make a decision on
        if val is None: # Found an unassigned lit, assign it with the default polarity and mark as a decision
            assign(lit, default_polarity, decision=True,
                trace_type="decision",
                message=f"The solver decided x{lit} = {default_polarity}.")
            break
    return partial_assignment, assignment_table


"""Chronological backtracking for classical DPLL. We pop assignments until we reach the most recent decision lit, then flip that decision and continue from there. Non-decision lits are just consequences of the branch we are leaving, so they are cleared on the way back up. """
def backtrack():
    revert_vars = []
    while partial_assignment:
        lit, is_decision = partial_assignment.pop()
        if is_decision:
            flipped_value = not bool(assignment_table[lit])
            # Flip the decision lit and keep the rest of the trail intact.
            assign(lit, flipped_value, decision=False, reason_clause=None,
                trace_type="backtrack",
                message=f"Backtracking flipped x{lit} to {flipped_value}.")
            if trace_collector and trace_collector.events:
                trace_collector.events[-1]["revert_vars"] = revert_vars
            break

        # Anything below the decision point belongs to the branch we are leaving, so it gets cleared as we rewind.
        assignment_table[lit] = None
        reason_table.pop(lit, None)
        origin_table[lit] = None
        revert_vars.append(lit)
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
    final_result = satisfiable
    return {
        "solver_id": "dpll_classical",
        "solver_name": "DPLL Classical",
        "satisfiable": satisfiable,
        "res": final_result,
        "trace": trace,
        "summary": build_summary("dpll_classical", "DPLL Classical", trace, satisfiable, assignment_table, formula),
    }


""" Classical DPLL main loop used by the website. Pure lit elimination is applied throughout the solving process alongside unit propagation, not just as a pre-processing step.
- Vars are represented by numbers like 1, 2, 3
- Clauses are lists that represent OR, e.g. [1, 2]
- Formulas are lists of clauses that represent AND
- Negation is represented by negative numbers
"""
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
    unit_propagate()
    pure_literal()

    while True:
        fail_state, _, _ = fail()
        if fail_state:
            if not any(is_decision for _, is_decision in partial_assignment):
                _trace(
                    "res",
                    "The formula is unsatisfiable because a conflict remained with no decision lits.",
                    solved=True,
                    res="UNSAT",
                )
                return _build_solver_result(False, trace_collector.events)
            # Conflict after at least one decision means we undo to the latest decision, flip it, then simplify again.
            backtrack()
            unit_propagate()
            pure_literal()
            continue

        if all(assignment_table[var] is not None for var in assignment_table):
            _trace(
                "res",
                "The formula is satisfiable.",
                solved=True,
                res="SAT",
            )
            return _build_solver_result(True, trace_collector.events)

        # No conflict and not finished yet, so make one decision and simplify.
        decide()
        unit_propagate()
        pure_literal()


"""Convenience wrapper for file-based solving."""
def solve_file(file_path):
    clauses = scan_file(file_path)
    return solve_formula(clauses)