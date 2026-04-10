r"""
To run, cd ...\PROJECT\project 
Then "python -m pytest test/test_cnf_evaluator.py -v"
"""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from product.solver import cnf_evaluator


# Test DIMACS parsing for the demo CNF file.
def test_scan_file():
    rel_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cnf_path = os.path.join(rel_dir, "data", "demo.cnf")
    cnf_formula = cnf_evaluator.scan_file(cnf_path)
    assert cnf_formula == [[1, -2], [2, 3]]


# Test applying an assignment across each clause in the formula.
def test_apply_assignment():
    cnf_formula = [[1, -2], [2, 3]]
    assignment = {1: True, 2: False, 3: True}
    res = cnf_evaluator.apply_assignment(cnf_formula, assignment)
    assert res == [[True, True], [False, True]]
    assert cnf_evaluator.evaluate(res) == True


# Test CNF evaluation for satisfied and unsatisfied clause combinations.
def test_evaluate():
    assert cnf_evaluator.evaluate([[True, True], [False, True]]) == True  
    assert cnf_evaluator.evaluate([[True, True], [True, True]]) == True   
    assert cnf_evaluator.evaluate([[False, False], [True, True]]) == False  # 1st clause fails
