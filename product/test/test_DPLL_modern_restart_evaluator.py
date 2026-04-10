r"""
To run, cd ...\PROJECT\product
Then "python -m pytest test/test_DPLL_modern_restart_evaluator.py -v"
"""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from product.solver import DPLL_restart_evaluator


def _reset_state():
    DPLL_restart_evaluator.formula = []
    DPLL_restart_evaluator.assignment_table = {}
    DPLL_restart_evaluator.partial_assignment = []
    DPLL_restart_evaluator.reason_table = {}
    DPLL_restart_evaluator.trace_collector = None


# Test DIMACS parsing from bundled CNF file.
def test_scan_file():
    _reset_state()

    rel_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cnf_path = os.path.join(rel_dir, "data", "with_pure_literal.cnf")
    cnf_formula = DPLL_restart_evaluator.scan_file(cnf_path)

    assert cnf_formula == [[1, 2], [-2, 3], [4, 1], [-5, 2], [3, -1]]


# Test explicit restart clears assignment state.
def test_restart_clears_assignments():
    _reset_state()

    DPLL_restart_evaluator.formula = [[1, 2], [-1, 2]]
    DPLL_restart_evaluator.initialize_assignment()
    DPLL_restart_evaluator.assign(1, True, decision=True)
    DPLL_restart_evaluator.assign(2, True, decision=False)

    partial_assignment, assignment_table = DPLL_restart_evaluator.restart()

    assert partial_assignment == []
    assert assignment_table[1] is None
    assert assignment_table[2] is None


# Test satisfiable solve path.
def test_solve_formula_sat():
    _reset_state()

    res = DPLL_restart_evaluator.solve_formula([[1], [2]])

    assert res["satisfiable"] is True
    assert res["res"] is True
    assert res["res"] is res["satisfiable"]
    assert res["solver_id"] == "dpll_modern_restart"


# Test unsatisfiable solve path.
def test_solve_formula_unsat():
    _reset_state()

    res = DPLL_restart_evaluator.solve_formula([[1], [-1]])

    assert res["satisfiable"] is False
    assert res["res"] is False
    assert res["res"] is res["satisfiable"]


# Regression test: backtrack path must not touch trace_collector.events when tracing is disabled.
def test_solve_formula_backtrack_without_trace():
    _reset_state()

    # This formula creates a conflict after a decision and forces backtracking.
    formula = [[1, 2], [-1, 2], [1, -2], [-1, -2]]
    res = DPLL_restart_evaluator.solve_formula(formula, trace_enabled=False)

    assert res["satisfiable"] is False
    assert res["res"] is False
    assert isinstance(res["trace"], list)


# Test restart emits a restart trace event when tracing is enabled.
def test_restart_event_emitted():
    _reset_state()

    DPLL_restart_evaluator.formula = [[1, 2], [-1, 2]]
    DPLL_restart_evaluator.initialize_assignment()
    DPLL_restart_evaluator._set_trace_collector()
    DPLL_restart_evaluator.assign(1, True, decision=True)
    DPLL_restart_evaluator.assign(2, True, decision=False)

    DPLL_restart_evaluator.restart()

    trace = DPLL_restart_evaluator.trace_collector.events
    event_types = [event["type"] for event in trace]
    assert "restart" in event_types


# Test solve_file wrapper works on bundled SAT sample.
def test_solve_file_wrapper():
    _reset_state()

    rel_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cnf_path = os.path.join(rel_dir, "data", "with_pure_literal.cnf")
    res = DPLL_restart_evaluator.solve_file(cnf_path)

    assert res["res"] is True
    assert res["satisfiable"] is True
