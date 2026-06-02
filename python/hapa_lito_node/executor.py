from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Dict, Optional

from pydantic import ValidationError

from .asset_validation import sha256_file, validate_asset
from .card_mint import mint_model_card
from .config import Settings
from .engines.lito_mlx_adapter import LiToMlxAdapter
from .engines.stub_adapter import StubLiToAdapter
from .hypercore_bridge import append_card_if_configured
from .models import GeneratePayload, TaskRecord
from .persistence import LiToStore


def _select_adapter(settings: Settings, engine: Optional[str]):
    selected = engine or settings.engine
    if selected == "stub":
        return StubLiToAdapter()
    if selected == "lito-mlx":
        return LiToMlxAdapter(settings.lito_repo_path, settings.lito_checkpoint_url, settings.lito_download_dir)
    raise ValueError(f"unsupported engine: {selected}")


class LiToExecutor:
    def __init__(self, settings: Settings, store: LiToStore):
        self.settings = settings
        self.store = store

    def execute(self, task: TaskRecord) -> TaskRecord:
        command = dict(task.request)
        if command.get("command") != "generate.3d_asset" and command.get("kind") != "generate.3d_asset":
            raise ValueError(f"unsupported queued command: {command.get('command') or command.get('kind')}")
        try:
            self.store.update_task(task.task_id, stage="input.validating", progress=0.05)
            payload_model = GeneratePayload.model_validate(command.get("payload", {}))
            payload = payload_model.model_dump()
            input_path = Path(payload["input_paths"][0]).expanduser().resolve()
            if not input_path.exists() or not input_path.is_file():
                raise FileNotFoundError(f"input path does not exist or is not a file: {input_path}")
            payload["input_paths"] = [str(input_path)]
            engine_name = payload.get("engine") or self.settings.engine
            payload["engine"] = engine_name
            if engine_name == "lito-mlx":
                payload["checkpoint_url"] = self.settings.lito_checkpoint_url
            command["payload"] = payload

            run_dir = self.settings.artifact_root / "runs" / task.task_id
            input_dir = run_dir / "input"
            output_dir = run_dir / "output"
            input_dir.mkdir(parents=True, exist_ok=True)
            output_dir.mkdir(parents=True, exist_ok=True)
            staged_input = input_dir / input_path.name
            if staged_input != input_path:
                shutil.copy2(input_path, staged_input)
            self.store.update_task(task.task_id, stage="input.staging", progress=0.12)

            adapter = _select_adapter(self.settings, engine_name)
            self.store.log_event("engine.selected", {"engine": adapter.name}, task.task_id)
            self.store.update_task(task.task_id, stage="model.loading", progress=0.18)

            stage_name = "lito.sampling" if adapter.name == "lito-mlx" else "stub.generating"
            self.store.update_task(task.task_id, stage=stage_name, progress=0.35)
            asset_path = adapter.generate(payload, output_dir)

            self.store.update_task(task.task_id, stage="asset.validating", progress=0.82)
            validation = validate_asset(asset_path, payload["output_format"])
            asset = self.store.create_asset(
                task_id=task.task_id,
                kind="model3d",
                path=str(asset_path),
                format=payload["output_format"],
                sha256=str(validation["sha256"]),
                bytes_count=int(validation["bytes"]),
                metadata={
                    "engine": adapter.name,
                    "quality": payload["quality"],
                    "validation": validation,
                    "source_sha256": sha256_file(input_path),
                    "license": "research_only" if adapter.name == "lito-mlx" else "test_fixture",
                },
            )

            manifest = {
                "task_id": task.task_id,
                "command": command,
                "asset": asset.model_dump(),
                "validation": validation,
            }
            manifest_path = run_dir / "manifest.json"
            manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

            result: Dict[str, object] = {
                "asset_id": asset.asset_id,
                "asset_path": asset.path,
                "asset_format": asset.format,
                "asset_sha256": asset.sha256,
                "manifest_path": str(manifest_path),
                "hypercore_status": "card_manifest_ready",
            }
            if payload.get("mint_as_card", True):
                self.store.update_task(task.task_id, stage="card.minting", progress=0.92)
                card = mint_model_card(task.task_id, command, asset, run_dir)
                result["card_id"] = card["card_id"]
                result["card_path"] = card["card_path"]
                result["card_sha256"] = card["card_sha256"]
                bridge = append_card_if_configured(self.settings, Path(str(card["card_path"])))
                result["hypercore"] = bridge
                result["hypercore_status"] = bridge.get("status", "unknown")
            self.store.update_task(
                task.task_id,
                status="succeeded",
                stage="complete",
                progress=1.0,
                result=result,
                completed=True,
            )
            self.store.log_event("task.succeeded", result, task.task_id)
        except (Exception, ValidationError) as exc:
            self.store.update_task(
                task.task_id,
                status="failed",
                stage="failed",
                progress=1.0,
                error=str(exc),
                completed=True,
            )
            self.store.log_event("task.failed", {"error": str(exc)}, task.task_id)
        return self.store.get_task(task.task_id)
