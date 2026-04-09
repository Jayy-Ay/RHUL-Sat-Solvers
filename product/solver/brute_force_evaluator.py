"""
Brute-force SAT solver implementation.

- Tries every complete assignment over the vars in the formula
- Stops early when a satisfying assignment is found
- Keeps the same trace payload contract the website visualiser expects
"""
import itertools
from product.util.trace_schema import TraceCollector, build_dpll_snapshot, build_summary
from product.util.utils import clone_formula, create_trace_collector, emit_trace, scan_dimacs_file

formula = []            # List of clauses, -ve means negation
assignment_table = {}   # Table for lit and their assignments
partial_assignment = [] # (lit, decision_level) pairs for the current assignment stack
reason_table = {}       # Table mapping each lit to the clause that caused its assignment
origin_table = {}       # Table mapping each lit to "decision" or "propagation"
trace_collector = None  # To trace events for the website visualiser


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
    trace_collector = create_trace_collector(True, "brute_force", "Brute Force", _snapshot_state, TraceCollector)


"""Small wrapper so solver code can emit events in one line"""
def _trace(event_type, message, **payload): # Payload: any additional data relevant to the event
    emit_trace(trace_collector, event_type, message, **payload) # Capture curr snapshot and add to trace


"""
Scan a DIMACS .cnf file into the global formula list.
This is in utils.py
"""
def scan_file(file_path):
    global formula
    formula = scan_dimacs_file(file_path)
    return formula


"""Load an in-memory formula. Clone to ensure solvers can mutate the formula safely (e.g. learning new clauses) without affecting the caller's reference."""
def load_formula(clauses):
    global formula
    formula = clone_formula(clauses)
    return formula


"""Create assignment/reason/origin tables for every var seen in the formula."""
def initialize_assignment():
    global assignment_table, reason_table, origin_table
    assignment_table = {}
    reason_table = {}
    origin_table = {}
    for clause in formula:  # Iterate over all clauses and lits to find all vars
        for lit in clause:  # Iterate over lits in the clause
            var = abs(lit)
            assignment_table[var] = None
            reason_table[var] = None
            origin_table[var] = None
    return assignment_table


"""Check any clause is fully assigned and false In the older wording. "did we hit a conflict clause?" step"""
def _find_conflict_clause():
    for clause in formula:
        clause_satisfied = False
        for lit in clause: # Iterate over lits in the clause to check if it's satisfied or if there are unassigned lits
            var = abs(lit)
            value = assignment_table.get(var)
            if value is None: # If unassigned lit,  keep checking the rest of the clause in case it's satisfied
                clause_satisfied = True
                break
            # If the lit is +ve and True, or -ve and False, then clause is sat under the curr assignment
            if (lit > 0 and value is True) or (lit < 0 and value is False):
                clause_satisfied = True
                break
        # If we went through all lits without finding a sat one, this clause is unsat under curr assignment
        if not clause_satisfied:
            return clause
    return None


"""Apply one complete var assignment to the global assignment table."""
def _apply_complete_assignment(vars, vals):
    global partial_assignment

    partial_assignment = []
    for var, val in zip(vars, vals): # Update the global assignment table with the current assignment
        assignment_table[var] = val
        reason_table[var] = None
        origin_table[var] = "decision"
        partial_assignment.append((var, True))


"""Main brute-force loop. This explores all combinations in a deterministic order and stops at the first
satisfying assignment."""
def brute_force():
    initialize_assignment()
    _set_trace_collector()                 # Get sorted list of
    vars = sorted(assignment_table.keys()) # Get sorted list of vars for deterministic assignment order
    total_assignments = 2 ** len(vars)     # Total combinations of True/False for the vars

    _trace(
        "formula_loaded",
        f"Loaded formula with {len(formula)} clauses and {len(assignment_table)} vars.",
        affected_clause=None,
        solved=False,
        res=None,
    )

    # Edge case: if no vars, the formula is sat iff there are no clauses (empty formula is sat, non-empty is unsat)
    if not vars:
        _trace(
            "res",
            "The formula is satisfiable (no vars to assign).",
            solved=True,
            res="SAT",
        )
        return True, partial_assignment, assignment_table

    # Iterate over all possible combinations of True/False for the vars. This is the brute-force search.
    for attempt_ind, vals in enumerate(itertools.product([False, True], repeat=len(vars)), start=1):
        _apply_complete_assignment(vars, vals)

        _trace(
            "decision",
            f"Brute force is testing assignment {attempt_ind}/{total_assignments}.",
            assignment_ind=attempt_ind,
            total_assignments=total_assignments,
        )

        conflict_clause = _find_conflict_clause() # Check if the curr complete assignment satisfies the formula. If not, get first clause that is unsat (the conflict).
        if conflict_clause is None:
            _trace(
                "res",
                "The formula is satisfiable.",
                solved=True,
                res="SAT",
            )
            return True, partial_assignment, assignment_table

        _trace(
            "conflict_detected",
            f"Assignment {attempt_ind} failed on clause {conflict_clause}.",
            affected_clause=conflict_clause,
            res=None,
        )

    # If we exhaust all assignments without finding a satisfying one, the formula is unsatisfiable.
    _trace(
        "res",
        "The formula is unsatisfiable because all assignments were exhausted.",
        solved=True,
        res="UNSAT",
    )
    return False, partial_assignment, assignment_table


"""Website-facing wrapper that returns the standard solver payload. This is the function the website visualiser will call to run this solver. Note: build_summary is a helper that constructs the summary string shown in the visualiser's sidebar based on the trace and final result"""
def solve_formula(clauses):
    reset_state()
    load_formula(clauses)
    res = brute_force()           
    satisfiable = res[0] is True   # Whether formula is satisfiable
    trace = trace_collector.events # Get trace events captured during solving to include in the payload
    final_result = satisfiable
    return {
        "solver_id": "brute_force",
        "solver_name": "Brute Force",
        "satisfiable": satisfiable, 
        "res": final_result,    
        "trace": trace,
        "summary": build_summary("brute_force", "Brute Force", trace, satisfiable, assignment_table, formula),
    }


"""Convenience wrapper for file-based solving. This is useful for testing and can be called from the command line. The website visualiser will call solve_formula() directly with in-memory clauses, so this wrapper is not used by the visualiser but is still helpful for standalone testing"""
def solve_file(file_path):
    clauses = scan_file(file_path)
    return solve_formula(clauses)