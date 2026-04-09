r"""
To run, cd ...\PROJECT\product 
Then "python -m pytest test/test_DPLL_classical_evaluator.py -v"
"""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from product.solver import DPLL_classical_evaluator


def _reset_state():
    """Reset all module-level solver state for fresh test runs."""
    DPLL_classical_evaluator.formula = []
    DPLL_classical_evaluator.assignment_table = {}
    DPLL_classical_evaluator.partial_assignment = []
    DPLL_classical_evaluator.reason_table = {}
    DPLL_classical_evaluator.origin_table = {}
    DPLL_classical_evaluator.trace_collector = None


# Test DIMACS parsing from the bundled CNF file.
def test_scan_file():
    # Reset globals
    DPLL_classical_evaluator.formula = []
    DPLL_classical_evaluator.assignment_table = dict()
    DPLL_classical_evaluator.partial_assignment = []

    rel_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cnf_path = os.path.join(rel_dir, "data", "with_pure_literal.cnf")
    cnf_formula = DPLL_classical_evaluator.scan_file(cnf_path)
    assert cnf_formula == [[1, 2], [-2, 3], [4, 1], [-5, 2], [3, -1]]


# Test pure lit preprocessing on the sample formula.
def test_pure_literal():
    # Reset globals
    DPLL_classical_evaluator.formula = []
    DPLL_classical_evaluator.assignment_table = dict()
    DPLL_classical_evaluator.partial_assignment = []

    rel_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DPLL_classical_evaluator.scan_file(os.path.join(rel_dir, "data", "with_pure_literal.cnf"))
    DPLL_classical_evaluator.initialize_assignment()
    DPLL_classical_evaluator.pure_literal()

    # Pure lits: 3=True (only +ve), 4=True (only +ve), 5=False (only -ve)
    assert DPLL_classical_evaluator.assignment_table[3] == True
    assert DPLL_classical_evaluator.assignment_table[4] == True
    assert DPLL_classical_evaluator.assignment_table[5] == False


# Test the main entry point on a satisfiable input.
def test_main_satisfiable():
    """Test that a simple satisfiable formula is solved correctly."""
    _reset_state()

    res = DPLL_classical_evaluator.solve_formula([[1], [2]])

    assert res["satisfiable"] is True


# Test assigning a positive lit to True
def test_assign_positive_literal():
    # Reset globals
    DPLL_classical_evaluator.formula = []
    DPLL_classical_evaluator.assignment_table = {1: None}
    DPLL_classical_evaluator.partial_assignment = []
    
    assignment_table, partial_assignment = DPLL_classical_evaluator.assign(1, True)
    
    assert assignment_table[1] == True
    assert (1, False) in partial_assignment
    assert len(partial_assignment) == 1


# Test assigning a negative lit (should negate the polarity)
def test_assign_negative_literal():
    # Reset globals
    DPLL_classical_evaluator.formula = []
    DPLL_classical_evaluator.assignment_table = {1: None}
    DPLL_classical_evaluator.partial_assignment = []
    
    assignment_table, partial_assignment = DPLL_classical_evaluator.assign(-1, True)
    
    # Assigning -1 with True should make var 1 False (negation)
    assert assignment_table[1] == False
    assert (1, False) in partial_assignment


# Test raw assignment mode (direct assignment without sign consideration)
def test_assign_raw_mode():
    # Reset globals
    DPLL_classical_evaluator.formula = []
    DPLL_classical_evaluator.assignment_table = {2: None}
    DPLL_classical_evaluator.partial_assignment = []
    
    assignment_table, partial_assignment = DPLL_classical_evaluator.assign(2, False, raw=True)
    
    # Raw mode assigns directly
    assert assignment_table[2] == False
    assert (2, False) in partial_assignment


# Test assigning a decision lit (marked as decision)
def test_assign_decision_literal():
    # Reset globals
    DPLL_classical_evaluator.formula = []
    DPLL_classical_evaluator.assignment_table = {3: None}
    DPLL_classical_evaluator.partial_assignment = []
    
    assignment_table, partial_assignment = DPLL_classical_evaluator.assign(3, True, decision=True)
    
    assert assignment_table[3] == True
    assert (3, True) in partial_assignment  # decision=True


