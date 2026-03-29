"""
Classical CDCL Algorithm Implementation with Restart Rule
"""
import numpy as np
import os

formula = []                  # List of clauses
partial_assignment = []       # (literal, is_decision, forced_clase) pairs
assignment_table = dict()     # var -> assigned value (True/False/None for unassigned)
decision_level_table = dict() # var -> decision level
reason_table = dict()         # var -> clause that implied it (None for decisions)
curr_decision_level = 0       # To easily assign decision levels
RESTART_THRESHOLD = 5         # Fixed conflict threshold for triggering restart


"""
Scan a .cnf DIMACS file and converts it into a CNF numpy array
"""
def scan_file(file_path):
    res = []
    with open(file_path, "r") as file:
        for line in file:
            clause = []

            # Skip comments / problem line
            if line.startswith('c') or line.startswith('p'): # Skip comments / problem line
                continue

            for literal in line.strip().split(" "):
                if literal:
                    lit = int(literal)
                    if lit == 0:        # 0 marks end of clause in DIMACS
                        break
                    clause.append(lit)
            if clause:                  # Only add non-empty clauses
                res.append(clause)
    return res


"""
Initialize the assignment, decision level and reason tables.
"""
def initialize_tables():
    global formula
    global assignment_table
    global decision_level_table
    global reason_table

    for clause in formula:  
        for literal in set(abs(l) for l in clause):
            assignment_table[literal] = None
            decision_level_table[literal] = 0
            reason_table[literal] = None
    return assignment_table, decision_level_table, reason_table # For testing purpsoes


"""
Add an assignment and decision_level to a literal. Does more based on conditions:
- lit: The literal to assign (can be +ve or -ve)
- polarity: The boolean value to assign (True or False)
- forced_class: If assigned due to BCP, get the class the forced the assingment
- decision: Mark as a decision literal (True) or regular (False)
- raw: If True, assigns the literal directly without considering its sign. If False, considers the sign of the literal for assignment.
"""
def assign(lit, polarity, forced_class=None, decision=False, raw=False): # No space between the "=" according to PEP 8 Coding Standard
    global partial_assignment
    global assignment_table
    global decision_level_table
    global reason_table
    global curr_decision_level

    # If raw, assign directly w/o considering sign
    # Else assign in a way where the assignment is the desired polarity even if the literal is negated
    val = abs(lit)
    if raw:
        assignment_table[val] = polarity
    elif lit > 0:
        assignment_table[val] = polarity
    else:
        assignment_table[val] = not polarity
    
    partial_assignment.append((val, decision, forced_class)) # Assignment, whether it's a decision, the clause that forced it
    decision_level_table[val] = curr_decision_level          # Assign current decision level to the lit
    reason_table[val] = forced_class                         # Store the clause that forced the assignment (if any)
    return assignment_table, decision_level_table, reason_table # For testing purposes


"""
This step is considered as Pre-Processing. This  goes through the formula and tracks seen positive and negative literals using sets. If there's 'a literal that appears only in one form (+ve OR -ve), add that to assignment table. +ve are assigned to True, -ve are assigned to False. Leave N/A literals as None (unassigned).
"""
def pure_literal():
    global formula
    global assignment_table

    pos_seen = set()
    neg_seen = set()
    for clause in formula:
        for lit in clause:
            if lit > 0:
                pos_seen.add(lit)
            else:
                neg_seen.add(abs(lit)) # Store the var number
    
    # Check for pure literals and assign using the assign() function
    # Pure literals are not decisions - they're forced at decision level 0
    for lit in assignment_table.keys():
        if lit in pos_seen and lit not in neg_seen:   # Only seen as +ve
            assign(lit, True, decision=False, raw=True)
        elif lit in neg_seen and lit not in pos_seen: # Only seen as -ve
            assign(lit, False, decision=False, raw=True)
    return assignment_table # For testing purposes


"""
This function implements the Unit Propagation rule/Boolean Constraint Propagation (BCP). It repeatedly scans through the formula for unit clauses or clauses where all but one literal are False, and assigns the necessary value to satisfy. Continues until a no more propagations possible. Note that all propagations happen at the current decision level.
"""
def unit_propagate():
    global formula
    global assignment_table

    while True:
        is_clause_modified = False

        for clause in formula:
            # CASE 1: Unit clauses. Assign the only literal in the unit clause to make the clause True
            if len(clause) == 1:
                lit = clause[0]
                val = abs(lit)
                if assignment_table[val] is None:  # Only assign if not already assigned
                    assign(lit, True, clause)
                    is_clause_modified = True
                    break
            
            # CASE 2: All literals but one are False
            num_false = 0            # Number of "Falses" in the clause
            num_unassigned = 0       # Number of unassigned literals
            lonely_lit = None        # The only unassigned literal in the clause
            clause_satisfied = False # Check if clause is already satisfied
            
            for lit in clause:
                val = abs(lit)
                if assignment_table[val] is None:
                    num_unassigned += 1
                    lonely_lit = lit
                elif (lit > 0 and assignment_table[val] is True) or (lit < 0 and assignment_table[val] is False):
                    clause_satisfied = True # At least 1 literal is true, clause is satisfied
                    break
                else: # Literal is assigned but does not satisfy the clause, count as false
                    num_false += 1
            
            # If exactly 1 unassigned literal and all others are false (and clause not satisfied)
            if not clause_satisfied and num_unassigned == 1 and lonely_lit is not None:
                assign(lonely_lit, True, clause)
                is_clause_modified = True
                break

        if not is_clause_modified:
            break
    return assignment_table # For testing purposes

