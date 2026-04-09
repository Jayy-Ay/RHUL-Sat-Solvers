"""
Classical CDCL Algorithm Implementation.

- Uses unit propagation / BCP
- Uses conflict analysis and clause learning
- Uses non-chronological backjumping
- Still keeps the trace hooks the website visualiser depends on
"""
from product.util.trace_schema import TraceCollector, build_cdcl_snapshot, build_summary, find_current_pure_literals
from product.util.utils import clone_formula, create_trace_collector, emit_trace, scan_dimacs_file

formula = []                 # List of clauses, -ve means negation
partial_assignment = []      # (lit, is_decision, reason_clause) stack of assignments
assignment_table = {}        # Table for lit and their assignments
decision_level_table = {}    # Table mapping each lit to its decision level
reason_table = {}            # Table mapping each lit to the clause that caused its assignment
origin_table = {}            # Table mapping each lit to assignment origin (decision/propagation/etc.)
curr_decision_level = 0      # Current decision level in the CDCL search
trace_collector = None       # To trace events for the website visualiser


"""Clear all module-level solver state so each run starts fresh"""
def reset_state():
    global formula, partial_assignment, assignment_table, decision_level_table, reason_table, origin_table, curr_decision_level, trace_collector

    formula = []
    partial_assignment = []
    assignment_table = {}
    decision_level_table = {}
    reason_table = {}
    origin_table = {}
    curr_decision_level = 0
    trace_collector = None


"""Build the current website snapshot from the live solver state. This is called by the trace collector when capturing events for the visualiser"""
def _snapshot_state():
    return build_cdcl_snapshot(formula, assignment_table, partial_assignment, decision_level_table, reason_table, origin_table, curr_decision_level)


"""Initialize tracing for this solver run"""
def _set_trace_collector():
    global trace_collector
    trace_collector = create_trace_collector(True, "cdcl_classical", "CDCL Classical", _snapshot_state, TraceCollector)


"""Small wrapper so CDCL code can emit events in one line"""
def _trace(event_type, message, **payload): # Payload: any additional data relevant to the event
    emit_trace(trace_collector, event_type, message, **payload) # Capture curr snapshot and add to trace


"""Scan a DIMACS .cnf file into the global `formula` list"""
def scan_file(file_path):
    global formula
    formula = scan_dimacs_file(file_path)
    return formula


"""Load an in-memory formula. We clone it so solving can mutate safely."""
def load_formula(clauses):
    global formula
    formula = clone_formula(clauses)
    return formula


""" Initialize the assignment, decision-level, reason, and origin tables
Everything starts unassigned. Decision levels start at 0 because nothing
has been chosen yet"""
def initialize_tables():
    global assignment_table, decision_level_table, reason_table, origin_table

    assignment_table = {}
    decision_level_table = {}
    reason_table = {}
    origin_table = {}

    for clause in formula: # Iterate over all clauses and lits to find all vars
        for lit in clause: # Iterate over lits in the clause
            var = abs(lit)
            assignment_table[var] = None 
            decision_level_table[var] = 0
            reason_table[var] = None
            origin_table[var] = None
    return assignment_table, decision_level_table, reason_table


"""Add an assignment and remember why it happened
`forced_class` is kept as-is for older tests/calling code
`raw=True` means assign directly to the var without interpreting the lit sign
`trace_type` / `message` override the default trace event for this assignment"""
def assign(lit, polarity, forced_class=None, decision=False, raw=False, *, trace_type=None, message=None):
    var = abs(lit)

    # If raw=True, assign directly to the var. Otherwise handle negation so -x with True means x=False.
    if raw:
        assignment_table[var] = polarity
    elif lit > 0:
        assignment_table[var] = polarity
    else:
        assignment_table[var] = not polarity

    # Record the assignment in the partial assignment stack, and update reason/level/origin tables.
    partial_assignment.append((var, decision, list(forced_class) if forced_class else None)) 
    decision_level_table[var] = curr_decision_level
    reason_table[var] = list(forced_class) if forced_class else None
    origin_table[var] = (
        trace_type or ("decision" if decision else "unit_propagate" if forced_class else "derived")
    )

    if trace_type:
        _trace(
            trace_type,
            message or f"Assigned x{var}.",
            affected_literal=lit,
            val=assignment_table[var],  # The actual value assigned to the var after handling polarity
            affected_clause=list(forced_class) if forced_class else None, # clause that caused this assignment
            reason_clause=list(forced_class) if forced_class else None,
            is_decision=decision,
        )
    return assignment_table, decision_level_table, reason_table


