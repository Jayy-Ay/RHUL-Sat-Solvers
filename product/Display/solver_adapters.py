"""Compatibility adapter delegating to the core product solver module. This file re-exports the core solver API for the website to consume, and can also be used to adapt or shim any solver APIs if needed in the future without changing the website-facing API layer."""
from product.solver import SolverExecutionError, get_solver_catalog, run_solver, run_solver_batch

__all__ = [
    "SolverExecutionError",
    "get_solver_catalog",
    "run_solver",
    "run_solver_batch",
]