"""
Make a decision on an unassigned literal by assigning it a default polarity (True or False). This function scans the assignment table for the first unassigned literal and assigns it the specified default polarity, marking it as a decision literal. This also increments the decision level.
- default_polarity: The boolean value to assign to the chosen literal (True or False)
"""
def decide(default_polarity=True):
    global assignment_table
    global decision_level_table
    global curr_decision_level

    curr_decision_level += 1 # Increase by 1

    # Find the first found unassigned literal to make a decision on
    for lit, val in assignment_table.items():
        if val is None:
            assign(lit, default_polarity, decision=True)  # Mark as decision literal (arbitrarily choosing 'default_polarity' value)
            break
    return assignment_table, decision_level_table, curr_decision_level # For testing purposes


"""
Go through the formula and check each clause. Check if there's a clause that is false and if there is at least a clause that is false. Call the conflict function. 
"""
def check():
    global formula
    global assignment_table

    for clause in formula: # Go through the formula and check each clause
        clause_satisfied = False
        all_assigned = True
        
        for lit in clause:
            val = abs(lit)

            # If there's an unassigned lit, skip
            if assignment_table[val] is None:
                all_assigned = False
                break
            
            # If there's a lit that is true, clause is satisfied, skip to next clause
            if (lit > 0 and assignment_table[val] is True) or (lit < 0 and assignment_table[val] is False):
                clause_satisfied = True
                break
        
        # Conflict Found - If all lit are assigned but clause is not satisfied
        if all_assigned and not clause_satisfied:
            print(f"check(): Conflict detected in clause {clause}")
            return True, clause
    return False, None
    
"""
This function performs conflict analysis to find the Unique Implication Point (UIP), determines the backjump level, backjumps to that level, and learns a new clause and adds it to the formula to prevent the same conflict from happening again. The learned clause is derived from the conflict clause and the reason clauses of the propagated literals at the current decision level.
"""
def explain(conflict_clause):
    global reason_table
    global decision_level_table
    global curr_decision_level
    
    learned_clauses = list(conflict_clause) # For adding/removing lits during analysis
    learned_lits = {abs(lit) for lit in learned_clauses} # Lits already in clause
    seen_lits = set() # Lits already resolved to prevent cycle
    
    while True:
        # 1-UNIQUE IMPLICATION POINT: Count current-level lits and stop at 1
        current_level_lits = [lit for lit in learned_clauses if decision_level_table[abs(lit)] == curr_decision_level]
        if len(current_level_lits) <= 1:
            break

        # Pick most recently propagated current-level lit that hasn't been resolved yet, pick it for resolution
        current_lit = None
        current_level_lits = {abs(l) for l in current_level_lits}
        for lit, _, _ in reversed(partial_assignment): # Reversed because we want to go in reverse chronological order
            if (lit in current_level_lits and reason_table[lit] is not None and lit not in seen_lits):
                current_lit = lit
                break

        # RESOLUTION: Merge reason clause into the learned clause by removing the current lit and adding the other lit
        learned_clauses = [lit for lit in learned_clauses if abs(lit) != current_lit]
        learned_lits.discard(current_lit)
        if reason_table[current_lit] is not None:
            for lit in reason_table[current_lit]:
                val = abs(lit)
                if val != current_lit and val not in seen_lits and val not in learned_lits:
                    learned_clauses.append(lit)
                    learned_lits.add(val)

        seen_lits.add(current_lit)

    # Backjump level = 2nd-highest decision level in learned clause
    if learned_clauses:
        levels = sorted(set(decision_level_table[abs(lit)] for lit in learned_clauses), reverse=True)
        backjump_level = levels[1] if len(levels) > 1 else 0
    else:
        backjump_level = 0

    backjump(backjump_level)
    learn(learned_clauses)
    return learned_clauses, backjump_level # For testing purposes

