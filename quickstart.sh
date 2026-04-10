#!/usr/bin/env bash
# Run the SAT Solver Visualiser locally from the repository root.

set -euo pipefail

PORT="${PORT:-8000}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
APP_MODULE="${APP_MODULE:-product.Display.app:app}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$SCRIPT_DIR"
PRODUCT_DIR="$REPO_ROOT/product"
VENV_DIR="$REPO_ROOT/.venv"
REQUIREMENTS_FILE="$PRODUCT_DIR/requirements.txt"

free_port() {
  if command -v lsof >/dev/null 2>&1; then
    local pids
    pids="$(lsof -ti tcp:"$PORT" 2>/dev/null || true)"
    if [[ -n "$pids" ]]; then
      kill $pids || true
      sleep 1
    fi
    return
  fi

  if command -v fuser >/dev/null 2>&1; then
    fuser -k "$PORT"/tcp >/dev/null 2>&1 || true
    sleep 1
  fi
}

ensure_python() {
  if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
    echo "error: $PYTHON_BIN is not available on PATH" >&2
    exit 1
  fi
}

ensure_venv() {
  if [[ ! -d "$VENV_DIR" ]]; then
    "$PYTHON_BIN" -m venv "$VENV_DIR"
  fi
  # shellcheck disable=SC1091
  source "$VENV_DIR/bin/activate"
}

install_dependencies() {
  if [[ ! -f "$REQUIREMENTS_FILE" ]]; then
    echo "error: expected requirements file at $REQUIREMENTS_FILE" >&2
    exit 1
  fi

  python -m pip install --upgrade pip >/dev/null
  python -m pip install -r "$REQUIREMENTS_FILE"
}

start_server() {
  cd "$REPO_ROOT"
  exec uvicorn "$APP_MODULE" --reload --port "$PORT"
}

free_port
ensure_python
ensure_venv
install_dependencies
start_server