# Test assigning multiple lits in sequence
def test_assign_multiple_literals():
    # Reset globals
    DPLL_classical_evaluator.formula = []
    DPLL_classical_evaluator.assignment_table = {1: None, 2: None, 3: None}
    DPLL_classical_evaluator.partial_assignment = []
    
    DPLL_classical_evaluator.assign(1, True)
    DPLL_classical_evaluator.assign(2, False)
    DPLL_classical_evaluator.assign(3, True, decision=True)
    
    assert DPLL_classical_evaluator.assignment_table[1] == True
    assert DPLL_classical_evaluator.assignment_table[2] == False
    assert DPLL_classical_evaluator.assignment_table[3] == True
    assert len(DPLL_classical_evaluator.partial_assignment) == 3


# Test pure lit elimination for lits appearing only as positive
def test_pure_literal_positive_only():
    # Reset globals
    DPLL_classical_evaluator.formula = [[1, 2], [1, 3], [-4, -5]]  # 1,2,3 +ve; 4,5 -ve
    DPLL_classical_evaluator.assignment_table = {1: None, 2: None, 3: None, 4: None, 5: None}
    DPLL_classical_evaluator.partial_assignment = []
    
    partial_assignment, assignment_table = DPLL_classical_evaluator.pure_literal()
    
    assert assignment_table[1] == True  # Pure positive lit
    assert assignment_table[2] == True  # Pure positive lit
    assert assignment_table[3] == True  # Pure positive lit
    assert assignment_table[4] == False  # Pure negative lit
    assert assignment_table[5] == False  # Pure negative lit


# Test pure lit elimination for lits appearing only as negative
def test_pure_literal_negative_only():
    # Reset globals
    DPLL_classical_evaluator.formula = [[-2, -7], [-2, 1], [-7, 1]]  # 2,7 are -ve; 1 is +ve
    DPLL_classical_evaluator.assignment_table = {1: None, 2: None, 7: None}
    DPLL_classical_evaluator.partial_assignment = []
    
    partial_assignment, assignment_table = DPLL_classical_evaluator.pure_literal()
    
    assert assignment_table[2] == False  # Pure negative lit
    assert assignment_table[7] == False  # Pure negative lit
    assert assignment_table[1] == True  # Pure positive lit


# Test multiple pure lits in the same formula
def test_pure_literal_multiple_pure():
    # Reset globals
    DPLL_classical_evaluator.formula = [[1, 2], [1, -3], [-3, 2]]  # 1,2 appear only +ve; 3 only -ve
    DPLL_classical_evaluator.assignment_table = {1: None, 2: None, 3: None}
    DPLL_classical_evaluator.partial_assignment = []
    
    partial_assignment, assignment_table = DPLL_classical_evaluator.pure_literal()
    
    assert assignment_table[1] == True
    assert assignment_table[2] == True
    assert assignment_table[3] == False


# Test unit propagation with a unit clause
def test_unit_propagate_unit_clause():
    # Reset globals
    DPLL_classical_evaluator.formula = [[1], [2, 3]]  # Unit clause [1]
    DPLL_classical_evaluator.assignment_table = {1: None, 2: None, 3: None}
    DPLL_classical_evaluator.partial_assignment = []
    
    partial_assignment, assignment_table = DPLL_classical_evaluator.unit_propagate()
    
    assert assignment_table[1] == True  # Unit clause forces 1 to be True


# Test unit propagation when all but one lit are False
def test_unit_propagate_forced_assignment():
    # Reset globals
    # Formula: [1, 2, 3], assign 1=False, 2=False, then 3 must be True
    DPLL_classical_evaluator.formula = [[1, 2, 3]]
    DPLL_classical_evaluator.assignment_table = {1: False, 2: False, 3: None}
    DPLL_classical_evaluator.partial_assignment = []
    DPLL_classical_evaluator.reason_table = {}
    DPLL_classical_evaluator.origin_table = {}
    DPLL_classical_evaluator.trace_collector = None
    
    partial_assignment, assignment_table = DPLL_classical_evaluator.unit_propagate()
    
    assert assignment_table[3] == True  # Forced to satisfy the clause


# Test unit propagation when no propagation is possible
def test_unit_propagate_no_propagation():
    # Reset globals
    DPLL_classical_evaluator.formula = [[1, 2], [3, 4]]  # No unit clauses, not enough False
    DPLL_classical_evaluator.assignment_table = {1: None, 2: None, 3: None, 4: None}
    DPLL_classical_evaluator.partial_assignment = []
    
    partial_assignment, assignment_table = DPLL_classical_evaluator.unit_propagate()
    
    # No assignments should be made
    assert assignment_table[1] is None
    assert assignment_table[2] is None
    assert assignment_table[3] is None
    assert assignment_table[4] is None


