r"""
To run, cd ...\PROJECT\product 
Then "python -m pytest test/test_DPLL_classical_evaluator.py -v"
"""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import DPLL_classical_evaluator

def test_scan_file():
    # Reset globals
    DPLL_classical_evaluator.formula = []
    DPLL_classical_evaluator.assignment_table = dict()
    DPLL_classical_evaluator.partial_assignment = []

    rel_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cnf_path = os.path.join(rel_dir, "data", "with_pure_literal.cnf")
    cnf_formula = DPLL_classical_evaluator.scan_file(cnf_path)
    assert cnf_formula == [[1, 2], [-2, 3], [4, 1], [-5, 2], [3, -1]]

def test_pure_literal():
    # Reset globals
    DPLL_classical_evaluator.formula = []
    DPLL_classical_evaluator.assignment_table = dict()
    DPLL_classical_evaluator.partial_assignment = []

    rel_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DPLL_classical_evaluator.scan_file(os.path.join(rel_dir, "data", "with_pure_literal.cnf"))
    DPLL_classical_evaluator.initialize_assignment()
    DPLL_classical_evaluator.pure_literal()

    # Pure literals: 3=True (only +ve), 4=True (only +ve), 5=False (only -ve)
    assert DPLL_classical_evaluator.assignment_table[3] == True
    assert DPLL_classical_evaluator.assignment_table[4] == True
    assert DPLL_classical_evaluator.assignment_table[5] == False

def test_main_satisfiable():
    # Reset globals
    DPLL_classical_evaluator.formula = []
    DPLL_classical_evaluator.assignment_table = dict()
    DPLL_classical_evaluator.partial_assignment = []

    result, _, _ = DPLL_classical_evaluator.main()
    assert result == True
