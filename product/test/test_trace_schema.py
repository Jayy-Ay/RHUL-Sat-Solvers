r"""
To run, cd ...\PROJECT\product
Then "python -m pytest test/test_trace_schema.py -v"
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from product.util import trace_schema


# Test that DPLL snapshots include reason rows for propagated assignments.
def test_build_dpll_snapshot_includes_reason_rows_for_propagations():
    snapshot = trace_schema.build_dpll_snapshot(
        formula=[[-1, 2]],
        assignment_table={1: True, 2: True},
        partial_assignment=[(1, True), (2, False)],
        reason_table={1: None, 2: [-1, 2]},
    )

    assert snapshot["reason_rows"] == [
        {
            "var": 2,
            "lit": 2,
            "decision_level": 1,
            "reason_clause": [-1, 2],
            "source_literals": [1],
        }
    ]


# Test that implication edges can be inferred from reason clauses alone.
def test_implication_graph_uses_reason_dependencies_without_explicit_unit_origin():
    snapshot = trace_schema.build_dpll_snapshot(
        formula=[[-1, 2]],
        assignment_table={1: True, 2: True},
        partial_assignment=[(1, True), (2, False)],
        reason_table={1: None, 2: [-1, 2]},
    )

    implication_edges = [
        edge
        for edge in snapshot["implication_graph"]["edges"]
        if edge["kind"] == "implication" and edge["target_var"] == 2
    ]

    assert len(implication_edges) == 1
    assert implication_edges[0]["source_var"] == 1
    assert implication_edges[0]["source_lit"] == 1
    assert implication_edges[0]["target_lit"] == 2


# Test that all falsified reason lits become implication sources.
def test_implication_graph_uses_all_falsified_reason_literals_as_sources():
    snapshot = trace_schema.build_dpll_snapshot(
        formula=[[-1, -2, 3]],
        assignment_table={1: True, 2: True, 3: True},
        partial_assignment=[(1, True), (2, True), (3, False)],
        reason_table={1: None, 2: None, 3: [-1, -2, 3]},
    )

    implication_edges = [
        edge
        for edge in snapshot["implication_graph"]["edges"]
        if edge["kind"] == "implication" and edge["target_var"] == 3
    ]

    assert {edge["source_var"] for edge in implication_edges} == {1, 2}
    assert all(edge["clause"] == [-1, -2, 3] for edge in implication_edges)


# Test that level-zero propagations keep their implication edges.
def test_implication_graph_keeps_level_zero_reason_edges():
    snapshot = trace_schema.build_dpll_snapshot(
        formula=[[1], [-1, 2]],
        assignment_table={1: True, 2: True},
        partial_assignment=[(1, False), (2, False)],
        reason_table={1: [1], 2: [-1, 2]},
    )

    implication_edges = [
        edge
        for edge in snapshot["implication_graph"]["edges"]
        if edge["kind"] == "implication" and edge["target_var"] == 2
    ]

    assert len(implication_edges) == 1
    assert implication_edges[0]["source_var"] == 1
    assert implication_edges[0]["source_lit"] == 1
    assert implication_edges[0]["target_lit"] == 2

    node_levels = {
        node["var"]: node["decision_level"]
        for node in snapshot["implication_graph"]["nodes"]
    }
    assert node_levels == {1: 0, 2: 0}
    assert snapshot["reason_rows"][-1]["source_literals"] == [1]


# Test that satisfied reason clauses do not produce implication edges.
def test_implication_graph_skips_reason_clause_that_is_already_satisfied():
    snapshot = trace_schema.build_dpll_snapshot(
        formula=[[1, -2, 3]],
        assignment_table={1: True, 2: True, 3: True},
        partial_assignment=[(1, True), (2, False), (3, False)],
        reason_table={1: None, 2: None, 3: [1, -2, 3]},
    )

    implication_edges = [
        edge
        for edge in snapshot["implication_graph"]["edges"]
        if edge["kind"] == "implication" and edge["target_var"] == 3
    ]

    assert implication_edges == []
    assert snapshot["reason_rows"][-1]["source_literals"] == []


# Test that clause-satisfaction edges are omitted without helper nodes.
def test_implication_graph_omits_clause_satisfaction_edges_without_helper_nodes():
    snapshot = trace_schema.build_cdcl_snapshot(
        formula=[[1, 2], [1, -3]],
        assignment_table={1: True, 2: None, 3: None},
        partial_assignment=[(1, False, None)],
        decision_level_table={1: 0},
        reason_table={1: None},
        current_decision_level=0,
    )

    teaching_edges = [
        edge
        for edge in snapshot["implication_graph"]["edges"]
        if edge["kind"] == "clause_satisfaction" and edge["target_var"] == 1
    ]

    assert teaching_edges == []
    assert {node["id"] for node in snapshot["implication_graph"]["nodes"]} == {"lit:1"}


# Test that decision-only steps stay as isolated lit nodes.
def test_implication_graph_keeps_decision_steps_literal_only_without_teaching_edges():
    snapshot = trace_schema.build_cdcl_snapshot(
        formula=[[-1, 2]],
        assignment_table={1: False, 2: True},
        partial_assignment=[(1, False, None), (2, True, None)],
        decision_level_table={1: 0, 2: 1},
        reason_table={1: None, 2: None},
        current_decision_level=1,
    )

    assert {node["id"] for node in snapshot["implication_graph"]["nodes"]} == {"lit:-1", "lit:2"}
    assert snapshot["implication_graph"]["edges"] == []


# Test that conflict and learned steps keep a lit-only graph.
def test_implication_graph_keeps_conflict_and_learned_steps_literal_only():
    graph = trace_schema.build_implication_graph(
        [
            {
                "var": 1,
                "value": True,
                "decision_level": 0,
                "decision": False,
                "origin": "pure_literal",
            },
            {
                "var": 2,
                "value": True,
                "decision_level": 1,
                "decision": True,
                "origin": "decision",
            },
        ],
        current_step=4,
    )

    assert {node["kind"] for node in graph["nodes"]} == {"lit"}
    assert all(edge["source"].startswith("lit:") and edge["target"].startswith("lit:") for edge in graph["edges"])