# Test decide() picks first unassigned lit
def test_decide_first_unassigned():
    # Reset globals
    DPLL_classical_evaluator.formula = []
    DPLL_classical_evaluator.assignment_table = {1: True, 2: None, 3: None}
    DPLL_classical_evaluator.partial_assignment = []
    
    partial_assignment, assignment_table = DPLL_classical_evaluator.decide()
    
    # Should pick first unassigned (2) and assign True
    assert assignment_table[2] == True
    assert (2, True) in partial_assignment  # Should be marked as decision


# Test decide() uses default polarity
def test_decide_default_polarity():
    # Reset globals
    DPLL_classical_evaluator.formula = []
    DPLL_classical_evaluator.assignment_table = {1: None, 2: None}
    DPLL_classical_evaluator.partial_assignment = []
    
    partial_assignment, assignment_table = DPLL_classical_evaluator.decide(default_polarity=False)
    
    # Should pick first unassigned and assign False
    assert assignment_table[1] == False
    assert (1, True) in partial_assignment  # Marked as decision


# Test backtracking finds and flips decision lit
def test_backtrack_to_decision():
    # Reset globals
    DPLL_classical_evaluator.formula = []
    DPLL_classical_evaluator.assignment_table = {1: True, 2: True, 3: None}
    DPLL_classical_evaluator.partial_assignment = [(1, False), (2, True)]  # 2 is a decision
    
    partial_assignment, assignment_table = DPLL_classical_evaluator.backtrack()
    
    # backtrack() pops (2, True), flips it, and calls assign() which appends it back
    # So we should have [(1, False), (2, False)]
    assert len(partial_assignment) == 2
    assert (2, False) in partial_assignment  # Decision lit flipped
    assert assignment_table[2] == False  # Value flipped


# Test backtrack() pops non-decision lits
def test_backtrack_pops_non_decisions():
    # Reset globals
    DPLL_classical_evaluator.formula = []
    DPLL_classical_evaluator.assignment_table = {1: True, 2: True, 3: True}
    DPLL_classical_evaluator.partial_assignment = [(1, False), (2, False), (3, True)]  # 3 is a decision
    
    partial_assignment, assignment_table = DPLL_classical_evaluator.backtrack()
    
    # Should pop back to decision (3), flip it, and call assign which appends it back
    # Final state: [(1, False), (2, False), (3, False)]
    assert len(partial_assignment) == 3
    assert (3, False) in partial_assignment
    assert assignment_table[3] == False

# Test fail() detects a conflict (all assigned, clause unsatisfied)
def test_fail_conflict_detection():
    # Reset globals
    # Formula: [1, 2], assign 1=False, 2=False -> conflict
    DPLL_classical_evaluator.formula = [[1, 2]]
    DPLL_classical_evaluator.assignment_table = {1: False, 2: False}
    DPLL_classical_evaluator.partial_assignment = []  # No decision lits
    
    fail_state, _, _ = DPLL_classical_evaluator.fail()
    
    assert fail_state == True  # Conflict detected


# Test fail() returns False when lits are unassigned
def test_fail_no_conflict_unassigned():
    # Reset globals
    DPLL_classical_evaluator.formula = [[1, 2]]
    DPLL_classical_evaluator.assignment_table = {1: None, 2: None}
    DPLL_classical_evaluator.partial_assignment = []
    
    fail_state, _, _ = DPLL_classical_evaluator.fail()
    
    assert fail_state == False  # No conflict, unassigned lits exist


# Test fail() returns False when clause is satisfied
def test_fail_no_conflict_satisfied():
    # Reset globals
    # Formula: [1, 2], assign 1=True -> satisfied
    DPLL_classical_evaluator.formula = [[1, 2]]
    DPLL_classical_evaluator.assignment_table = {1: True, 2: False}
    DPLL_classical_evaluator.partial_assignment = []
    
    fail_state, _, _ = DPLL_classical_evaluator.fail()
    
    assert fail_state == False  # No conflict, clause satisfied


# Test fail() still detects conflicts even when decision lits exist
def test_fail_decision_literals_present():
    # Reset globals
    DPLL_classical_evaluator.formula = [[1, 2]]
    DPLL_classical_evaluator.assignment_table = {1: False, 2: False}
    DPLL_classical_evaluator.partial_assignment = [(1, True)]  # Has decision lit
    
    fail_state, _, _ = DPLL_classical_evaluator.fail()
    
    assert fail_state == True
