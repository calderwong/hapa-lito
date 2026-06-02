from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from .config import Settings
from .engine_status import assess_lito_environment
from .models import CommandEnvelope, GeneratePayload
from .persistence import LiToStore

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".heic", ".tif", ".tiff", ".bmp"}


class LiToRouter:
    def __init__(self, settings: Settings, store: LiToStore):
        self.settings = settings
        self.store = store

    def capabilities(self) -> Dict[str, Any]:
        return {
            "node": ".hapaLiTo",
            "api_version": "1.0",
            "compatibility_api_versions": ["v1"],
            "engines": ["stub", "lito-mlx"],
            "active_engine": self.settings.engine,
            "native_output_formats": ["ply", "spz"],
            "conversion_output_formats": ["glb", "obj"],
            "output_formats": ["ply", "spz", "glb", "obj"],
            "qualities": ["standard", "high"],
            "commands": [
                "generate.3d_asset",
                "capabilities.get",
                "tasks.get",
                "tasks.list",
                "assets.get",
                "assets.list",
                "docs.read",
            ],
            "hapa_protocol": {
                "command_envelope": "1.0",
                "ui_cli_api_parity": True,
                "loopback_bearer_auth": True,
                "queue_first": True,
                "card_provenance": True,
                "telemetry": True,
                "mode_gravity": ["browse", "forge", "navigate", "compose"],
            },
            "license": {
                "lito_model": "Apple ML Research Model License - research purposes only",
                "commercial_use_cleared": False,
            },
            "api": {
                "health": "/health",
                "local_session": "/local/session",
                "commands": "/v1/commands",
                "tasks": "/v1/tasks",
                "assets": "/v1/assets",
                "events": "/v1/events",
                "telemetry": "/v1/telemetry",
                "docs": "/v1/docs",
            },
            "artifact_root": str(self.settings.artifact_root),
            "lito_engine_status": assess_lito_environment(self.settings.lito_repo_path),
        }

    def dispatch(self, envelope: CommandEnvelope) -> Dict[str, Any]:
        command = envelope.to_command_dict()
        self.store.log_event("command.received", {"command": envelope.command, "command_id": envelope.command_id})
        if envelope.command == "capabilities.get":
            return {"ok": True, "capabilities": self.capabilities()}
        if envelope.command == "generate.3d_asset":
            return self._queue_generate(envelope, command)
        if envelope.command == "tasks.get":
            task_id = str(envelope.payload.get("task_id", ""))
            return {"ok": True, "task": self.store.get_task(task_id).model_dump()}
        if envelope.command == "tasks.list":
            limit = int(envelope.payload.get("limit", 50))
            return {"ok": True, "tasks": [task.model_dump() for task in self.store.list_tasks(limit)]}
        if envelope.command == "assets.get":
            asset_id = str(envelope.payload.get("asset_id", ""))
            return {"ok": True, "asset": self.store.get_asset(asset_id).model_dump()}
        if envelope.command == "assets.list":
            limit = int(envelope.payload.get("limit", 50))
            return {"ok": True, "assets": [asset.model_dump() for asset in self.store.list_assets(limit)]}
        if envelope.command == "docs.read":
            name = str(envelope.payload.get("name", "README.md"))
            return {"ok": True, "doc": self.read_doc(name)}
        raise ValueError(f"unsupported command: {envelope.command}")

    def _queue_generate(self, envelope: CommandEnvelope, command: Dict[str, Any]) -> Dict[str, Any]:
        payload = GeneratePayload.model_validate(envelope.payload)
        paths = self._expand_input_paths(payload.input_paths)
        tasks = []
        for index, path in enumerate(paths):
            payload_data = payload.model_dump()
            payload_data["input_paths"] = [str(path)]
            payload_data["source_index"] = index
            child_command = dict(command)
            child_command["payload"] = payload_data
            task = self.store.create_task(child_command)
            tasks.append(task.model_dump())
        return {
            "ok": True,
            "queued": True,
            "task": tasks[0] if len(tasks) == 1 else None,
            "tasks": tasks,
            "batch": {"input_count": len(paths), "queue_requested": payload.queue},
        }

    def _expand_input_paths(self, raw_paths: List[str]) -> List[Path]:
        expanded: List[Path] = []
        for raw in raw_paths:
            path = Path(raw).expanduser().resolve()
            if not path.exists():
                raise FileNotFoundError(str(path))
            if path.is_dir():
                for child in sorted(path.rglob("*")):
                    if child.is_file() and child.suffix.lower() in IMAGE_SUFFIXES:
                        expanded.append(child)
            elif path.is_file():
                if path.suffix.lower() not in IMAGE_SUFFIXES:
                    raise ValueError(f"unsupported input image type: {path}")
                expanded.append(path)
            else:
                raise ValueError(f"unsupported input path: {path}")
        if not expanded:
            raise ValueError("no supported image files found")
        return expanded

    def asset_download_path(self, asset_id: str) -> Path:
        asset = self.store.get_asset(asset_id)
        path = Path(asset.path).expanduser().resolve()
        artifact_root = self.settings.artifact_root.resolve()
        if artifact_root not in path.parents and path != artifact_root:
            raise PermissionError("asset path is outside artifact root")
        if not path.exists() or not path.is_file():
            raise FileNotFoundError(str(path))
        return path

    def docs_index(self) -> List[str]:
        names = ["README.md"]
        docs_dir = self.settings.project_root / "docs"
        if docs_dir.exists():
            names.extend(sorted(item.name for item in docs_dir.glob("*.md")))
        return names

    def read_doc(self, name: str) -> Dict[str, str]:
        allowed = {item: item for item in self.docs_index()}
        if name not in allowed:
            raise FileNotFoundError(name)
        if name == "README.md":
            path = self.settings.project_root / "README.md"
        else:
            path = self.settings.project_root / "docs" / name
        return {"name": name, "path": str(path), "markdown": path.read_text(encoding="utf-8")}
