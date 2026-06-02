from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from hapa_lito_node.config import load_settings
from hapa_lito_node.executor import LiToExecutor
from hapa_lito_node.models import CommandEnvelope, GeneratePayload
from hapa_lito_node.persistence import LiToStore
from hapa_lito_node.router import LiToRouter


def _png(path: Path) -> None:
    path.write_bytes(b"\x89PNG\r\n\x1a\n")


def test_payload_validation() -> None:
    payload = GeneratePayload(input_paths=["/tmp/input.png"], output_format="ply", quality="standard")
    assert payload.input_paths == ["/tmp/input.png"]
    legacy = GeneratePayload.model_validate({"image_path": "/tmp/input.png", "mint_card": True})
    assert legacy.input_paths == ["/tmp/input.png"]
    assert legacy.mint_as_card is True


def test_command_envelope() -> None:
    envelope = CommandEnvelope(command="generate.3d_asset", actor="test", payload={"input_paths": ["/tmp/input.png"]})
    data = envelope.to_command_dict()
    assert data["api_version"] == "1.0"
    assert data["command"] == "generate.3d_asset"
    assert data["kind"] == "generate.3d_asset"
    legacy = CommandEnvelope(api_version="v1", kind="generate.3d_asset", payload={"image_path": "/tmp/input.png"})
    assert legacy.command == "generate.3d_asset"


def test_router_executor_stub_lifecycle() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        image_dir = root / "images"
        image_dir.mkdir()
        image = image_dir / "input.png"
        _png(image)
        os.environ["HAPA_LITO_ROOT"] = str(root)
        os.environ["HAPA_LITO_DATA_DIR"] = str(root / "data")
        os.environ["HAPA_LITO_ARTIFACT_ROOT"] = str(root / "artifacts")
        os.environ["HAPA_LITO_TOKEN_PATH"] = str(root / ".node_token")
        os.environ["HAPA_LITO_ENGINE"] = "stub"
        settings = load_settings()
        store = LiToStore(settings.db_path)
        router = LiToRouter(settings, store)
        command = CommandEnvelope(
            command="generate.3d_asset",
            actor="test",
            payload={
                "input_paths": [str(image_dir)],
                "output_format": "ply",
                "quality": "standard",
                "mint_as_card": True,
            },
            provenance={"surface": "test"},
        )
        response = router.dispatch(command)
        assert response["ok"] is True
        assert len(response["tasks"]) == 1
        task = store.claim_next_task()
        assert task is not None
        final = LiToExecutor(settings, store).execute(task)
        assert final.status == "succeeded", final.error
        assert final.result is not None
        asset = store.get_asset(final.result["asset_id"])
        assert Path(asset.path).exists()
        assert asset.sha256
        card_path = Path(final.result["card_path"])
        assert card_path.exists()
        card = json.loads(card_path.read_text(encoding="utf-8"))
        assert card["hapa"]["node"] == ".hapaLiTo"
        assert card["asset"]["sha256"] == asset.sha256
        assert card["source"]["sha256"]
        store.close()


def main() -> None:
    tests = [test_payload_validation, test_command_envelope, test_router_executor_stub_lifecycle]
    for test in tests:
        test()
        print(f"PASS {test.__name__}")


if __name__ == "__main__":
    main()