"""
Pre-processing pure lit step for the classical CDCL flow. If a var only appears in one polarity in the still-relevant part of the formula, we can safely assign it at level 0
"""
def pure_literal():
    # find_current_pure_literals returns a dict mapping var -> polarity (+ve means var appears only as +ve lit, -ve means var appears only as -ve lit)
    pure_literals = find_current_pure_literals(formula, assignment_table)

    for var, pure_literal_value in pure_literals.items():
        if assignment_table[var] is not None:
            continue
        if pure_literal_value > 0: # If pure lit is +ve, we can assign it True. If it's -ve, we assign it False.
            assign(var, True, decision=False, raw=True,
                trace_type="pure_literal",
                message=f"Pure lit elimination set x{var} = True because only x{var} remains in the current formula.")
        else: # If pure lit is -ve, we can assign it False. If it's +ve, we assign it True.
            assign(pure_literal_value, False, decision=False, raw=True,
                trace_type="pure_literal",
                message=f"Pure lit elimination set x{var} = False because only ¬x{var} remains in the current formula.")
    return assignment_table


"""
Boolean Constraint Propagation (BCP) / Unit Propagation
Repeatedly scan for:
- actual unit clauses
- clauses where every lit is false except one lonely unassigned one
"""
def unit_propagate():
    while True:
        is_clause_modified = False

        for clause in formula:
            # CASE 1: actual unit clause.
            if len(clause) == 1:
                lit = clause[0]
                var = abs(lit)
                if assignment_table[var] is None:
                    assign(lit, True, clause,
                        trace_type="unit_propagate",
                        message=f"Unit propagation forced x{var}.")
                    is_clause_modified = True
                    break

            num_false = 0  
            num_unassigned = 0       
            lonely_lit = None        # Tracks lonely lits
            clause_satisfied = False # Track if clause is already satisfied

            for lit in clause:
                var = abs(lit)
                val = assignment_table[var]
                if val is None: # If we see an unassigned lit, track it as a potential lonely lit
                    num_unassigned += 1
                    lonely_lit = lit
                elif (lit > 0 and val is True) or (lit < 0 and val is False): # If we see a satisfied lit, stop
                    clause_satisfied = True
                    break
                else: # Else it's a false lit, count it and keep going
                    num_false += 1

            # CASE 2: clause is not satisfied, and exactly one lit is still free, so that lonely lit is forced.
            if not clause_satisfied and num_unassigned == 1 and lonely_lit is not None:
                assign(lonely_lit, True, clause,
                    trace_type="unit_propagate",
                    message=f"Unit propagation forced x{abs(lonely_lit)} from clause {clause}.")
                is_clause_modified = True
                break

        if not is_clause_modified: # If whole formula no unit propagation opportunity, we are done
            break
    return assignment_table


"""Pick the first unassigned var, raise the level, and branch on it."""
def decide(default_polarity=True):
    global curr_decision_level

    curr_decision_level += 1
    for lit, val in assignment_table.items(): # Iterate through the assignment table to find the first unassigned var
        if val is None: # Assign it with the default polarity and mark it as a decision
            assign(lit, default_polarity, decision=True,
                trace_type="decision",
                message=f"The solver decided x{lit} = {default_polarity} at level {curr_decision_level}.")
            break
    return assignment_table, decision_level_table, curr_decision_level


"""Check any clause is fully assigned and false In the older wording. "did we hit a conflict clause?" step"""
def check():
    for clause in formula:
        clause_satisfied = False
        all_assigned = True

        for lit in clause: # Iterate over lits in the clause to check if it's satisfied or if there are unassigned lits
            var = abs(lit)
            val = assignment_table[var]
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
                affected_clause=clause,
                res=None,
            )
            return True, clause
    return False, None


"""Conflict analysis and clause learning.
- start from the conflict clause
- resolve backwards through reasons
- stop when only one current-level lit remains (UIP-style stop point)
- backjump to the second-highest decision level in the learned clause"""
def explain(conflict_clause):
    learned_clauses = list(conflict_clause)
    learned_lits = {abs(lit) for lit in learned_clauses}
    seen_lits = set()

    while True:
        # 1-UIP style stopping rule: once only one lit from the current decision level remains, stop resolving.
        current_level_lits = [
            lit for lit in learned_clauses if decision_level_table[abs(lit)] == curr_decision_level
        ]
        if len(current_level_lits) <= 1:
            break

        current_lit = None
        current_level_vars = {abs(lit) for lit in current_level_lits}
        for lit, _, _ in reversed(partial_assignment):
            if (
                lit in current_level_vars
                and reason_table[lit] is not None
                and lit not in seen_lits
            ):
                current_lit = lit
                break

        if current_lit is None:
            break

        # Resolution step: remove the chosen lit, then merge in the other lits from the clause that forced it.
        learned_clauses = [lit for lit in learned_clauses if abs(lit) != current_lit]
        learned_lits.discard(current_lit) # .discard: remove from set if present, do nothing if not present

        for lit in reason_table[current_lit] or []:
            var = abs(lit)
            # Only add lits from reason clause not the cur lit and not already in learned clause, to avoid dupes
            if var != current_lit and var not in seen_lits and var not in learned_lits:
                learned_clauses.append(lit)
                learned_lits.add(var)

        seen_lits.add(current_lit)

    # Backjump level = second-highest decision level in the learned clause.
    if learned_clauses:
        levels = sorted(
            {decision_level_table[abs(lit)] for lit in learned_clauses},
            reverse=True,
        )
        backjump_level = levels[1] if len(levels) > 1 else 0
    else:
        backjump_level = 0

    _trace(
        "conflict_analysis",
        f"Conflict analysis produced learned clause {learned_clauses} with backjump level {backjump_level}.",
        affected_clause=conflict_clause,
        learned_clause=learned_clauses,
        backjump_level=backjump_level,
    )
    backjump(backjump_level)
    learn(learned_clauses)
    return learned_clauses, backjump_level


