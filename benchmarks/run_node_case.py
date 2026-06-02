#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import struct
import sys
import time
from pathlib import Path


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _validate_asset(path: Path, suffix: str) -> dict[str, object]:
    if suffix == "glb":
        header = path.read_bytes()[:12]
        if len(header) != 12:
            return {"valid": False, "reason": "GLB header is shorter than 12 bytes"}
        magic, version, declared_length = struct.unpack("<4sII", header)
        if magic != b"glTF":
            return {"valid": False, "reason": "GLB magic is not glTF"}
        if version != 2:
            return {"valid": False, "reason": f"GLB version is {version}, expected 2"}
        if declared_length != path.stat().st_size:
            return {
                "valid": False,
                "reason": f"GLB declared length {declared_length} does not match file size {path.stat().st_size}",
            }
        return {"valid": True, "kind": "glb", "version": version}
    if suffix == "ply":
        with path.open("rb") as handle:
            header_bytes = handle.read(4096)
        header = header_bytes.decode("ascii", errors="ignore")
        required = ["ply", "format ", "element vertex", "end_header"]
        missing = [token for token in required if token not in header]
        if missing:
            return {"valid": False, "reason": f"PLY header missing {', '.join(missing)}"}
        return {"valid": True, "kind": "ply"}
    if suffix == "obj":
        with path.open("r", encoding="utf-8", errors="ignore") as handle:
            sample = handle.read(8192)
        if "\nv " not in f"\n{sample}":
            return {"valid": False, "reason": "OBJ sample contains no vertex records"}
        return {"valid": True, "kind": "obj"}
    if suffix == "spz":
        return {"valid": path.stat().st_size > 0, "kind": "spz"}
    return {"valid": path.stat().st_size > 0, "kind": suffix or "unknown"}


def _asset_stats(path: str | None) -> dict[str, object]:
    if not path:
        return {"exists": False, "valid": False, "reason": "missing asset path"}
    asset_path = Path(path)
    suffix = asset_path.suffix.lower().lstrip(".")
    if not asset_path.exists():
        return {
            "path": str(asset_path),
            "exists": False,
            "bytes": 0,
            "suffix": suffix,
            "valid": False,
            "reason": "asset path does not exist",
        }
    validation = _validate_asset(asset_path, suffix)
    return {
        "path": str(asset_path),
        "exists": True,
        "bytes": asset_path.stat().st_size,
        "suffix": suffix,
        **validation,
    }


def run_lito(args: argparse.Namespace) -> dict[str, object]:
    sys.path.insert(0, str(args.node_root / "python"))
    from hapa_lito_node.config import load_settings
    from hapa_lito_node.executor import LiToExecutor
    from hapa_lito_node.models import CommandEnvelope
    from hapa_lito_node.persistence import LiToStore
    from hapa_lito_node.router import LiToRouter

    os.environ["HAPA_LITO_ROOT"] = str(args.node_root)
    os.environ["HAPA_LITO_ENGINE"] = args.engine
    os.environ["HAPA_LITO_DATA_DIR"] = str(args.work_dir / "data")
    os.environ["HAPA_LITO_ARTIFACT_ROOT"] = str(args.work_dir / "artifacts")
    if args.lito_repo:
        os.environ["HAPA_LITO_ML_LITO_PATH"] = str(args.lito_repo)
    if args.lito_download_dir:
        os.environ["HAPA_LITO_DOWNLOAD_DIR"] = str(args.lito_download_dir)

    settings = load_settings()
    store = LiToStore(settings.db_path)
    started = time.monotonic()
    try:
        router = LiToRouter(settings, store)
        response = router.dispatch(
            CommandEnvelope(
                actor="bench:hapa3d",
                command="generate.3d_asset",
                payload={
                    "input_paths": [str(args.image)],
                    "output_format": args.output_format,
                    "quality": args.quality,
                    "mint_as_card": True,
                    "queue": True,
                    "engine": args.engine,
                    "sampling_steps": args.sampling_steps,
                    "cfg_scale": args.cfg_scale,
                    "remove_background": not args.no_remove_background,
                    "crop": not args.no_crop,
                    "seed": args.seed,
                },
                provenance={"surface": "benchmark", "case_id": args.case_id},
            )
        )
        task = store.claim_next_task()
        if task is None:
            raise RuntimeError("no queued LiTo task was available")
        final = LiToExecutor(settings, store).execute(task)
        elapsed = time.monotonic() - started
        result = final.result or {}
        asset = _asset_stats(result.get("asset_path") if isinstance(result, dict) else None)
        return {
            "ok": final.status == "succeeded" and bool(asset.get("valid")),
            "node": "lito",
            "engine": args.engine,
            "case_id": args.case_id,
            "elapsed_seconds": elapsed,
            "task": final.model_dump(),
            "asset": asset,
        }
    finally:
        store.close()