"""
This function backjumps to a specific decision level by unassigning all literals assigned at levels above the target level. If no target level is specified, it backjumps to the most recent decision literal. If there are no decision literals to backjump to, it returns False indicating that the formula is unsatisfiable.Note that it flips the decision literal, and decreasing the current decision level.
"""
def backjump(target_level=None):
    global partial_assignment
    global assignment_table
    global decision_level_table
    global reason_table
    global curr_decision_level

    # No assignments to backjump from, formula is unsatisfiable
    if not partial_assignment:
        return False

    if target_level is None:
        # Backjump to most recent decision lit. Unassign all lits up to and including decision lit, flip decision lit, mark as a decision
        while partial_assignment:
            lit, is_decision, _ = partial_assignment.pop() # Get the most recent assignment
            assignment_table[lit] = None
            decision_level_table[lit] = 0 
            reason_table[lit] = None

            if is_decision:                                           # If decision lit, flip and break
                old_val = assignment_table[lit]                       # Save value before clearing
                assignment_table[lit] = None
                assign(lit, not old_val, decision=True)               # Flip the assignment, mark as a decision
                curr_decision_level -= 1                              # Decrease decision level
                break
    else:
        # Backtrack to specific decision level, unassign all lits assigned at levels above the target level.
        while partial_assignment and curr_decision_level > target_level:
            lit, is_decision, _ = partial_assignment.pop()
            assignment_table[lit] = None
            decision_level_table[lit] = 0
            reason_table[lit] = None
            
            if is_decision:
                curr_decision_level -= 1
    return partial_assignment, assignment_table, decision_level_table, reason_table, curr_decision_level # For testing purposes


"""
Add the learned clause to main formula. The learned clause is derived from the conflict clause and the reason clauses of the propagated literals at the current decision level.
"""
def learn(learned_clause):
    global formula
    formula.append(learned_clause) # Add the learned clause to the formula
    print(f"learn(): Learned new clause {learned_clause} added to formula")
    return learned_clause # For testing purposes


"""
This function implements the Restart Rule. It removes all assignments made above decision level 0 and restarts the search from level 0, while keeping all learned clauses in the formula. This allows the solver to keep useful conflict information, but try a fresh search path from the root level.
"""
def restart():
    global partial_assignment
    global assignment_table
    global decision_level_table
    global reason_table
    global curr_decision_level

    while partial_assignment:
        lit, _, _ = partial_assignment[-1] # Check the most recent assignment's decision level
        if decision_level_table[lit] == 0: # If we've reached decision level 0, stop backjumping further
            break
        
        # Start resetting everything for the current assignment and pop it from the stack
        lit, _, _ = partial_assignment.pop()
        assignment_table[lit] = None
        decision_level_table[lit] = 0
        reason_table[lit] = None
    curr_decision_level = 0
    
    print("restart(): Restarted search from decision level 0")
    return partial_assignment, assignment_table, decision_level_table, reason_table, curr_decision_level # For testing purposes

"""
Main CDCL loop
"""
def CDCL():
    global partial_assignment
    global assignment_table
    global formula
    global curr_decision_level

    # Initialize tables and pre-processing
    initialize_tables()
    pure_literal() # Handle pure literals first to simplify the formula before starting the main CDCL loop
    num_conflicts_since_restart = 0
    
    while True:
        # PROPAGATE - Boolean Constraint Propagation
        unit_propagate()
        
        # CHECK for conflicts
        has_conflict, conflict_clause = check()
        if has_conflict:
            # Conflict at decision level 0 means formula is UNSATISFIABLE
            if curr_decision_level == 0:
                print("CDCL(): Formula is UNSATISFIABLE - Conflict at decision level 0")
                return False, partial_assignment, assignment_table, decision_level_table, reason_table, curr_decision_level # For testing purposes
                
            # EXPLAIN - Conflict analysis, backjump, and learn
            explain(conflict_clause)
            num_conflicts_since_restart += 1

            # RESTART - Return to decision level 0 after a fixed number of conflicts
            if num_conflicts_since_restart >= RESTART_THRESHOLD:
                restart()
                num_conflicts_since_restart = 0
            continue
            
        # CHECK if all variables are assigned (SATISFIABLE)
        if all(val is not None for val in assignment_table.values()):
            print("CDCL(): Formula is SATISFIABLE")
            return True, partial_assignment, assignment_table # For testing purposes
            
        # DECIDE - Make a decision on unassigned variable
        decide()


if __name__ == "__main__":
    # Initialize and run CDCL
    path = os.path.dirname(os.path.abspath(__file__))
    formula = scan_file(os.path.join(path, 'data', 'with_pure_literal.cnf'))
    print(f'Formula loaded: {formula}')
    
    result, assignments, table = CDCL()
    print(f'Result: {result}')
    print(f'Final assignment: {table}')
