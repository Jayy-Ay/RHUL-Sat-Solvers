"""
Simple CNF parsing and evaluation helpers.

This file is intentionally small. It is basically the "read a CNF,
turn lits into True/False, then see if every clause survives"
version of the project.
"""
import random


"""Scan a DIMACS .cnf file and turn it into a list of clauses. In DIMACS:
- lines starting with `c` are comments
- lines starting with `p` are the problem line
- `0` marks the end of one clause"""
def scan_file(file_path):
    res = []
    with open(file_path, "r", encoding="utf-8") as file:
        current_clause = []
        for line in file:
            stripped = line.strip()
            # Skip comments / problem line / blank lines.
            if not stripped or stripped.startswith("c") or stripped.startswith("p"):
                continue

            for literal_text in stripped.split():
                lit = int(literal_text)
                if lit == 0:
                    # 0 means "that clause is done" in DIMACS.
                    res.append(list(current_clause))
                    current_clause = []
                    continue
                current_clause.append(lit)
    return res


"""Turn each lit in the CNF into True/False using the given assignment. If no assignment is passed in, we make one up randomly so the helper can still be run on its own from `main()`"""
def apply_assignment(cnf, assignment=None):
    if assignment is None:
        max_variable = max((abs(lit) for clause in cnf for lit in clause), default=0)
        assignment = {var: random.choice([True, False]) for var in range(1, max_variable + 1)}

    res = []
    for clause in cnf:
        new_clause = []
        for lit in clause:
            var = abs(lit)
            val = assignment.get(var)
            # +ve lits keep the var's val. -ve lits flip it because they mean NOT x.
            new_clause.append(val if lit > 0 else not val)
        res.append(new_clause)
    return res


"""Evaluate a CNF that already has lit truth vals in it. CNF is AND of clauses, and each clause is OR of lits, so the first clause with no `True` val makes the whole thing unsatisfied. """
def evaluate(cnf):
    for clause in cnf:
        if not any(clause):
            return False
    return True