import numpy as np
import os
# 3-convert-cnf-to-dimacs


"""
Scan a .cnf DIMACS file and converts it into a CNF numpy array

Note: In a .cnf file:
- p: problem line marker
- cnf: the format
- number of variables 
- number of clauses
"""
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
                    if lit == 0:  # 0 marks end of clause in DIMACS
                        break
                    clause.append(lit)
            if clause:  # Only add non-empty clauses
                res.append(clause)
    return np.array(res, dtype=int)


"""
Turn all literals into true and false. Negations take into affect here aswell
"""
def apply_assignment(cnf, assignment):
    res = []
    for clause in cnf:
        new_clause = []
        for literal in clause:
            if literal > 0:
                val = assignment.get(literal)
            else:
                val = not assignment.get(literal)   # There's a Negation in this literal
            new_clause.append(val)
        res.append(new_clause)

    print(f"Applied Assignment Formula: {res}")
    res = np.array(res)
    return res


"""
Find out the value of each clase. If at any point, a clause is False, it is unsatisfiable therefore stop evaluating and return False
"""
def evaluate(cnf):
    for clause in cnf:
        # If no literal in the clause is True, the clause is False (OR logic)
        if not np.any(clause):
            return False
    return True


"""
- Variables are represented by numbers ie. 1, 2, 3 for A, B, C
- Clauses are represented by brackets, in which contain OR eg. [1,2] = A ∨ B
- Formulas with clauses are an array which contains AND eg. [[1],[2]] = A ∧ B
- Negation is represented by negative numbers eg. -1 = ¬A
"""
def main():
    rel_path = os.path.dirname(os.path.abspath(__file__))
    cnf = scan_file(os.path.join(rel_path, "data", "demo.cnf"))
    assignment = {1: True, 2: False, 3: True}

    res = apply_assignment(cnf, assignment)
    res = evaluate(res)
    
    if res == True: 
        print("Formula is Satisfiable")
    if res == False:
        print("Formula is Unsatisfiable")

if __name__ == "__main__":
    main()