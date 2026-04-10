# SAT Solver Visualiser

[![Status][status-img]][status]
[![Language][language-img]][language]
[![Domain][domain-img]][domain]
[![Project Type][project-type-img]][project-type]
[![Maintained][maintained-img]][maintained]

Interactive SAT solver teaching and comparison platform built with a React frontend and a Python FastAPI backend.

## Table of Contents

- [What It Does](#what-it-does)
- [Project Structure](#project-structure)
- [Running The Website](#running-the-website)
- [Backend API](#backend-api)
- [Trace Shape](#trace-shape)
- [Notes On Solver Preservation](#notes-on-solver-preservation)
- [Frontend Notes](#frontend-notes)
- [Verification Performed](#verification-performed)

## What It Does

- Validates pasted or uploaded DIMACS CNF formulas with clear backend errors
- Generates random CNF instances with configurable size, seed, and optional satisfiable bias
- Runs the existing solver files directly, without replacing their core logic:
  - `product/solver/DPLL_classical_evaluator.py`
  - `product/solver/DPLL_modern_evaluator.py`
  - `product/solver/CDCL_classical_evaluator.py`
  - `product/solver/CDCL_restart_evaluator.py`
- Returns structured step-by-step traces for educational playback
- Supports side-by-side solver comparison with runtime and event metrics
- Visualises:
  - raw DIMACS CNF
  - clause-by-clause solver state
  - partial assignments and decision levels
  - implications, conflicts, learned clauses, backtracks, backjumps, and restarts
  - a simple implication graph for CDCL runs

## Project Structure

```text
FYP-Actual/
├── product/
│   ├── Display/
│   │   ├── api.py             # FastAPI routes
│   │   ├── app.py             # FastAPI entry point and static serving
│   │   ├── dimacs.py          # DIMACS parsing and validation
│   │   ├── generator.py       # Random CNF generation
│   │   ├── solver_adapters.py # Common adapter layer over existing solver files
│   │   └── static/
│   │       ├── app.js         # React frontend
│   │       ├── index.html     # SPA shell
│   │       ├── styles.css     # Visual styling
│   │       └── vendor/        # Vendored no-build React runtime
│   ├── requirements.txt       # Python dependencies for the website/backend
│   ├── README.md              # Product-specific guide
│   ├── solver/                # Solver implementations
│   └── util/                  # Shared trace helpers
├── quickstart.sh
└── README.md
```

## Running The Website

1. Create and activate a virtual environment from the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install the Python dependencies:

```bash
pip install -r product/requirements.txt
```

3. Start the FastAPI app from the repository root:

```bash
uvicorn product.Display.app:app --reload
```

If you want the one-command setup instead, run:

```bash
bash quickstart.sh
```

If you prefer to launch from inside `product/`, use:

```bash
cd product
uvicorn Display.app:app --reload
```

4. Open the website in your browser:

```text
http://127.0.0.1:8000
```

5. Stop the server with `Ctrl+C` when you are done.

## Backend API

- `GET /api/health`
- `GET /api/solvers`
- `POST /api/formulas/validate`
- `POST /api/formulas/generate`
- `POST /api/formulas/from-boolean`
- `POST /api/solvers/run`

## Trace Shape

Each solver emits a lightweight common schema with solver-specific details layered on top:

```json
{
  "step": 12,
  "type": "implication",
  "message": "Boolean constraint propagation forced x5 from clause [-3, 5].",
  "affected_literal": 5,
  "reason_clause": [-3, 5],
  "decision_level": 2,
  "assignment_sequence": [
    {
      "variable": 5,
      "value": true,
      "decision": false,
      "decision_level": 2,
      "reason_clause": [-3, 5]
    }
  ],
  "formula_state": [
    {
      "index": 3,
      "clause": [-3, 5],
      "status": "satisfied"
    }
  ]
}
```

## Notes On Solver Preservation

The four solver files remain separate and keep their own solving logic. The changes are intentionally minimal:

- shared `solve_formula(...)` entry points are preserved
- trace and snapshot reporting were enriched for the UI
- runtime measurement and normalized comparison metrics are added in the adapter layer
- CDCL propagation events are labelled as implications for clearer teaching output

## Frontend Notes

- The frontend is React-based and served directly by FastAPI
- There is no Node build step in this repository
- React, ReactDOM, and HTM are vendored locally under `product/Display/static/vendor/`

## Verification Performed

- `python -m compileall product`
- direct solver smoke execution through `Display.solver_adapters.run_solver_batch(...)`
- FastAPI route checks with `fastapi.testclient`
- existing solver tests:

```bash
PYTHONPATH=. pytest product/test -q
```

[status]: #
[language]: https://www.python.org/
[domain]: #
[project-type]: #
[maintained]: #

[status-img]: https://img.shields.io/badge/Status-Active%20Development-2ea44f
[language-img]: https://img.shields.io/badge/Language-Python%20%7C%20JavaScript-3776AB?logo=python&logoColor=white
[domain-img]: https://img.shields.io/badge/Domain-SAT%20Solving%20Education-8a2be2
[project-type-img]: https://img.shields.io/badge/Project%20Type-Final%20Year%20Project-1f6feb
[maintained-img]: https://img.shields.io/badge/Maintained-Yes-22863a
