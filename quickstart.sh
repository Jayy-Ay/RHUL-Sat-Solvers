#!/usr/bin/env bash
# Do 'bash quickstart.sh' to run the website (locally)

# Quickstart script for the product display service.
set -euo pipefail

PORT="${PORT:-8000}"

# Free the server port first so a stale process cannot block startup.
if command -v lsof >/dev/null 2>&1; then
  PIDS="$(lsof -ti tcp:"$PORT" 2>/dev/null || true)"
  if [[ -n "$PIDS" ]]; then
    kill $PIDS || true
    sleep 1
  fi
elif command -v fuser >/dev/null 2>&1; then
  fuser -k "$PORT"/tcp >/dev/null 2>&1 || true
  sleep 1
fi

# Determine the directory of this script and change to it.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PYTHON_BIN="${PYTHON_BIN:-python3}"
VENV_DIR="$SCRIPT_DIR/.venv"

# Check if the specified Python binary is available. Else, print an error message and exit.
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  echo "error: $PYTHON_BIN is not available on PATH" >&2
  exit 1
fi

# Create a virtual environment if it doesn't exist.
if [[ ! -d "$VENV_DIR" ]]; then
  "$PYTHON_BIN" -m venv "$VENV_DIR"
fi

# Activate the virtual environment and install dependencies.
source "$VENV_DIR/bin/activate"

# Upgrade pip and install dependencies from requirements.txt,
python -m pip install --upgrade pip >/dev/null
python -m pip install -r requirements.txt

# Start the FastAPI application using uvicorn with auto-reload enabled.
exec uvicorn product.Display.app:app --reload --port "$PORT"