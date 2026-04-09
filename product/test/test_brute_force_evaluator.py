r"""
To run, cd ...\PROJECT\product
Then "python -m pytest test/test_brute_force_evaluator.py -v"
"""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from product.solver import brute_force_evaluator


# Reset all brute_force_evaluator global state before each test.
def _reset_state():
    brute_force_evaluator.formula = []
    brute_force_evaluator.assignment_table = {}
    brute_force_evaluator.partial_assignment = []
    brute_force_evaluator.reason_table = {}
    brute_force_evaluator.origin_table = {}
    brute_force_evaluator.trace_collector = None


# Test DIMACS parsing on bundled sample CNF.
def test_scan_file():
    _reset_state()

    rel_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cnf_path = os.path.join(rel_dir, "data", "with_pure_literal.cnf")
    cnf_formula = brute_force_evaluator.scan_file(cnf_path)

    assert cnf_formula == [[1, 2], [-2, 3], [4, 1], [-5, 2], [3, -1]]


# Test satisfiable solve path.
def test_solve_formula_sat():
    _reset_state()

    res = brute_force_evaluator.solve_formula([[1], [2]])

    assert res["satisfiable"] is True
    assert res["res"] is True
    assert res["res"] is res["satisfiable"]
    assert res["solver_id"] == "brute_force"
    assert res["solver_name"] == "Brute Force"


# Test unsatisfiable solve path.
def test_solve_formula_unsat():
    _reset_state()

    res = brute_force_evaluator.solve_formula([[1], [-1]])

    assert res["satisfiable"] is False
    assert res["res"] is False
    assert res["res"] is res["satisfiable"]


# Test trace emission includes decision/conflict/res events.
def test_solve_formula_with_trace_events():
    _reset_state()

    res = brute_force_evaluator.solve_formula([[1], [-1]])
    event_types = [event["type"] for event in res["trace"]]

    assert "formula_loaded" in event_types
    assert "initial_state" not in event_types
    assert "decision" in event_types
    assert "conflict_detected" in event_types
    assert "res" in event_types


# Test solve_file wrapper works on bundled SAT sample.
def test_solve_file_wrapper():
    _reset_state()

    rel_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cnf_path = os.path.join(rel_dir, "data", "with_pure_literal.cnf")
    res = brute_force_evaluator.solve_file(cnf_path)

    assert res["res"] is True
    assert res["satisfiable"] is True
