#!/usr/bin/env bash
set -euo pipefail

ROOT="${HAPA_LITO_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
LITO_REPO="${HAPA_LITO_ML_LITO_PATH:-$HOME/Desktop/ml-lito}"
PIXI_BIN="${PIXI_BIN:-/opt/homebrew/bin/pixi}"
PORT="${HAPA_LITO_PORT:-8759}"
HOST="${HAPA_LITO_HOST:-127.0.0.1}"

export HAPA_LITO_ROOT="$ROOT"
export HAPA_LITO_ENGINE="${HAPA_LITO_ENGINE:-lito-mlx}"
export HAPA_LITO_ML_LITO_PATH="$LITO_REPO"
export HAPA_LITO_DOWNLOAD_DIR="${HAPA_LITO_DOWNLOAD_DIR:-$ROOT/artifacts/lito}"
export PYTHONPATH="$ROOT/python${PYTHONPATH:+:$PYTHONPATH}"

cd "$LITO_REPO"
exec "$PIXI_BIN" run python -m uvicorn hapa_lito_node.app:app --host "$HOST" --port "$PORT"
