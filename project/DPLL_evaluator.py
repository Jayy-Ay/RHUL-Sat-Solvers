import numpy as np
import os


"""
This scans a DIMACS formatted CNF file and converts it into a 2D numpy array where each sub-array represents a clause and contains integers representing literals.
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
        if -literal not in all_literals:      # If there's no opposite polarity, it's a pure literal
            if literal > 0:
                assignment[literal] = True
            else:
                assignment[abs(literal)] = False
    
    print(f"Pure Literal Assignments: {assignment}")
    return assignment

class Literal:
    def __init__(self, value, assign=False, pure=False,decide=False):
        self.value = value
        self.pure = pure
        self.assign = assign
        self.decide = decide


class DPLLEvaluator:
    def __init__(self, formula, assignments):
        self.formula = formula
        self.assignments = assignments


    """
    I hate long functions so this function is made to add assignments to literals. Accounds for NOT too. You will see me use this throughout the DPLL implementation
    """
    def assign_variable(self, literal):
        literal = abs(literal)
        if literal > 0:
            self.assignments[literal] = True
        else:
            self.assignments[literal] = False


    """
    This function implements the Unit Propagation rule of DPLL. It scans through the formula for unit clauses (clauses with only one literal) or clauses where all but one literal are False, and assigns the necessary value to satisfy those clauses.
    """
    def unit_propagate(self):
        for clause in self.formula:
            # CASE 1: Find unit clauses
            if len(clause) == 1:
                # Assign the only literal in the unit clause to make the clause True
                self.assign_variable(clause[0])
            
            # CASE 2: All literals but one are False
            if len(clause) > 1:
                false_count = 0
                unassigned_literal = None
                for literal in clause:
                    val = abs(literal)
                    if val in self.assignments:
                        assign_val = self.assignments[val]
                        if (literal > 0 and assign_val == False) or (literal < 0 and assign_val == True):
                            false_count += 1
                    else:
                        unassigned_literal = literal

                # If all but one literal are False, assign the unassigned literal to make the clause True
                if false_count == len(clause) - 1 and unassigned_literal is not None:
                    self.assign_variable(unassigned_literal)

    
    def decide():
        
        return

    def fail():
        return

    def backtrack():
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

    DPLLevaluator = DPLLEvaluator(cnf, assignments)
    res = DPLLevaluator.unit_propagate()
    
    if res == True:
        print("Formula is Satisfiable")
        return True
    if res == False:
        print("Formula is Unsatisfiable")
        return False


if __name__ == "__main__":
    main()