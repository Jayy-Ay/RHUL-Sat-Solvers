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

    partial_assignment.append((val, decision, forced_class))
    decision_level_table[val] = curr_decision_level
    reason_table[val] = forced_class if not decision else None