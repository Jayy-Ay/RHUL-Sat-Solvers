import numpy as np
import os

formula = []                  # List of clauses
partial_assignment = []       # (literal, is_decision, forced_clase) pairs
assignment_table = dict()     # var -> assigned value (True/False/None for unassigned)
decision_level_table = dict() # var -> decision level
reason_table = dict()         # var -> clause that implied it (None for decisions)
curr_decision_level = 0       # To easily assign decision levels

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
    return np.array(res, dtype=int)


"""
Initialize the assignment, decision level and reason tables.
"""
def initialize_tables():
    global formula
    global assignment_table
    global decision_level_table
    global reason_table

    for clause in formula:  
        for literal in np.unique(np.abs(clause)):
            assignment_table[literal] = None
            decision_level_table[literal] = 0
            reason_table[literal] = None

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

    val = abs(lit)
    if raw:                              # If raw, assign directly w/o considering sign
        assignment_table[val] = polarity
    elif lit > 0:                        # Assign in a way where the assignment is the desired polarity even if the literal is negated
        assignment_table[val] = polarity
    else:
        assignment_table[val] = not polarity

    partial_assignment.append((val, decision, forced_class)) # Store the assignment along with whether it's a decision and the clause that forced it (if applicable)
    decision_level_table[val] = curr_decision_level # Assign the current decision level to the variable
    reason_table[val] = forced_class if not decision else None # If it's a decision, it has no reason clause, otherwise store the clause that forced the assignmen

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


"""
This function implements the Unit Propagation rule/Boolean Constraint Propagation (BCP). It repeatedly scans through the formula for unit clauses or clauses where all but one literal are False, and assigns the necessary value to satisfy. Continues until a no more propagations possible. Note that all propagations happen at the current decision level.
"""
def unit_propagate():
    global formula
    global assignment_table
    
    # Continue propagating until no more changes are made
    propagated = True
    while propagated:
        propagated = False
        
        for clause in formula:
            # CASE 1: Unit clauses. Assign the only literal in the unit clause to make the clause True
            if len(clause) == 1:
                lit = clause[0]
                val = abs(lit)
                if assignment_table[val] is None:  # Only assign if not already assigned
                    assign(lit, True, clause)
                    propagated = True
            
            # CASE 2: All literals but one are False
            num_false = 0             # Number of "Falses" in the clause
            num_unassigned = 0        # Number of unassigned literals
            lonely_lit = None         # The only unassigned literal in the clause
            clause_satisfied = False  # Check if clause is already satisfied
            
            for lit in clause:
                val = abs(lit)
                if assignment_table[val] is None:
                    num_unassigned += 1
                    lonely_lit = lit
                elif (lit > 0 and assignment_table[val] is True) or (lit < 0 and assignment_table[val] is False):
                    clause_satisfied = True  # At least 1 literal is true, clause is satisfied
                    break
                else: # Literal is assigned but does not satisfy the clause, count as false
                    num_false += 1
            
            # If exactly one unassigned literal and all others are false (and clause not satisfied)
            if not clause_satisfied and num_unassigned == 1 and lonely_lit is not None:
                assign(lonely_lit, True, clause)
                propagated = True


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
            assign(lit, default_polarity, decision=True)  # mark as decision literal (arbitrarily choosing 'default_polarity' value)
            break

    return partial_assignment, assignment_table