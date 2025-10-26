import numpy as np
import os

class ClassicalDPLLEvaluator:
    def __init__(self, memory, cnf):
        self.memory = memory
        self.cnf = cnf

    def unit_propagate(self):
        return

    def pure_literal(self):
        return
    
    def decide(Self):
        return
    
    def fail(self):
        return
    
    def backtrack(self):
        return
    
    
    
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
- Variables are represented by numbers ie. 1, 2, 3 for A, B, C
- Clauses are represented by brackets, in which contain OR eg. [1,2] = A ∨ B
- Formulas with clauses are an array which contains AND eg. [[1],[2]] = A ∧ B
- Negation is represented by negative numbers eg. -1 = ¬A
"""
def main():
    rel_path = os.path.dirname(os.path.abspath(__file__))
    cnf = scan_file(os.path.join(rel_path, "data", "demo.cnf"))

    res = apply_assignment(cnf)
    res = evaluate(res)
    
    if res == True: 
        print("Formula is Satisfiable")
        return True
    if res == False:
        print("Formula is Unsatisfiable")
        return False

if __name__ == "__main__":
    main()