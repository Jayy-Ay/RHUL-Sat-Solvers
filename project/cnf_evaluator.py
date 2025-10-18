import numpy as np
# 3-convert-cnf-to-dimacs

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
    cnf = np.array([[1, -2],[2, 3]], dtype=int) # (A ∨ ¬B) ∧ (B ∨ C)
    assignment = {1: True, 2: False, 3: True}

    res = apply_assignment(cnf, assignment)
    res = evaluate(res)
    
    if res == True: 
        print("Formula is Satisfiable")
    if res == False:
        print("Formula is Unsatisfiable")


if __name__ == "__main__":
    main()