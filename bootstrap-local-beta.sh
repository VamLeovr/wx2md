#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$ROOT_DIR/.venv"
PY_BIN="$VENV_DIR/bin/python"
PIP_BIN="$VENV_DIR/bin/pip"
BAOYU_FETCH_DIR="$HOME/.codex/skills/baoyu-url-to-markdown/scripts/vendor/baoyu-fetch"

echo "[clip-url] repo: $ROOT_DIR"

if [ ! -d "$VENV_DIR" ]; then
  echo "[clip-url] creating virtualenv at $VENV_DIR"
  python3 -m venv "$VENV_DIR"
fi

echo "[clip-url] upgrading pip/setuptools/wheel"
"$PY_BIN" -m pip install --upgrade pip setuptools wheel

echo "[clip-url] installing editable package with dev extras"
"$PIP_BIN" install -e '.[dev]'

if [ -d "$BAOYU_FETCH_DIR" ]; then
  if [ ! -d "$BAOYU_FETCH_DIR/node_modules" ]; then
    echo "[clip-url] bootstrapping baoyu-fetch dependencies"
    (cd "$BAOYU_FETCH_DIR" && npm install)
  else
    echo "[clip-url] baoyu-fetch dependencies already present"
  fi
else
  echo "[clip-url] baoyu-fetch vendor directory not found; skipping npm bootstrap"
fi

echo "[clip-url] running tests"
PYTHONPATH="$ROOT_DIR/src" "$PY_BIN" -m pytest -q

echo "[clip-url] running doctor"
PYTHONPATH="$ROOT_DIR/src" "$PY_BIN" -m wx2md doctor || true

echo "[clip-url] bootstrap complete"