"""
Backjump to a target decision level by clearing everything above it.

This is not ordinary chronological backtracking. We jump straight to the
level learned from conflict analysis and clear every assignment above it.
"""
def backjump(target_level=None):
    global curr_decision_level

    if not partial_assignment: # If no assignments to backjump over, just return the current state
        return False

    if target_level is None: # If no target level provided, backjump one level up from the current level
        target_level = max(curr_decision_level - 1, 0)

    revert_vars = []
    while partial_assignment:
        var = partial_assignment[-1][0] # Look at the most recent assignment's var to check its level against target level
        if decision_level_table[var] <= target_level: # If we have backjumped past all higher levels, we are done
            break

        # Anything above the target level belongs to the branch we are leaving
        var, _, _ = partial_assignment.pop() # Remove from partial assignment, add the var to the revert list
        revert_vars.append(var)
        assignment_table[var] = None
        decision_level_table[var] = 0
        reason_table[var] = None
        origin_table[var] = None

    curr_decision_level = target_level
    _trace(
        "backjump",
        f"Backjumped to decision level {target_level}.",
        backjump_level=target_level,
        revert_vars=revert_vars,
    )
    return partial_assignment, assignment_table, decision_level_table, reason_table, curr_decision_level


"""Add the learned clause back into the main formula."""
def learn(learned_clause):
    formula.append(list(learned_clause))
    _trace(
        "learned_clause",
        f"Learned clause {learned_clause} was added to the formula.",
        learned_clause=learned_clause,
        affected_clause=learned_clause,
    )
    return learned_clause


"""
Main CDCL loop.
- pre-process a bit
- propagate
- check for conflict
- explain / learn / backjump if needed
- otherwise decide again
"""
def CDCL():
    initialize_tables()
    _set_trace_collector()
    _trace(
        "formula_loaded",
        f"Loaded formula with {len(formula)} clauses and {len(assignment_table)} vars.",
        affected_clause=None,
        solved=False,
        res=None,
    )
    pure_literal()

    while True:
        unit_propagate()

        has_conflict, conflict_clause = check()
        if has_conflict and conflict_clause is not None:
            if curr_decision_level == 0: # Conflict at level 0, the formula is unsat
                _trace(
                    "res",
                    "The formula is unsatisfiable because a conflict was found at decision level 0.",
                    solved=True,
                    res="UNSAT",
                )
                return (False, partial_assignment, assignment_table, decision_level_table, reason_table, curr_decision_level)

            # Conflict above level 0 means we analyse it, learn from it, then continue from backjumped state
            explain(conflict_clause)
            continue
        
        # If no conflict, but all vars assigned, we are sat. Otherwise keep going with another decision
        if all(assignment_table[var] is not None for var in assignment_table):
            _trace(
                "res",
                "The formula is satisfiable.",
                solved=True,
                res="SAT",
            )
            return True, partial_assignment, assignment_table

        decide()


"""Website-facing wrapper that returns the standard solver payload."""
def solve_formula(clauses):
    reset_state()
    load_formula(clauses)
    res = CDCL()
    satisfiable = res[0] is True
    trace = trace_collector.events
    final_result = satisfiable
    return {
        "solver_id": "cdcl_classical",
        "solver_name": "CDCL Classical",
        "satisfiable": satisfiable,
        "res": final_result,
        "trace": trace,
        "summary": build_summary("cdcl_classical", "CDCL Classical", trace, satisfiable, assignment_table, formula),
    }


"""Convenience wrapper for file-based solving."""
def solve_file(file_path):
    clauses = scan_file(file_path)
    return solve_formula(clauses)