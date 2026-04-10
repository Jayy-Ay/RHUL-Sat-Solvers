## Product Module

This directory contains the SAT solver implementations that power the visualiser:

- `solver/brute_force_evaluator.py`
- `solver/DPLL_classical_evaluator.py`
- `solver/DPLL_modern_evaluator.py`
- `solver/DPLL_modern_restart_evaluator.py`
- `solver/CDCL_classical_evaluator.py`
- `solver/CDCL_restart_evaluator.py`
- `solver/cnf_evaluator.py`
- `util/trace_schema.py`

## What Changed For The Visualiser

The solver files now expose shared `solve_formula(...)` entry points and structured trace output so the website can show solver behaviour step by step. The solver implementations are still kept separate and are called directly by the backend adapter layer.

## Running A Solver File Directly

From the repository root or from inside `product/`:

```bash
python product/solver/DPLL_classical_evaluator.py
python product/solver/DPLL_modern_evaluator.py
python product/solver/CDCL_classical_evaluator.py
python product/solver/CDCL_restart_evaluator.py
```

## Running The Full Website

Use the root-level instructions in [`README.md`](/home/ja/Workspace/FYP-Actual/README.md).