def run_trellis(args: argparse.Namespace) -> dict[str, object]:
    sys.path.insert(0, str(args.node_root / "python"))
    from hapa_trellis_node.config import load_settings
    from hapa_trellis_node.executor import TrellisExecutor
    from hapa_trellis_node.models import CommandEnvelope
    from hapa_trellis_node.persistence import TrellisStore
    from hapa_trellis_node.router import TrellisRouter

    os.environ["HAPA_TRELLIS_ROOT"] = str(args.node_root)
    os.environ["HAPA_TRELLIS_ENGINE"] = args.engine
    os.environ["HAPA_TRELLIS_DATA_DIR"] = str(args.work_dir / "data")
    os.environ["HAPA_TRELLIS_ARTIFACT_ROOT"] = str(args.work_dir / "artifacts")
    if args.trellis_engine_dir:
        os.environ["HAPA_TRELLIS_ENGINE_DIR"] = str(args.trellis_engine_dir)
    if args.trellis_engine_python:
        os.environ["HAPA_TRELLIS_ENGINE_PYTHON"] = str(args.trellis_engine_python)

    settings = load_settings()
    store = TrellisStore(settings.db_path)
    started = time.monotonic()
    try:
        router = TrellisRouter(settings, store)
        response = router.dispatch(
            CommandEnvelope(
                actor="bench:hapa3d",
                kind="generate.3d_asset",
                payload={
                    "image_path": str(args.image),
                    "output_format": args.output_format,
                    "quality": args.quality,
                    "queue": True,
                    "mint_card": True,
                    "pipeline_type": args.pipeline_type,
                    "texture_size": args.texture_size,
                    "seed": args.seed,
                    "no_texture": args.no_texture,
                    "engine": args.engine,
                },
                provenance={"surface": "benchmark", "case_id": args.case_id},
            )
        )
        task = store.claim_next_task()
        if task is None:
            raise RuntimeError("no queued Trellis task was available")
        final = TrellisExecutor(settings, store).execute(task)
        elapsed = time.monotonic() - started
        result = final.result or {}
        asset = _asset_stats(result.get("asset_path") if isinstance(result, dict) else None)
        return {
            "ok": final.status == "succeeded" and bool(asset.get("valid")),
            "node": "trellis",
            "engine": args.engine,
            "case_id": args.case_id,
            "elapsed_seconds": elapsed,
            "task": final.model_dump(),
            "asset": asset,
        }
    finally:
        store.close()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run one Hapa 3D node benchmark case in-process.")
    parser.add_argument("--node", choices=["lito", "trellis"], required=True)
    parser.add_argument("--node-root", type=Path, required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--result-json", type=Path, required=True)
    parser.add_argument("--case-id", required=True)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--engine", required=True)
    parser.add_argument("--output-format", required=True)
    parser.add_argument("--quality", default="standard")
    parser.add_argument("--seed", type=int, default=303)
    parser.add_argument("--sampling-steps", type=int, default=12)
    parser.add_argument("--cfg-scale", type=float, default=3.0)
    parser.add_argument("--no-remove-background", action="store_true")
    parser.add_argument("--no-crop", action="store_true")
    parser.add_argument("--lito-repo", type=Path)
    parser.add_argument("--lito-download-dir", type=Path)
    parser.add_argument("--pipeline-type", default="512")
    parser.add_argument("--texture-size", type=int, default=512)
    parser.add_argument("--no-texture", action="store_true")
    parser.add_argument("--trellis-engine-dir", type=Path)
    parser.add_argument("--trellis-engine-python", type=Path)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.node_root = args.node_root.expanduser().resolve()
    args.work_dir = args.work_dir.expanduser().resolve()
    args.image = args.image.expanduser().resolve()
    try:
        payload = run_lito(args) if args.node == "lito" else run_trellis(args)
    except Exception as exc:
        payload = {
            "ok": False,
            "node": args.node,
            "engine": args.engine,
            "case_id": args.case_id,
            "error": str(exc),
        }
        _write_json(args.result_json, payload)
        raise
    _write_json(args.result_json, payload)
    print(f"BENCH_RESULT={args.result_json}")


if __name__ == "__main__":
    main()
