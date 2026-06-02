from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Dict


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _validate_ply(path: Path) -> Dict[str, object]:
    with path.open("rb") as handle:
        head = handle.read(4096)
    if not head.startswith(b"ply"):
        raise ValueError("PLY asset must start with a ply header")
    if b"end_header" not in head:
        raise ValueError("PLY asset is missing end_header")
    return {"header_valid": True}


def _validate_glb(path: Path) -> Dict[str, object]:
    with path.open("rb") as handle:
        magic = handle.read(4)
    if magic != b"glTF":
        raise ValueError("GLB asset must start with glTF magic")
    return {"magic_valid": True}


def _validate_obj(path: Path) -> Dict[str, object]:
    text = path.read_text(encoding="utf-8", errors="replace")
    if "\nv " not in "\n" + text or "\nf " not in "\n" + text:
        raise ValueError("OBJ asset must include at least one vertex and face")
    return {"mesh_tokens": True}


def validate_asset(path: Path, expected_format: str) -> Dict[str, object]:
    if not path.exists():
        raise FileNotFoundError(str(path))
    if not path.is_file():
        raise ValueError(f"asset path is not a file: {path}")
    if path.suffix.lower().lstrip(".") != expected_format.lower():
        raise ValueError(f"expected .{expected_format} asset, got {path.name}")
    size = path.stat().st_size
    if size <= 0:
        raise ValueError(f"asset is empty: {path}")
    detail: Dict[str, object] = {}
    if expected_format == "ply":
        detail.update(_validate_ply(path))
    elif expected_format == "glb":
        detail.update(_validate_glb(path))
    elif expected_format == "obj":
        detail.update(_validate_obj(path))
    elif expected_format == "spz":
        detail["container_valid"] = True
    else:
        raise ValueError(f"unsupported asset format: {expected_format}")
    detail.update({"sha256": sha256_file(path), "bytes": size})
    return detail
