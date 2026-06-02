from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Dict

from .config import Settings


def append_card_if_configured(settings: Settings, card_path: Path) -> Dict[str, object]:
    if not settings.hypercore_storage_dir:
        return {"status": "not_configured"}
    script_path = settings.project_root / "scripts" / "hypercore_append_card.mjs"
    if not script_path.exists():
        return {"status": "blocked", "error": f"missing bridge script: {script_path}"}
    node_modules_dir = settings.hypercore_node_modules_dir or Path(
        os.environ.get("HAPA_DEV_PROTO_NODE_MODULES_DIR") or (Path.home() / "Desktop" / "hapa-dev-proto" / "node_modules")
    )
    command = [
        "node",
        str(script_path),
        "--storage-dir",
        str(settings.hypercore_storage_dir),
        "--node-modules-dir",
        str(node_modules_dir),
        "--card",
        str(card_path),
    ]
    proc = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    if proc.returncode != 0:
        return {"status": "failed", "returncode": proc.returncode, "stderr": proc.stderr[-2000:], "stdout": proc.stdout[-2000:]}
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"status": "failed", "error": "bridge returned non-json output", "stdout": proc.stdout[-2000:]}
    payload.setdefault("status", "appended")
    return payload
