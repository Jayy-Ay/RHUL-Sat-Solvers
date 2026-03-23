"""
Classical DPLL Algorithm Implementation
- Uses chronological backtracking
- Uses pure literal elimination throughout the solving process (not just pre-processing)
"""
import numpy as np
import os

formula = []
assignment_table = dict()
partial_assignment = [] # (literal, is_decision) pairs

"""
This scans a DIMACS formatted CNF file and converts it into a 2D list where each sub-list represents a clause and contains integers representing literals.
+ve integers represent literals (e.g., 1 for A). -ve integers represent negated literals (e.g., -1 for ¬A). Each clause is terminated by a 0 in the DIMACS format.
- file_path: Path to the .cnf DIMACS file
"""
def scan_file(file_path):
    global formula

    with open(file_path, 'r') as file:
        for line in file:
            clause = []

            # Skip comments / problem line
            if line.startswith('c') or line.startswith('p'):
                continue

            for lit in line.strip().split(' '):
                if lit:
                    lit = int(lit)
                    if lit == 0:       # 0 marks end of clause in DIMACS
                        break
                    clause.append(lit)
            if clause:                     # Only add non-empty clauses
                formula.append(clause)

    print(f'scan_file(): {formula}')
    return formula


"""
Create a assignment table. It finds all unique literals in the formula and initializes them to None (unassigned). This allows for efficient tracking of literal assignments during the DPLL process as the algorithm can quickly look up and update the assignment status of each literal.
"""
def initialize_assignment():
    global formula
    global assignment_table
    
    for clause in formula:  
        for literal in np.unique(np.abs(clause)): # Get absolute value to account for +ve /-ve literals
            assignment_table[literal] = None

    print(f"initialize_assignment(): {assignment_table}")
    return assignment_table


"""
I hate long functions so this function is made to add assignments to literals. Accounts for NOT too. You will see me use this throughout the DPLL implementation.
- lit: The literal to assign (can be +ve or -ve)
- polarity: The boolean value to assign (True or False)
- decision: Mark as a decision literal (True) or regular (False)
- raw: If True, assigns the literal directly without considering its sign. If False, considers the sign of the literal for assignment.
"""
def assign(lit, polarity, decision=False, raw=False): # No spacing between the "=" according to PEP 8 Coding Standard
    global assignment_table
    global partial_assignment

    val = abs(lit)
    if raw:                                 # If raw, assign directly without considering sign
        assignment_table[val] = polarity
    else:                                   # Assign in a way where the assignment is the desired polarity even if the literal is negated
        if lit > 0:
            assignment_table[val] = polarity
        else:
            assignment_table[val] = not polarity

    partial_assignment.append((val, decision)) # Track partial assignments with decision flag
    print(f"assign(): {lit} = {assignment_table[val]}")
    return assignment_table, partial_assignment # For testing purposes


"""
Classical DPLL uses pure literal elimination throughout the solving process\. This function checks the unsatisfied clauses under the current assignment to find literals that only appear in one polarity among those clauses. It skips already satisfied clauses and already assigned variables, then assigns pure literals accordingly. +ve are assigned to True, -ve are assigned to False.
"""
def pure_literal():
    global formula
    global assignment_table
    
    pos_seen = set()
    neg_seen = set()
    for clause in formula:
        # Skip clauses that are already satisfied under current assignment
        clause_satisfied = False
        for lit in clause:
            val = abs(lit)
            if assignment_table[val] is not None:
                if (lit > 0 and assignment_table[val] is True) or (lit < 0 and assignment_table[val] is False):
                    clause_satisfied = True
                    break
        if clause_satisfied:
            continue

        # Only look at unassigned literals in unsatisfied clauses
        for lit in clause:
            val = abs(lit)
            if assignment_table[val] is None: # Only consider unassigned literals
                if lit > 0:
                    pos_seen.add(lit)
                else:
                    neg_seen.add(val) # Store the variable number
    
    # Check for pure literals and assign using the assign() function
    for lit in assignment_table.keys():
        if assignment_table[lit] is not None:
            continue                                                  # Skip already assigned literals
        if lit in pos_seen and lit not in neg_seen:                   # Only seen as +ve
            assign(lit, True, raw=True)  # Assign True directly to the variable
        elif lit in neg_seen and lit not in pos_seen:                 # Only seen as -ve
            assign(lit, False, raw=True)  # Assign False directly to the variable

    print(f"pure_literal(): {partial_assignment, assignment_table}")
    return partial_assignment, assignment_table


"""
This function implements the Unit Propagation rule of DPLL. It scans through the formula for unit clauses (clauses with only one literal) or clauses where all but one literal are False, and assigns the necessary value to satisfy those clauses. Although formal definitions of unit propagation typically focus on 1 time of literal at a time, this implementation continues to apply unit propagation iteratively until no further assignments can be made in a single pass through the formula.
"""
def unit_propagate():
    global formula
    global assignment_table
    
    for clause in formula:
        # CASE 1: Unit clauses. Assign the only literal in the unit clause to make the clause True
        if len(clause) == 1:
            assign(clause[0], True)
        
        # CASE 2: All literals but one are False
        num_false = 0                           # Number of "Falses" in the clause
        lonely_lit = None                       # The only unassigned literal in the clause
        for lit in clause:
            val = abs(lit)
            if (lit < 0 and assignment_table[val] is True) or (lit > 0 and assignment_table[val] is False):  # If literal is -True or +False, count False
                num_false += 1
            elif assignment_table[val] is None: # Find the unassigned literal
                lonely_lit = lit
        if num_false == len(clause) - 1 and lonely_lit is not None: # If all but one literal are False, assign the lonely literal to True
            assign(lonely_lit, True)

    print(f"unit_propagate(): {partial_assignment, assignment_table}")
    return partial_assignment, assignment_table


