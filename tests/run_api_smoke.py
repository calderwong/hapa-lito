from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path


def _smoke_port() -> int:
    if "HAPA_LITO_SMOKE_PORT" in os.environ:
        return int(os.environ["HAPA_LITO_SMOKE_PORT"])
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    port = _smoke_port()
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        env = os.environ.copy()
        env["PYTHONPATH"] = str(root / "python") + os.pathsep + env.get("PYTHONPATH", "")
        env["HAPA_LITO_ROOT"] = str(root)
        env["HAPA_LITO_PORT"] = str(port)
        env["HAPA_LITO_ENGINE"] = "stub"
        env["HAPA_LITO_DATA_DIR"] = str(tmp_path / "data")
        env["HAPA_LITO_ARTIFACT_ROOT"] = str(tmp_path / "artifacts")
        env["HAPA_LITO_TOKEN_PATH"] = str(tmp_path / ".node_token")
        image = tmp_path / "input.png"
        image.write_bytes(b"\x89PNG\r\n\x1a\n")
        proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "hapa_lito_node.app:app", "--host", "127.0.0.1", "--port", str(port)],
            cwd=str(root),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        try:
            deadline = time.time() + 30
            while time.time() < deadline:
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1) as response:
                        health = json.loads(response.read().decode("utf-8"))
                        assert health["ok"] is True
                        assert health["service"] == "hapa-lito"
                        assert health["node"] == ".hapaLiTo"
                        assert health["runtime"]["pid"] == proc.pid
                        break
                except Exception:
                    time.sleep(0.5)
            else:
                output = proc.stdout.read() if proc.stdout else ""
                raise RuntimeError(f"server did not start: {output}")
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/local/session", timeout=10) as response:
                session = json.loads(response.read().decode("utf-8"))
            assert session["node"] == ".hapaLiTo"
            token = session["token"]
            assert token == (tmp_path / ".node_token").read_text(encoding="utf-8").strip()
            capabilities_request = urllib.request.Request(
                f"http://127.0.0.1:{port}/capabilities",
                headers={"Authorization": f"Bearer {token}"},
                method="GET",
            )
            with urllib.request.urlopen(capabilities_request, timeout=10) as response:
                capabilities = json.loads(response.read().decode("utf-8"))
            assert capabilities["hapa_protocol"]["ui_cli_api_parity"] is True
            assert capabilities["license"]["commercial_use_cleared"] is False
            command = {
                "api_version": "1.0",
                "command_id": "smoke-command",
                "actor": "smoke",
                "command": "generate.3d_asset",
                "mode": "forge",
                "payload": {"input_paths": [str(image)], "output_format": "ply", "quality": "standard"},
                "provenance": {"surface": "api-smoke"},
                "options": {},
            }
            request = urllib.request.Request(
                f"http://127.0.0.1:{port}/v1/commands",
                data=json.dumps(command).encode("utf-8"),
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(request, timeout=10) as response:
                response_payload = json.loads(response.read().decode("utf-8"))
            task_id = response_payload["tasks"][0]["task_id"]
            deadline = time.time() + 60
            while time.time() < deadline:
                request = urllib.request.Request(
                    f"http://127.0.0.1:{port}/v1/tasks/{task_id}",
                    headers={"Authorization": f"Bearer {token}"},
                    method="GET",
                )
                with urllib.request.urlopen(request, timeout=10) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                status = payload["task"]["status"]
                if status == "succeeded":
                    telemetry_request = urllib.request.Request(
                        f"http://127.0.0.1:{port}/v1/telemetry",
                        headers={"Authorization": f"Bearer {token}"},
                        method="GET",
                    )
                    with urllib.request.urlopen(telemetry_request, timeout=10) as response:
                        telemetry = json.loads(response.read().decode("utf-8"))
                    assert telemetry["node"] == ".hapaLiTo"
                    assert telemetry["metrics"]["succeeded"] >= 1
                    print(json.dumps(payload, indent=2, sort_keys=True))
                    return
                if status == "failed":
                    raise RuntimeError(payload["task"].get("error"))
                time.sleep(0.5)
            raise RuntimeError(f"task timed out: {task_id}")
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__ == "__main__":
    main()
