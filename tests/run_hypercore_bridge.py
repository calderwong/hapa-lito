from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from hapa_lito_node.config import load_settings
from hapa_lito_node.executor import LiToExecutor
from hapa_lito_node.models import CommandEnvelope
from hapa_lito_node.persistence import LiToStore
from hapa_lito_node.router import LiToRouter


def _png(path: Path) -> None:
    path.write_bytes(b"\x89PNG\r\n\x1a\n")


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        image = root / "input.png"
        _png(image)
        os.environ["HAPA_LITO_ROOT"] = str(ROOT)
        os.environ["HAPA_LITO_DATA_DIR"] = str(root / "data")
        os.environ["HAPA_LITO_ARTIFACT_ROOT"] = str(root / "artifacts")
        os.environ["HAPA_LITO_TOKEN_PATH"] = str(root / ".node_token")
        os.environ["HAPA_LITO_ENGINE"] = "stub"
        os.environ["HAPA_LITO_HYPERCORE_STORAGE_DIR"] = str(root / "hypercore")
        os.environ["HAPA_LITO_NODE_MODULES_DIR"] = str(
            Path(os.environ.get("HAPA_DEV_PROTO_NODE_MODULES_DIR", Path.home() / "Desktop" / "hapa-dev-proto" / "node_modules"))
        )
        settings = load_settings()
        store = LiToStore(settings.db_path)
        router = LiToRouter(settings, store)
        command = CommandEnvelope(
            command="generate.3d_asset",
            actor="bridge-test",
            payload={"input_paths": [str(image)], "output_format": "ply", "mint_as_card": True},
            provenance={"surface": "hypercore-bridge-test"},
        )
        response = router.dispatch(command)
        task = store.claim_next_task()
        assert task is not None
        final = LiToExecutor(settings, store).execute(task)
        assert final.status == "succeeded", final.error
        assert final.result is not None
        hypercore = final.result["hypercore"]
        assert hypercore["status"] == "appended", hypercore
        assert hypercore["card_library_length"] >= 1
        assert (root / "hypercore" / "card-library").exists()
        store.close()
        print("PASS hypercore_bridge_appends_card")


if __name__ == "__main__":
    main()