"""
Make a decision on an unassigned literal by assigning it a default polarity (True or False). This function scans the assignment table for the first unassigned literal and assigns it the specified default polarity, marking it as a decision literal.
- default_polarity: The boolean value to assign to the chosen literal (True or False)
"""
def decide(default_polarity=True):
    global assignment_table

    # Find the first found unassigned literal to make a decision on
    for lit, val in assignment_table.items():
        if val is None:
            assign(lit, default_polarity, decision=True)  # mark as decision literal (arbitrarily choosing 'default_polarity' value)
            break

    print(f"decide(): {partial_assignment, assignment_table}")
    return partial_assignment, assignment_table


"""
Perform backtracking by reverting to the last decision literal and flip its assignment. This function pops literals from the partial_assignment stack until it finds a decision literal, which it then flips in the assignment_table. Non-decision literals unassigned (set to None) and removed from the partial_assignment. Note that pop() is LIFO, destructive (the element is removed), and returns the popped element. This is sort of acting like an atrist Ctrl-Z-ing a bunch of strokes until they undo a mistake.
"""
def backtrack():
    global assignment_table
    global partial_assignment

    # Find the last decision literal to backtrack to
    while partial_assignment:
        lit, is_decision = partial_assignment.pop() # Get the last assigned literal (LIFO)
        if is_decision:
            assign(lit, not assignment_table[lit], decision=False) # Flip the polarity of the decision literal. No longer a decision literal as it must be flipped
            break
        else:
            assignment_table[lit] = None

    print(f"backtrack(): {partial_assignment, assignment_table}")
    return partial_assignment, assignment_table


"""
Check if all literals in the clause are assigned and if the clause is satisfied. First we check if all literals in the clause are assigned. If any literal is unassigned (None), we cannot determine the clause's satisfiability yet, so we return None. If all literals are assigned, we evaluate the clause using 'OR' logic: if any literal evaluates to True, the clause is satisfied (returns True); otherwise, it returns False. FAILSTATE is indicated by returning TRUE as in like "the fail is true"
"""
def fail():
    global formula
    global assignment_table
    global partial_assignment
    
    # Check if there are any decision literals in the current assignment
    if any(is_decision for _, is_decision in partial_assignment):
        return False, partial_assignment, assignment_table        # Fail rule doesn't apply when decision literals exist
    
    # Check each clause to see if any are 'false' clauses under current assignment
    for clause in formula:
        all_assigned = True
        clause_satisfied = False

        # Check if all literals in the clause are assigned and if the clause is satisfied
        for lit in clause:              
            val = abs(lit)
            if assignment_table[val] is None: # If any literal is unassigned, clause might still be satisfiable
                all_assigned = False
                break
        
        # If all literals are assigned, check if clause is satisfied using 'OR' logic (any literal True = clause satisfied)
        if all_assigned:                                      # Checking for 'None' is already done
            lit_val = []
            for lit in clause:
                val = abs(lit)
                if lit > 0:                                   # Regular/+ve literal
                    lit_val.append(assignment_table[val])
                else:                                         # Taking into account negated literal
                    lit_val.append(not assignment_table[val])
            clause_satisfied = any(lit_val)                   # 'OR' means True if any literal is True
        
        # If all literals in clause are assigned and none satisfy it, FAIL
        if all_assigned and not clause_satisfied:
            print("fail(): FailState Detected")
            return True, partial_assignment, assignment_table # FAILSTATE
    print("fail(): No FailState Detected")
    return False, partial_assignment, assignment_table        # No Issues Found


"""
Classical DPLL Main Loop - Pure literal elimination is applied throughout the solving process alongside unit propagation, not just as a pre-processing step.
- Variables are represented by numbers ie. 1, 2, 3 for A, B, C
- Clauses are represented by brackets, in which contain OR eg. [1,2] = A ∨ B
- Formulas with clauses are an array which contains AND eg. [[1],[2]] = A ∧ B
- Negation is represented by negative numbers eg. -1 = ¬A
"""
def main():
    global formula
    global assignment_table
    global partial_assignment

    # Initialize and Initial Simplification
    path = os.path.dirname(os.path.abspath(__file__))                 # Get the path of the CNF file
    scan_file(os.path.join(path, 'data', 'with_pure_literal.cnf'))    # Initialize array formula from CNF in DIMACS format
    initialize_assignment()                                           # Initialize assignment table
    unit_propagate()                                                  # Apply unit propagation
    pure_literal()                                                    # Classical: pure literal applied at every step, including start
    
    # DPLL LOOP
    while True:
        # Check if all variables are assigned (SATISFIABLE)
        if all(val is not None for val in assignment_table.values()):
            print('DPLL(): Formula is SATISFIABLE')
            return True, partial_assignment, assignment_table
        
        # Check for conflicts (UNSATISFIABLE)
        fail_state, _, _ = fail()
        if fail_state:
            print('DPLL(): Formula is UNSATISFIABLE - Conflict detected with no decision literals')
            return False, partial_assignment, assignment_table
        
        # Make a decision on first unassigned literal seen, then simplify
        decide()
        unit_propagate()
        pure_literal()                                                          # Classical: pure literal applied after each decision + propagation
        
        # Check for conflicts after propagation
        fail_state, _, _ = fail()
        if fail_state:                                                          # Conflict detected, backtrack
            if not any(is_decision for _, is_decision in partial_assignment):   # No decision literals left to backtrack to
                print('DPLL(): Formula is UNSATISFIABLE - No more decisions to backtrack')
                return False, partial_assignment, assignment_table
            backtrack()
            unit_propagate()  # Unit propagate after backtrack
            pure_literal()    # Classical: pure literal applied after backtrack too


if __name__ == "__main__":
    main()
