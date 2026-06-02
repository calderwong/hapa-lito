from __future__ import annotations

from pathlib import Path
from typing import Dict

from .asset_validation import sha256_file


def file_provenance(path_value: str) -> Dict[str, object]:
    path = Path(path_value).expanduser().resolve()
    payload: Dict[str, object] = {"localPath": str(path)}
    if path.exists() and path.is_file():
        payload.update({"sha256": sha256_file(path), "bytes": path.stat().st_size})
    else:
        payload.update({"missing": True})
    return payload
