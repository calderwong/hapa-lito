from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional
from uuid import uuid4

import uvicorn

from .config import load_settings
from .engine_status import assess_lito_environment


def _settings():
    return load_settings()


def _base_url(args: argparse.Namespace) -> str:
    if getattr(args, "base_url", None):
        return args.base_url.rstrip("/")
    settings = _settings()
    return f"http://{settings.host}:{settings.port}"


def _token(args: argparse.Namespace) -> str:
    if getattr(args, "token", None):
        return args.token
    settings = _settings()
    return settings.token


def _request(args: argparse.Namespace, method: str, path: str, body: Optional[Dict[str, object]] = None) -> Dict[str, object]:
    data = None
    headers = {"Authorization": f"Bearer {_token(args)}"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(_base_url(args) + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=args.timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"HTTP {exc.code}: {detail}") from exc


def _print_json(payload: Dict[str, object]) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True))


def _envelope(command: str, payload: Dict[str, object], actor: str = "cli:hapa-lito", mode: str = "forge") -> Dict[str, object]:
    return {
        "api_version": "1.0",
        "command_id": str(uuid4()),
        "actor": actor,
        "command": command,
        "mode": mode,
        "payload": payload,
        "provenance": {"surface": "cli"},
        "options": {},
    }


def cmd_serve(args: argparse.Namespace) -> None:
    settings = _settings()
    uvicorn.run("hapa_lito_node.app:app", host=args.host or settings.host, port=args.port or settings.port, reload=False)


def cmd_health(args: argparse.Namespace) -> None:
    with urllib.request.urlopen(_base_url(args) + "/health", timeout=args.timeout) as response:
        _print_json(json.loads(response.read().decode("utf-8")))


def cmd_capabilities(args: argparse.Namespace) -> None:
    _print_json(_request(args, "GET", "/capabilities"))


def cmd_generate(args: argparse.Namespace) -> None:
    payload: Dict[str, object] = {
        "input_paths": args.input_path,
        "output_format": args.output_format,
        "quality": args.quality,
        "queue": True,
        "mint_as_card": not args.no_mint_card,
        "remove_background": not args.no_remove_background,
        "crop": not args.no_crop,
        "keep_optical_axis": not args.no_keep_optical_axis,
        "sampling_steps": args.sampling_steps,
        "cfg_scale": args.cfg_scale,
        "seed": args.seed,
    }
    if args.engine:
        payload["engine"] = args.engine
    response = _request(args, "POST", "/v1/commands", _envelope("generate.3d_asset", payload))
    if args.wait:
        tasks = response.get("tasks") or []
        final_payload: Dict[str, object] = {"ok": True, "tasks": []}
        deadline = time.time() + args.wait_timeout
        for task in tasks:
            task_id = task["task_id"]
            while time.time() < deadline:
                latest = _request(args, "GET", f"/v1/tasks/{task_id}")
                status = latest["task"]["status"]
                if status in {"succeeded", "failed"}:
                    final_payload["tasks"].append(latest["task"])
                    break
                time.sleep(args.poll_interval)
            else:
                raise SystemExit(f"timed out waiting for task {task_id}")
        _print_json(final_payload)
        return
    _print_json(response)


def cmd_tasks(args: argparse.Namespace) -> None:
    _print_json(_request(args, "GET", f"/v1/tasks?limit={args.limit}"))


def cmd_task_get(args: argparse.Namespace) -> None:
    _print_json(_request(args, "GET", f"/v1/tasks/{args.task_id}"))


def cmd_assets(args: argparse.Namespace) -> None:
    _print_json(_request(args, "GET", f"/v1/assets?limit={args.limit}"))


