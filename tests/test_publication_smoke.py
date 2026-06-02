from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run_script(relative_path: str) -> None:
    subprocess.run(
        [sys.executable, str(ROOT / relative_path)],
        cwd=ROOT,
        check=True,
        timeout=120,
    )


def test_baseline_script() -> None:
    run_script("tests/run_baseline.py")


def test_api_smoke_script() -> None:
    run_script("tests/run_api_smoke.py")


def test_hypercore_bridge_script() -> None:
    run_script("tests/run_hypercore_bridge.py")
