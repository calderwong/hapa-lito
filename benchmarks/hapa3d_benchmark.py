#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import time
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Callable


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "benchmarks" / "run_node_case.py"
DEFAULT_LITO_REPO = Path(os.environ.get("HAPA_LITO_ML_LITO_PATH") or (Path.home() / "Desktop" / "ml-lito"))
DEFAULT_TRELLIS_ENGINE = Path(
    os.environ.get("HAPA_TRELLIS_ENGINE_PATH") or (Path.home() / "Desktop" / "hapa-trellis-mac-3d-generation" / "upstream" / "trellis-mac")
)
DEFAULT_TRELLIS_ROOT = Path(os.environ.get("HAPA_TRELLIS_ROOT") or (Path.home() / "Desktop" / "hapa-trellis"))


@dataclass(frozen=True)
class CaseSpec:
    case_id: str
    title: str
    description: str
    generator: str


CASES = [
    CaseSpec(
        "alpha-ring",
        "Alpha Ring",
        "Transparent object with a bright circular body and small base.",
        "alpha_ring",
    ),
    CaseSpec(
        "faceted-block",
        "Faceted Block",
        "Opaque three-face block with hard shaded edges for geometry consistency.",
        "faceted_block",
    ),
    CaseSpec(
        "shoe-reference",
        "Trellis Shoe Reference",
        "Known Trellis reference image copied from the local trellis-mac checkout when available.",
        "shoe_reference",
    ),
]


def _png_chunk(tag: bytes, payload: bytes) -> bytes:
    body = tag + payload
    return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)


