import numpy as np
import os
    
def scan_file(file_path):
    res = []
    with open(file_path, "r") as file:
        for line in file:
            clause = []

            # Skip comments / problem line
            if line.startswith('c') or line.startswith('p'):
                continue

            for literal in line.strip().split(" "):
                if literal:
                    lit = int(literal)
                    if lit == 0:            # 0 marks end of clause in DIMACS
                        break
                    clause.append(lit)
            if clause:                      # Only add non-empty clauses
                res.append(clause)
    return np.array(res, dtype=int)

"""
Modern DPLL Systems use Pure Literal step/transition rule as pre-processing instead for efficiency purposes. 
This checks the entire formula. If there's a literal that is only ever positive or negative throughout, then just automatically assign the value (postive = True, negation/negative = False)
"""
def pure_literal(cnf):
    assignment = {}
    all_literals = set()

    # Get all the unique literals in the formula
    for clause in cnf:
        for literal in clause:
            all_literals.add(literal)

    # Check for pure literals
    for literal in all_literals:
        if -literal not in all_literals:      # Pure Literal found
            var = abs(literal)
            if literal > 0:
                assignment[var] = True
            else:
                assignment[var] = False
    
    print(f"Pure Literal Assignments: {assignment}")
    return assignment

def unit_propagate():
    return

def decide():
    return

def fail():
    return

def backtrack():
    return

def DPLL(formula, assignments, M):

    return


"""
- Variables are represented by numbers ie. 1, 2, 3 for A, B, C
- Clauses are represented by brackets, in which contain OR eg. [1,2] = A ∨ B
- Formulas with clauses are an array which contains AND eg. [[1],[2]] = A ∧ B
- Negation is represented by negative numbers eg. -1 = ¬A
"""
def main():
    rel_path = os.path.dirname(os.path.abspath(__file__))
    cnf = scan_file(os.path.join(rel_path, "data", "with_pure_literal.cnf"))

    # Preprocessing: Check for pure literals, and auto assign them
    assignments = pure_literal(cnf)
    print(f"Initial Assignments from Pure Literals: {assignments}")

    # res = DPLL(cnf, assignments, [])     # Formula, each literal assignments, and the DPLL decisions

    # if res == True:
    #     print("Formula is Satisfiable")
    #     return True
    # if res == False:
    #     print("Formula is Unsatisfiable")
    #     return False

if __name__ == "__main__":
    main()