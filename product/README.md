# Product Guide

This folder contains the implementation behind the SAT Solver Visualiser: the FastAPI website backend, the static frontend assets, the solver modules, test files, and benchmark notebooks.

## Folder Layout

- `Display/`: FastAPI app, API routes, DIMACS parsing, random formula generation, solver adapters, and the static website files.
- `solver/`: SAT solver implementations used by the visualiser.
- `util/`: Shared helpers such as the trace schema utilities.
- `test/`: Pytest coverage for solver and trace behaviour.
- `data/`: Sample DIMACS files and datasets.
- `benchmark.ipynb`: Notebook used for benchmarking experiments.

## Running The Website

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r product/requirements.txt
uvicorn product.Display.app:app --reload
```

Open `http://127.0.0.1:8000`.

If you want the automatic setup path instead, run:

```bash
bash quickstart.sh
```

## Running From Inside `product/`

```bash
cd product
uvicorn Display.app:app --reload
```

## Running Solver Files Directly

From the repository root:

```bash
python product/solver/DPLL_classical_evaluator.py
python product/solver/DPLL_modern_evaluator.py
python product/solver/DPLL_restart_evaluator.py
python product/solver/CDCL_classical_evaluator.py
python product/solver/CDCL_restart_evaluator.py
```

## Running Tests

From the repository root:

```bash
PYTHONPATH=. pytest product/test -q
```

## Notes

- There is no Node build step in this repository.
- The frontend is served directly by FastAPI from `Display/static/`.
- Benchmark CSV output is generated under `benchmark_output/` and is now gitignored.
