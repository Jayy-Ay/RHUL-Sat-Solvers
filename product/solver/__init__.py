"""Public solver package API used by the website and tests."""

from __future__ import annotations

from time import perf_counter

from . import CDCL_classical_evaluator
from . import CDCL_restart_evaluator
from . import DPLL_classical_evaluator
from . import DPLL_modern_evaluator
from . import DPLL_restart_evaluator
from . import brute_force_evaluator


class SolverExecutionError(RuntimeError):
    """Raised when a requested solver cannot be executed."""


# Central registry so the website can list solvers and run them by stable IDs.
_SOLVER_REGISTRY = {
    "dpll_classical": {
        "module": DPLL_classical_evaluator,
        "name": "DPLL Classical",
        "description": "Chronological backtracking with unit propagation and pure literal elimination throughout search.",
    },
    "dpll_modern": {
        "module": DPLL_modern_evaluator,
        "name": "DPLL Modern",
        "description": "Teaching-oriented DPLL variant with preprocessing-focused simplification before the main search.",
    },
    "dpll_restart": {
        "module": DPLL_restart_evaluator,
        "name": "DPLL Restart",
        "description": "DPLL with periodic restart behaviour to revisit the search from the root.",
    },
    "cdcl_classical": {
        "module": CDCL_classical_evaluator,
        "name": "CDCL Classical",
        "description": "Clause learning with implication tracking and non-chronological backjumping.",
    },
    "cdcl_restart": {
        "module": CDCL_restart_evaluator,
        "name": "CDCL Restart",
        "description": "CDCL with clause learning plus restart behaviour inspired by practical SAT solvers.",
    },
    "brute_force": {
        "module": brute_force_evaluator,
        "name": "Brute Force",
        "description": "Enumerates complete assignments to provide a baseline SAT solving strategy.",
    },
}


def get_solver_catalog():
    """Return the website-facing list of supported solvers."""
    return [
        {
            "solver_id": solver_id,
            "name": entry["name"],  # Human-readable label shown in the frontend.
            "description": entry["description"],
        }
        for solver_id, entry in _SOLVER_REGISTRY.items()
    ]


def run_solver(solver_id, clauses):
    """Execute one solver and normalize the result shape for the UI."""
    entry = _SOLVER_REGISTRY.get(solver_id)
    if entry is None:
        available = ", ".join(_SOLVER_REGISTRY)
        raise SolverExecutionError(f"Unknown solver '{solver_id}'. Available solvers: {available}.")

    started_at = perf_counter()  # Runtime is measured here so every solver gets timed the same way.
    try:
        raw_result = entry["module"].solve_formula(clauses)
    except Exception as exc:  # pragma: no cover - surfaced to API/UI
        raise SolverExecutionError(f"Solver '{solver_id}' failed: {exc}") from exc

    runtime_ms = (perf_counter() - started_at) * 1000
    satisfiable = bool(raw_result.get("satisfiable"))
    normalized_trace = []
    for event in raw_result.get("trace", []):
        normalized_event = dict(event)  # Copy so we do not mutate the solver module's original payload.
        if normalized_event.get("type") == "res":
            normalized_event["type"] = "result"  # Frontend expects the final event to be called "result".
            normalized_event["result"] = "SAT" if satisfiable else "UNSAT"
        normalized_trace.append(normalized_event)

    result = {
        **raw_result,
        "trace": normalized_trace,
        "runtime_ms": runtime_ms,
        "result": "SAT" if satisfiable else "UNSAT",
    }
    result.setdefault("solver_id", solver_id)  # Fill gaps defensively if an older solver omits these keys.
    result.setdefault("solver_name", entry["name"])
    return result


def run_solver_batch(solver_ids, clauses):
    """Execute multiple solvers in the requested order."""
    return [run_solver(solver_id, clauses) for solver_id in solver_ids]  # Preserve UI selection order.


__all__ = [
    "CDCL_classical_evaluator",
    "CDCL_restart_evaluator",
    "DPLL_classical_evaluator",
    "DPLL_modern_evaluator",
    "DPLL_restart_evaluator",
    "SolverExecutionError",
    "brute_force_evaluator",
    "get_solver_catalog",
    "run_solver",
    "run_solver_batch",
]
