r"""
To run, cd ...\PROJECT\product
Then "python -m pytest test/test_CDCL_classical_evaluator.py -v"
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import product.CDCL_classical_evaluator as CDCL_classical_evaluator


# Reset all CDCL global state before each test.
def _reset_cdcl_state():
    CDCL_classical_evaluator.formula = []
    CDCL_classical_evaluator.partial_assignment = []
    CDCL_classical_evaluator.assignment_table = dict()
    CDCL_classical_evaluator.decision_level_table = dict()
    CDCL_classical_evaluator.reason_table = dict()
    CDCL_classical_evaluator.curr_decision_level = 0


# Test DIMACS parsing.
def test_scan_file():
    _reset_cdcl_state()

    rel_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cnf_path = os.path.join(rel_dir, "data", "with_pure_literal.cnf")
    cnf_formula = CDCL_classical_evaluator.scan_file(cnf_path)

    assert cnf_formula == [[1, 2], [-2, 3], [4, 1], [-5, 2], [3, -1]]


# Test initialize_tables creates all tables for discovered variables.
def test_initialize_tables():
    _reset_cdcl_state()
    CDCL_classical_evaluator.formula = [[1, -2], [2, 3], [-3]]

    assignment_table, decision_levels, reasons = CDCL_classical_evaluator.initialize_tables()

    assert assignment_table == {1: None, 2: None, 3: None}
    assert decision_levels == {1: 0, 2: 0, 3: 0}
    assert reasons == {1: None, 2: None, 3: None}


# Test assigning positive literal.
def test_assign_positive_literal():
    _reset_cdcl_state()
    CDCL_classical_evaluator.assignment_table = {1: None}
    CDCL_classical_evaluator.decision_level_table = {1: 0}
    CDCL_classical_evaluator.reason_table = {1: None}

    assignment_table, decision_levels, reasons = CDCL_classical_evaluator.assign(1, True)

    assert assignment_table[1] is True
    assert decision_levels[1] == 0
    assert reasons[1] is None
    assert CDCL_classical_evaluator.partial_assignment == [(1, False, None)]


# Test assigning negative literal with polarity handling.
def test_assign_negative_literal():
    _reset_cdcl_state()
    CDCL_classical_evaluator.assignment_table = {1: None}
    CDCL_classical_evaluator.decision_level_table = {1: 0}
    CDCL_classical_evaluator.reason_table = {1: None}

    assignment_table, _, _ = CDCL_classical_evaluator.assign(-1, True)

    assert assignment_table[1] is False
    assert CDCL_classical_evaluator.partial_assignment == [(1, False, None)]


# Test raw mode assignment bypasses sign handling.
def test_assign_raw_mode():
    _reset_cdcl_state()
    CDCL_classical_evaluator.assignment_table = {2: None}
    CDCL_classical_evaluator.decision_level_table = {2: 0}
    CDCL_classical_evaluator.reason_table = {2: None}

    assignment_table, _, _ = CDCL_classical_evaluator.assign(-2, False, raw=True)

    assert assignment_table[2] is False


# Test decision assignment and reason tracking.
def test_assign_decision_with_reason():
    _reset_cdcl_state()
    CDCL_classical_evaluator.curr_decision_level = 2
    CDCL_classical_evaluator.assignment_table = {3: None}
    CDCL_classical_evaluator.decision_level_table = {3: 0}
    CDCL_classical_evaluator.reason_table = {3: None}

    forcing_clause = [3, -1]
    assignment_table, decision_levels, reasons = CDCL_classical_evaluator.assign(
        3, True, forced_class=forcing_clause, decision=True
    )

    assert assignment_table[3] is True
    assert decision_levels[3] == 2
    assert reasons[3] == forcing_clause
    assert CDCL_classical_evaluator.partial_assignment == [(3, True, forcing_clause)]


# Test pure literal preprocessing assigns pure variables only.
def test_pure_literal_assigns_pure_variables():
    _reset_cdcl_state()
    CDCL_classical_evaluator.formula = [[1, 2], [1, -3], [-3, 2], [4]]
    CDCL_classical_evaluator.assignment_table = {1: None, 2: None, 3: None, 4: None}
    CDCL_classical_evaluator.decision_level_table = {1: 0, 2: 0, 3: 0, 4: 0}
    CDCL_classical_evaluator.reason_table = {1: None, 2: None, 3: None, 4: None}

    assignment_table = CDCL_classical_evaluator.pure_literal()

    assert assignment_table[1] is True
    assert assignment_table[2] is True
    assert assignment_table[3] is False
    assert assignment_table[4] is True


# Test propagation from an explicit unit clause.
def test_unit_propagate_unit_clause():
    _reset_cdcl_state()
    CDCL_classical_evaluator.formula = [[1], [2, 3]]
    CDCL_classical_evaluator.assignment_table = {1: None, 2: None, 3: None}
    CDCL_classical_evaluator.decision_level_table = {1: 0, 2: 0, 3: 0}
    CDCL_classical_evaluator.reason_table = {1: None, 2: None, 3: None}

    assignment_table = CDCL_classical_evaluator.unit_propagate()

    assert assignment_table[1] is True


# Test propagation where all but one literal are false.
def test_unit_propagate_forced_assignment():
    _reset_cdcl_state()
    CDCL_classical_evaluator.formula = [[1, 2, 3]]
    CDCL_classical_evaluator.assignment_table = {1: False, 2: False, 3: None}
    CDCL_classical_evaluator.decision_level_table = {1: 0, 2: 0, 3: 0}
    CDCL_classical_evaluator.reason_table = {1: None, 2: None, 3: None}

    assignment_table = CDCL_classical_evaluator.unit_propagate()

    assert assignment_table[3] is True


# Test decide selects first unassigned and increments level.
def test_decide_first_unassigned_and_level():
    _reset_cdcl_state()
    CDCL_classical_evaluator.assignment_table = {1: True, 2: None, 3: None}
    CDCL_classical_evaluator.decision_level_table = {1: 0, 2: 0, 3: 0}
    CDCL_classical_evaluator.reason_table = {1: None, 2: None, 3: None}

    assignment_table, decision_levels, curr_level = CDCL_classical_evaluator.decide()

    assert curr_level == 1
    assert assignment_table[2] is True
    assert decision_levels[2] == 1
    assert CDCL_classical_evaluator.partial_assignment[-1] == (2, True, None)


# Test check identifies conflict clause.
def test_check_detects_conflict():
    _reset_cdcl_state()
    CDCL_classical_evaluator.formula = [[1, 2], [-1], [-2]]
    CDCL_classical_evaluator.assignment_table = {1: True, 2: True}

    has_conflict, conflict_clause = CDCL_classical_evaluator.check()

    assert has_conflict is True
    assert conflict_clause in [[-1], [-2]]


# Test check returns no conflict when clause is unassigned/satisfied.
def test_check_no_conflict():
    _reset_cdcl_state()
    CDCL_classical_evaluator.formula = [[1, 2], [-1, 3]]
    CDCL_classical_evaluator.assignment_table = {1: True, 2: None, 3: None}

    has_conflict, conflict_clause = CDCL_classical_evaluator.check()

    assert has_conflict is False
    assert conflict_clause is None


# Test learned clause is appended to formula.
def test_learn_appends_clause():
    _reset_cdcl_state()
    CDCL_classical_evaluator.formula = [[1, 2]]

    learned = CDCL_classical_evaluator.learn([-1, 3])

    assert learned == [-1, 3]
    assert CDCL_classical_evaluator.formula[-1] == [-1, 3]
    assert len(CDCL_classical_evaluator.formula) == 2


# Test backjump returns False when no assignments exist.
def test_backjump_empty_returns_false():
    _reset_cdcl_state()

    result = CDCL_classical_evaluator.backjump()

    assert result is False


# Test backjump to target level clears higher-level assignments.
def test_backjump_target_level():
    _reset_cdcl_state()
    CDCL_classical_evaluator.curr_decision_level = 2
    CDCL_classical_evaluator.partial_assignment = [
        (1, True, None),
        (2, False, [2, -1]),
        (3, True, None),
    ]
    CDCL_classical_evaluator.assignment_table = {1: True, 2: True, 3: False}
    CDCL_classical_evaluator.decision_level_table = {1: 1, 2: 1, 3: 2}
    CDCL_classical_evaluator.reason_table = {1: None, 2: [2, -1], 3: None}

    partial_assignment, assignment_table, decision_levels, reasons, curr_level = CDCL_classical_evaluator.backjump(1)

    assert curr_level == 1
    assert assignment_table[3] is None
    assert decision_levels[3] == 0
    assert reasons[3] is None
    assert len(partial_assignment) == 2


# Test explain returns learned clause and backjump level in simple case.
def test_explain_simple_conflict_clause():
    _reset_cdcl_state()
    CDCL_classical_evaluator.formula = [[1], [-1]]
    CDCL_classical_evaluator.curr_decision_level = 1
    CDCL_classical_evaluator.partial_assignment = [(1, True, None)]
    CDCL_classical_evaluator.assignment_table = {1: True}
    CDCL_classical_evaluator.decision_level_table = {1: 1}
    CDCL_classical_evaluator.reason_table = {1: None}

    learned_clause, backjump_level = CDCL_classical_evaluator.explain([-1])

    assert learned_clause == [-1]
    assert backjump_level == 0
    assert CDCL_classical_evaluator.formula[-1] == [-1]


# Test CDCL on satisfiable formula.
def test_cdcl_satisfiable_formula():
    _reset_cdcl_state()
    CDCL_classical_evaluator.formula = [[1], [2]]

    result, partial_assignment, assignment_table = CDCL_classical_evaluator.CDCL()

    assert result is True
    assert assignment_table[1] is True
    assert assignment_table[2] is True
    assert len(partial_assignment) >= 2


# Test CDCL returns UNSAT when conflict appears at decision level 0.
def test_cdcl_unsatisfiable_formula_level_zero_conflict():
    _reset_cdcl_state()
    CDCL_classical_evaluator.formula = [[1], [-1]]

    result, partial_assignment, assignment_table, decision_levels, reasons, curr_level = CDCL_classical_evaluator.CDCL()

    assert result is False
    assert curr_level == 0
    assert isinstance(partial_assignment, list)
    assert isinstance(assignment_table, dict)
    assert isinstance(decision_levels, dict)
    assert isinstance(reasons, dict)