def cmd_asset_download(args: argparse.Namespace) -> None:
    request = urllib.request.Request(
        _base_url(args) + f"/v1/assets/{args.asset_id}/download",
        headers={"Authorization": f"Bearer {_token(args)}"},
        method="GET",
    )
    with urllib.request.urlopen(request, timeout=args.timeout) as response:
        data = response.read()
    output = Path(args.output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(data)
    _print_json({"ok": True, "output": str(output), "bytes": len(data)})


def cmd_doctor(args: argparse.Namespace) -> None:
    settings = _settings()
    lito_status = assess_lito_environment(settings.lito_repo_path)
    ok = settings.engine == "stub" or bool(lito_status.get("ready"))
    _print_json(
        {
            "ok": ok,
            "python": sys.version,
            "project_root": str(settings.project_root),
            "db_path": str(settings.db_path),
            "artifact_root": str(settings.artifact_root),
            "token_path": str(settings.token_path),
            "engine": settings.engine,
            "lito_checkpoint_url": settings.lito_checkpoint_url,
            "lito_engine_status": lito_status,
        }
    )


def cmd_self_test(args: argparse.Namespace) -> None:
    root = Path(__file__).resolve().parents[2]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(root / "python") + os.pathsep + env.get("PYTHONPATH", "")
    commands: List[List[str]] = [
        [sys.executable, str(root / "tests" / "run_baseline.py")],
        [sys.executable, str(root / "tests" / "run_api_smoke.py")],
        [sys.executable, str(root / "tests" / "run_hypercore_bridge.py")],
        ["swift", "build", "--package-path", str(root / "Packages" / "LiToCore")],
        ["swift", "run", "--package-path", str(root / "Packages" / "LiToCore"), "LiToCoreSchemaCheck"],
        ["swift", "build", "--package-path", str(root / "Apps" / "HapaLiToApp")],
    ]
    results = []
    ok = True
    for command in commands:
        started = time.time()
        proc = subprocess.run(command, cwd=str(root), env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        elapsed = time.time() - started
        results.append({"command": command, "returncode": proc.returncode, "elapsed_seconds": elapsed, "output": proc.stdout[-4000:]})
        ok = ok and proc.returncode == 0
    _print_json({"ok": ok, "results": results})
    if not ok:
        raise SystemExit(1)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hapa-lito")
    parser.add_argument("--base-url")
    parser.add_argument("--token")
    parser.add_argument("--timeout", type=float, default=30.0)
    sub = parser.add_subparsers(required=True)

    serve = sub.add_parser("serve")
    serve.add_argument("--host")
    serve.add_argument("--port", type=int)
    serve.set_defaults(func=cmd_serve)

    health = sub.add_parser("health")
    health.set_defaults(func=cmd_health)

    capabilities = sub.add_parser("capabilities")
    capabilities.set_defaults(func=cmd_capabilities)

    generate = sub.add_parser("generate")
    generate.add_argument("--input-path", action="append", required=True, help="Image file or folder. Repeat for batch inputs.")
    generate.add_argument("--output-format", choices=["ply", "spz", "glb", "obj"], default="ply")
    generate.add_argument("--quality", choices=["standard", "high"], default="standard")
    generate.add_argument("--sampling-steps", type=int)
    generate.add_argument("--cfg-scale", type=float)
    generate.add_argument("--seed", type=int)
    generate.add_argument("--engine", choices=["stub", "lito-mlx"])
    generate.add_argument("--no-remove-background", action="store_true")
    generate.add_argument("--no-crop", action="store_true")
    generate.add_argument("--no-keep-optical-axis", action="store_true")
    generate.add_argument("--no-mint-card", action="store_true")
    generate.add_argument("--wait", action="store_true")
    generate.add_argument("--wait-timeout", type=float, default=180.0)
    generate.add_argument("--poll-interval", type=float, default=0.5)
    generate.set_defaults(func=cmd_generate)

    tasks = sub.add_parser("tasks")
    tasks.add_argument("--limit", type=int, default=50)
    tasks.set_defaults(func=cmd_tasks)

    task_get = sub.add_parser("task-get")
    task_get.add_argument("--task-id", required=True)
    task_get.set_defaults(func=cmd_task_get)

    assets = sub.add_parser("assets")
    assets.add_argument("--limit", type=int, default=50)
    assets.set_defaults(func=cmd_assets)

    download = sub.add_parser("asset-download")
    download.add_argument("--asset-id", required=True)
    download.add_argument("--output", required=True)
    download.set_defaults(func=cmd_asset_download)

    doctor = sub.add_parser("doctor")
    doctor.set_defaults(func=cmd_doctor)

    self_test = sub.add_parser("self-test")
    self_test.set_defaults(func=cmd_self_test)
    return parser


def main(argv: Optional[List[str]] = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
