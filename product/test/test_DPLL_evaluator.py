r"""
To run, cd ...\PROJECT\project 
Then "python -m pytest test/test_DPLL_evaluator.py -v"
"""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import DPLL_evaluator

def test_scan_file():
    rel_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cnf_path = os.path.join(rel_dir, "data", "with_pure_literal.cnf")
    cnf_formula = DPLL_evaluator.scan_file(cnf_path)
    assert cnf_formula.tolist() == [[1, 2], [-2, 3], [4, 1], [-5, 2], [3, -1]]

def test_pure_literal():
    rel_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cnf = DPLL_evaluator.scan_file(os.path.join(rel_dir, "data", "with_pure_literal.cnf"))
    result = DPLL_evaluator.pure_literal(cnf)
    assert result == {3: True, 4: True, 5: False}