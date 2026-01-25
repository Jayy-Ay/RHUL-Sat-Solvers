import numpy as np
import os

"""
Scan a .cnf DIMACS file and converts it into a CNF numpy array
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