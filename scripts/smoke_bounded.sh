#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$ROOT/python${PYTHONPATH:+:$PYTHONPATH}"
PYTHON_BIN="${PYTHON_BIN:-python3}"

"$PYTHON_BIN" "$ROOT/tests/run_baseline.py"
"$PYTHON_BIN" "$ROOT/tests/run_api_smoke.py"
"$PYTHON_BIN" "$ROOT/tests/run_hypercore_bridge.py"
swift build --package-path "$ROOT/Packages/LiToCore"
swift run --package-path "$ROOT/Packages/LiToCore" LiToCoreSchemaCheck
swift build --package-path "$ROOT/Apps/HapaLiToApp"
