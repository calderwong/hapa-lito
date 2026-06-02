from __future__ import annotations

import json
from pathlib import Path
from typing import Dict
from uuid import uuid4

from .asset_validation import sha256_file
from .models import AssetRecord, utc_now
from .provenance import file_provenance


def mint_model_card(task_id: str, command: Dict[str, object], asset: AssetRecord, run_dir: Path) -> Dict[str, object]:
    payload = command.get("payload", {})
    if not isinstance(payload, dict):
        payload = {}
    input_paths = payload.get("input_paths") or []
    source_path = str(input_paths[0]) if input_paths else ""
    engine = payload.get("engine") or "stub"
    card_id = f"lito-card-{uuid4()}"
    card = {
        "type": "card",
        "api_version": "1.0",
        "id": card_id,
        "kind": "model3d",
        "mediaKind": "model3d",
        "title": "Hapa LiTo 3D Asset",
        "createdAt": utc_now(),
        "asset": {
            "asset_id": asset.asset_id,
            "localPath": asset.path,
            "format": asset.format,
            "sha256": asset.sha256,
            "bytes": asset.bytes,
        },
        "source": file_provenance(source_path),
        "hapa": {
            "node": ".hapaLiTo",
            "task_id": task_id,
            "command_id": command.get("command_id"),
            "engine": engine,
            "hypercore_status": "card_manifest_ready",
        },
        "model": {
            "name": "Apple LiTo" if engine == "lito-mlx" else "Hapa LiTo Stub",
            "license": "Apple ML Research Model License - research purposes only" if engine == "lito-mlx" else "hapa-test-fixture",
            "checkpoint": payload.get("checkpoint_url"),
        },
        "provenance": {
            "surface": command.get("provenance", {}).get("surface", "unknown") if isinstance(command.get("provenance"), dict) else "unknown",
            "actor": command.get("actor"),
            "parameters": payload,
        },
        "tags": ["hapa", "lito", "model3d", "gaussian-splat", "generated"],
    }
    card_path = run_dir / "card.json"
    card_path.write_text(json.dumps(card, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return {"card_id": card_id, "card_path": str(card_path), "card_sha256": sha256_file(card_path), "card": card}
