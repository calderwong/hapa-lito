#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LITO_REPO="${HAPA_LITO_ML_LITO_PATH:-$HOME/Desktop/ml-lito}"
PORT="${HAPA_LITO_PORT:-8759}"

export HAPA_LITO_ROOT="$ROOT"
export HAPA_LITO_ENGINE="${HAPA_LITO_ENGINE:-lito-mlx}"
export HAPA_LITO_ML_LITO_PATH="$LITO_REPO"
export PYTHONPATH="$ROOT/python${PYTHONPATH:+:$PYTHONPATH}"

cd "$LITO_REPO"
exec pixi run python -m uvicorn hapa_lito_node.app:app --host 127.0.0.1 --port "$PORT"