def write_rgba_png(path: Path, width: int, height: int, pixel: Callable[[int, int], tuple[int, int, int, int]]) -> None:
    rows = []
    for y in range(height):
        row = bytearray([0])
        for x in range(width):
            row.extend(pixel(x, y))
        rows.append(bytes(row))
    raw = b"".join(rows)
    data = (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + _png_chunk(b"IDAT", zlib.compress(raw, 9))
        + _png_chunk(b"IEND", b"")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def in_poly(x: float, y: float, points: list[tuple[float, float]]) -> bool:
    inside = False
    j = len(points) - 1
    for i, point in enumerate(points):
        xi, yi = point
        xj, yj = points[j]
        intersects = (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi
        if intersects:
            inside = not inside
        j = i
    return inside


def make_alpha_ring(path: Path) -> None:
    def pixel(x: int, y: int) -> tuple[int, int, int, int]:
        cx, cy = 256, 226
        dx, dy = x - cx, y - cy
        d = (dx * dx + dy * dy) ** 0.5
        if 122 <= d <= 176:
            shine = max(0, int(70 - (dx + dy) * 0.08))
            return (30 + shine, 205 + shine // 2, 255, 255)
        if 216 <= x <= 304 and 330 <= y <= 448:
            shade = int((y - 330) * 0.5)
            return (255, max(90, 218 - shade), 20, 255)
        if 178 <= x <= 342 and 422 <= y <= 462:
            return (230, 72, 176, 255)
        return (0, 0, 0, 0)

    write_rgba_png(path, 512, 512, pixel)


def make_faceted_block(path: Path) -> None:
    top = [(142, 180), (270, 112), (394, 182), (264, 250)]
    left = [(142, 180), (264, 250), (264, 398), (138, 324)]
    right = [(264, 250), (394, 182), (396, 326), (264, 398)]

    def pixel(x: int, y: int) -> tuple[int, int, int, int]:
        if in_poly(x, y, top):
            return (74, 223, 154, 255)
        if in_poly(x, y, left):
            return (30, 128, 220, 255)
        if in_poly(x, y, right):
            return (240, 190, 52, 255)
        if 170 <= x <= 358 and 398 <= y <= 426:
            return (40, 44, 52, 180)
        return (0, 0, 0, 0)

    write_rgba_png(path, 512, 512, pixel)


def copy_shoe_reference(path: Path, trellis_engine: Path) -> bool:
    source = trellis_engine / "assets" / "shoe_input.png"
    if not source.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, path)
    return True


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def materialize_cases(output_dir: Path, trellis_engine: Path) -> list[dict[str, object]]:
    case_dir = output_dir / "inputs"
    materialized = []
    for spec in CASES:
        path = case_dir / f"{spec.case_id}.png"
        if spec.generator == "alpha_ring":
            make_alpha_ring(path)
        elif spec.generator == "faceted_block":
            make_faceted_block(path)
        elif spec.generator == "shoe_reference":
            if not copy_shoe_reference(path, trellis_engine):
                continue
        else:
            raise ValueError(spec.generator)
        materialized.append(
            {
                "case_id": spec.case_id,
                "title": spec.title,
                "description": spec.description,
                "image_path": str(path),
                "sha256": sha256(path),
                "bytes": path.stat().st_size,
            }
        )
    return materialized


def node_command(args: argparse.Namespace, node: str, mode: str) -> tuple[list[str], dict[str, str], Path]:
    env = os.environ.copy()
    if node == "lito":
        engine = "lito-mlx" if mode == "real" else "stub"
        env["PYTHONPATH"] = str(args.lito_root / "python") + os.pathsep + env.get("PYTHONPATH", "")
        env["HAPA_LITO_DISABLE_TORCH_COMPILE"] = "1" if args.disable_lito_compile else env.get("HAPA_LITO_DISABLE_TORCH_COMPILE", "")
        if mode == "real":
            return ["pixi", "run", "python", str(RUNNER), "--engine", engine], env, args.lito_repo
        return [str(args.lito_root / ".venv" / "bin" / "python"), str(RUNNER), "--engine", engine], env, args.lito_root
    if node == "trellis":
        engine = "trellis-mac" if mode == "real" else "stub"
        env["PYTHONPATH"] = str(args.trellis_root / "python") + os.pathsep + env.get("PYTHONPATH", "")
        return [str(args.trellis_root / ".venv" / "bin" / "python"), str(RUNNER), "--engine", engine], env, args.trellis_root
    raise ValueError(node)


def run_case(args: argparse.Namespace, run_dir: Path, case: dict[str, object], node: str, mode: str) -> dict[str, object]:
    command_prefix, env, cwd = node_command(args, node, mode)
    node_root = args.lito_root if node == "lito" else args.trellis_root
    output_format = args.lito_output_format if node == "lito" else args.trellis_output_format
    quality = args.lito_quality if node == "lito" else args.trellis_quality
    work_dir = run_dir / "work" / node / str(case["case_id"])
    result_json = run_dir / "results" / node / f"{case['case_id']}.json"

    command = [
        *command_prefix,
        "--node",
        node,
        "--node-root",
        str(node_root),
        "--work-dir",
        str(work_dir),
        "--result-json",
        str(result_json),
        "--case-id",
        str(case["case_id"]),
        "--image",
        str(case["image_path"]),
        "--output-format",
        output_format,
        "--quality",
        quality,
        "--seed",
        str(args.seed),
    ]
    if node == "lito":
        command.extend(
            [
                "--sampling-steps",
                str(args.lito_sampling_steps),
                "--cfg-scale",
                str(args.lito_cfg_scale),
                "--lito-repo",
                str(args.lito_repo),
                "--lito-download-dir",
                str(args.lito_download_dir),
            ]
        )
    else:
        command.extend(
            [
                "--pipeline-type",
                args.trellis_pipeline_type,
                "--texture-size",
                str(args.trellis_texture_size),
                "--trellis-engine-dir",
                str(args.trellis_engine_dir),
            ]
        )
        if args.trellis_no_texture:
            command.append("--no-texture")

    started = time.monotonic()
    proc = subprocess.run(command, cwd=str(cwd), env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    elapsed = time.monotonic() - started
    log_path = run_dir / "logs" / node / f"{case['case_id']}.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(proc.stdout, encoding="utf-8", errors="replace")

    if result_json.exists():
        result = json.loads(result_json.read_text(encoding="utf-8"))
    else:
        result = {
            "ok": False,
            "node": node,
            "case_id": case["case_id"],
            "error": "runner did not write result json",
        }
    result["process_returncode"] = proc.returncode
    result["process_elapsed_seconds"] = elapsed
    result["log_path"] = str(log_path)
    result["mode"] = mode
    return result


def write_report(run_dir: Path, cases: list[dict[str, object]], results: list[dict[str, object]]) -> None:
    summary = {
        "ok": all(item.get("ok") for item in results),
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "cases": cases,
        "results": results,
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    lines = ["# Hapa 3D Benchmark", "", f"Run: `{run_dir}`", ""]
    lines.append("| Node | Mode | Case | OK | Seconds | Format | Bytes | Asset |")
    lines.append("| --- | --- | --- | --- | ---: | --- | ---: | --- |")
    for item in results:
        asset = item.get("asset") or {}
        task = item.get("task") or {}
        result = task.get("result") or {}
        lines.append(
            "| {node} | {mode} | {case} | {ok} | {seconds:.2f} | {fmt} | {bytes} | `{asset_path}` |".format(
                node=item.get("node"),
                mode=item.get("mode"),
                case=item.get("case_id"),
                ok="yes" if item.get("ok") else "no",
                seconds=float(item.get("elapsed_seconds") or item.get("process_elapsed_seconds") or 0),
                fmt=result.get("asset_format") or asset.get("suffix") or "",
                bytes=asset.get("bytes") or 0,
                asset_path=asset.get("path") or "",
            )
        )
    lines.append("")
    lines.append("Inputs:")
    for case in cases:
        lines.append(f"- `{case['case_id']}`: `{case['image_path']}` sha256 `{case['sha256']}`")
    (run_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Benchmark .hapaLiTo and .hapaTrellis against shared image-to-3D work requests.")
    parser.add_argument("--mode", choices=["stub", "real"], default="stub")
    parser.add_argument("--node", action="append", choices=["lito", "trellis"], dest="nodes")
    parser.add_argument("--case", action="append", dest="case_ids", help="Case id to run. Repeatable. Defaults to all cases.")
    parser.add_argument("--run-dir", type=Path, default=ROOT / "data" / "benchmarks" / time.strftime("%Y%m%d-%H%M%S"))
    parser.add_argument("--seed", type=int, default=303)
    parser.add_argument("--lito-root", type=Path, default=ROOT)
    parser.add_argument("--lito-repo", type=Path, default=DEFAULT_LITO_REPO)
    parser.add_argument("--lito-download-dir", type=Path, default=ROOT / "artifacts" / "lito")
    parser.add_argument("--lito-output-format", choices=["ply", "spz"], default="ply")
    parser.add_argument("--lito-quality", choices=["standard", "high"], default="standard")
    parser.add_argument("--lito-sampling-steps", type=int, default=12)
    parser.add_argument("--lito-cfg-scale", type=float, default=3.0)
    parser.add_argument("--disable-lito-compile", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--trellis-root", type=Path, default=DEFAULT_TRELLIS_ROOT)
    parser.add_argument("--trellis-engine-dir", type=Path, default=DEFAULT_TRELLIS_ENGINE)
    parser.add_argument("--trellis-output-format", choices=["glb", "obj"], default="glb")
    parser.add_argument("--trellis-quality", choices=["draft", "standard", "high"], default="standard")
    parser.add_argument("--trellis-pipeline-type", choices=["512", "1024", "1024_cascade"], default="512")
    parser.add_argument("--trellis-texture-size", type=int, choices=[512, 1024, 2048], default=512)
    parser.add_argument("--trellis-no-texture", action=argparse.BooleanOptionalAction, default=True)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.lito_root = args.lito_root.expanduser().resolve()
    args.lito_repo = args.lito_repo.expanduser().resolve()
    args.lito_download_dir = args.lito_download_dir.expanduser().resolve()
    args.trellis_root = args.trellis_root.expanduser().resolve()
    args.trellis_engine_dir = args.trellis_engine_dir.expanduser().resolve()
    args.run_dir = args.run_dir.expanduser().resolve()
    args.nodes = args.nodes or ["lito", "trellis"]

    cases = materialize_cases(args.run_dir, args.trellis_engine_dir)
    if args.case_ids:
        requested = set(args.case_ids)
        cases = [case for case in cases if case["case_id"] in requested]
    if not cases:
        raise SystemExit("No benchmark cases selected.")

    results = []
    for case in cases:
        for node in args.nodes:
            print(f"RUN node={node} mode={args.mode} case={case['case_id']}", flush=True)
            results.append(run_case(args, args.run_dir, case, node, args.mode))
            latest = results[-1]
            print(
                "DONE node={node} case={case} ok={ok} seconds={seconds:.2f}".format(
                    node=node,
                    case=case["case_id"],
                    ok=latest.get("ok"),
                    seconds=float(latest.get("elapsed_seconds") or latest.get("process_elapsed_seconds") or 0),
                ),
                flush=True,
            )

    write_report(args.run_dir, cases, results)
    print(json.dumps({"ok": all(item.get("ok") for item in results), "run_dir": str(args.run_dir)}, indent=2))
    if not all(item.get("ok") for item in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
