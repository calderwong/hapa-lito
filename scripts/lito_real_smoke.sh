#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LITO_REPO="${HAPA_LITO_ML_LITO_PATH:-$HOME/Desktop/ml-lito}"
RUN_ID="$(date +%Y%m%d-%H%M%S)"
export HAPA_LITO_ROOT="$ROOT"
export HAPA_LITO_ENGINE="lito-mlx"
export HAPA_LITO_ML_LITO_PATH="$LITO_REPO"
export HAPA_LITO_DATA_DIR="${HAPA_LITO_DATA_DIR:-$ROOT/data/real-smoke-$RUN_ID}"
export HAPA_LITO_ARTIFACT_ROOT="${HAPA_LITO_ARTIFACT_ROOT:-$ROOT/artifacts/real-smoke-$RUN_ID}"
export HAPA_LITO_DOWNLOAD_DIR="${HAPA_LITO_DOWNLOAD_DIR:-$ROOT/artifacts/lito}"
export PYTHONPATH="$ROOT/python${PYTHONPATH:+:$PYTHONPATH}"

cd "$LITO_REPO"
pixi run python -m hapa_lito_node.cli doctor

pixi run python - <<'PY'
import json
import os
from pathlib import Path
from PIL import Image, ImageDraw

from hapa_lito_node.config import load_settings
from hapa_lito_node.executor import LiToExecutor
from hapa_lito_node.models import CommandEnvelope
from hapa_lito_node.persistence import LiToStore
from hapa_lito_node.router import LiToRouter

root = Path(os.environ["HAPA_LITO_ROOT"])
image_path = root / "data" / "real-smoke-input.png"
image_path.parent.mkdir(parents=True, exist_ok=True)
img = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)
draw.ellipse((106, 86, 406, 386), fill=(30, 220, 255, 255), outline=(255, 0, 180, 255), width=18)
draw.rectangle((214, 250, 298, 420), fill=(255, 210, 0, 255))
img.save(image_path)

settings = load_settings()
store = LiToStore(settings.db_path)
router = LiToRouter(settings, store)
response = router.dispatch(
    CommandEnvelope(
        actor="hapa-lito-real-smoke",
        command="generate.3d_asset",
        payload={
            "input_paths": [str(image_path)],
            "output_format": "ply",
            "quality": "standard",
            "mint_as_card": True,
            "queue": True,
            "engine": "lito-mlx",
            "sampling_steps": int(os.environ.get("HAPA_LITO_SMOKE_STEPS", "12")),
            "cfg_scale": float(os.environ.get("HAPA_LITO_SMOKE_CFG", "3.0")),
            "remove_background": os.environ.get("HAPA_LITO_SMOKE_REMOVE_BG", "true").lower() == "true",
            "crop": os.environ.get("HAPA_LITO_SMOKE_CROP", "true").lower() == "true",
        },
    )
)
task_id = response["task"]["task_id"]
task = store.claim_next_task()
if task is None or task.task_id != task_id:
    raise RuntimeError(f"claimed unexpected task: expected={task_id} actual={getattr(task, 'task_id', None)}")
final = LiToExecutor(settings, store).execute(task)
print(json.dumps(final.model_dump(), indent=2, sort_keys=True))
if final.status != "succeeded":
    raise RuntimeError(final.error or "LiTo real smoke failed without an error string")
asset_path = Path(str(final.result["asset_path"]))
if not asset_path.exists():
    raise FileNotFoundError(asset_path)
print(f"real_smoke_asset={asset_path}")
PY
