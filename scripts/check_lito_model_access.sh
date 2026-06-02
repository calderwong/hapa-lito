#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-$ROOT/.venv/bin/python}"

export PYTHONPATH="$ROOT/python${PYTHONPATH:+:$PYTHONPATH}"
"$PYTHON_BIN" -m hapa_lito_node.cli doctor
