from __future__ import annotations

import json
import os
import secrets
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

DEFAULT_CHECKPOINT_URL = "https://ml-site.cdn-apple.com/models/lito/lito_dit_rgba.ckpt"


@dataclass(frozen=True)
class Settings:
    project_root: Path
    data_dir: Path
    db_path: Path
    artifact_root: Path
    runtime_path: Path
    token_path: Path
    host: str
    port: int
    token: str
    engine: str
    lito_repo_path: Optional[Path]
    lito_checkpoint_url: str
    lito_download_dir: Path
    hypercore_storage_dir: Optional[Path]
    hypercore_node_modules_dir: Optional[Path]
    worker_poll_seconds: float


def _root() -> Path:
    raw = os.environ.get("HAPA_LITO_ROOT")
    if raw:
        return Path(raw).expanduser().resolve()
    return Path.cwd().resolve()


def _read_or_create_token(path: Path) -> str:
    env_token = os.environ.get("HAPA_LITO_TOKEN")
    if env_token:
        return env_token.strip()
    if path.exists():
        return path.read_text(encoding="utf-8").strip()
    token = secrets.token_hex(32)
    path.write_text(token + "\n", encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return token


def _optional_path(env_name: str) -> Optional[Path]:
    raw = os.environ.get(env_name)
    if not raw:
        return None
    return Path(raw).expanduser().resolve()


def load_settings() -> Settings:
    project_root = _root()
    data_dir = Path(os.environ.get("HAPA_LITO_DATA_DIR", project_root / "data")).expanduser().resolve()
    artifact_root = Path(
        os.environ.get("HAPA_LITO_ARTIFACT_ROOT", Path.home() / "hapa_artifacts" / "hapa-lito")
    ).expanduser().resolve()
    token_path = Path(os.environ.get("HAPA_LITO_TOKEN_PATH", project_root / ".node_token")).expanduser().resolve()
    lito_download_dir = Path(os.environ.get("HAPA_LITO_DOWNLOAD_DIR", project_root / "artifacts" / "lito")).expanduser().resolve()
    data_dir.mkdir(parents=True, exist_ok=True)
    artifact_root.mkdir(parents=True, exist_ok=True)
    token_path.parent.mkdir(parents=True, exist_ok=True)
    lito_download_dir.mkdir(parents=True, exist_ok=True)
    return Settings(
        project_root=project_root,
        data_dir=data_dir,
        db_path=data_dir / "hapa_lito.db",
        artifact_root=artifact_root,
        runtime_path=data_dir / "runtime.json",
        token_path=token_path,
        host=os.environ.get("HAPA_LITO_HOST", "127.0.0.1"),
        port=int(os.environ.get("HAPA_LITO_PORT", "8759")),
        token=_read_or_create_token(token_path),
        engine=os.environ.get("HAPA_LITO_ENGINE", "stub"),
        lito_repo_path=_optional_path("HAPA_LITO_ML_LITO_PATH"),
        lito_checkpoint_url=os.environ.get("HAPA_LITO_CHECKPOINT_URL", DEFAULT_CHECKPOINT_URL),
        lito_download_dir=lito_download_dir,
        hypercore_storage_dir=_optional_path("HAPA_LITO_HYPERCORE_STORAGE_DIR"),
        hypercore_node_modules_dir=_optional_path("HAPA_LITO_NODE_MODULES_DIR"),
        worker_poll_seconds=float(os.environ.get("HAPA_LITO_WORKER_POLL_SECONDS", "0.5")),
    )


def write_runtime(settings: Settings) -> None:
    runtime = {
        "service": "hapa-lito",
        "node": ".hapaLiTo",
        "base_url": f"http://{settings.host}:{settings.port}",
        "token_path": str(settings.token_path),
        "db_path": str(settings.db_path),
        "artifact_root": str(settings.artifact_root),
        "engine": settings.engine,
        "lito_repo_path": str(settings.lito_repo_path) if settings.lito_repo_path else None,
        "lito_checkpoint_url": settings.lito_checkpoint_url,
        "lito_download_dir": str(settings.lito_download_dir),
        "hypercore_storage_dir": str(settings.hypercore_storage_dir) if settings.hypercore_storage_dir else None,
    }
    settings.runtime_path.write_text(json.dumps(runtime, indent=2, sort_keys=True) + "\n", encoding="utf-8")
