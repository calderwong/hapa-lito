from __future__ import annotations

import importlib.util
import os
import shutil
import sys
from pathlib import Path
from typing import Dict, Optional


class LiToMlxAdapter:
    name = "lito-mlx"

    def __init__(self, repo_path: Optional[Path], checkpoint_url: str, download_dir: Path):
        self.repo_path = repo_path
        self.checkpoint_url = checkpoint_url
        self.download_dir = download_dir
        self._demo = None

    def generate(self, payload: Dict[str, object], output_dir: Path) -> Path:
        output_format = str(payload.get("output_format", "ply"))
        if output_format not in {"ply", "spz"}:
            raise ValueError("LiTo MLX natively exports ply/spz; glb/obj require the conversion adapter")
        output_dir.mkdir(parents=True, exist_ok=True)
        demo = self._load_demo()
        self._load_models(demo)

        from PIL import Image

        input_paths = payload.get("input_paths") or []
        if not input_paths:
            raise ValueError("input_paths is required")
        input_path = Path(str(input_paths[0])).expanduser().resolve()
        pil_image = Image.open(input_path)
        if pil_image.mode not in ("RGB", "RGBA"):
            pil_image = pil_image.convert("RGB")

        demo.RESULTS_DIR = str(output_dir / "_lito_work")
        demo.ASSETS_DIR = str(output_dir)
        img_dict = demo.preprocess_image(
            pil_image,
            crop=bool(payload.get("crop", True)),
            remove_bg=bool(payload.get("remove_background", True)),
            keep_optical_axis=bool(payload.get("keep_optical_axis", True)),
            img_resolution=518,
        )
        cond_rgba = img_dict["rgba"]
        quality = str(payload.get("quality", "standard"))
        sampling_steps = int(payload.get("sampling_steps") or (20 if quality == "high" else 12))
        cfg_scale = float(payload.get("cfg_scale") or 3.0)
        compress_spz = output_format == "spz"
        final_update = None
        for update in demo.generate_3d_with_progress(
            sampling_steps=sampling_steps,
            cfg_scale=cfg_scale,
            cond_rgba=cond_rgba,
            compress_spz=compress_spz,
        ):
            if isinstance(update, dict) and update.get("type") == "error":
                raise RuntimeError(str(update.get("message", "LiTo generation failed")))
            if isinstance(update, dict) and update.get("type") == "complete":
                final_update = update
        if not final_update:
            raise RuntimeError("LiTo generation did not produce a completion event")

        source_filename = str(final_update.get("spz_filename" if compress_spz else "ply_filename"))
        generated_path = output_dir / source_filename
        if not generated_path.exists():
            raise FileNotFoundError(str(generated_path))
        canonical = output_dir / f"lito-output.{output_format}"
        if generated_path != canonical:
            shutil.copy2(generated_path, canonical)
        return canonical

    def _load_demo(self):
        if self._demo is not None:
            return self._demo
        if not self.repo_path:
            raise RuntimeError("HAPA_LITO_ML_LITO_PATH must point to the Apple ml-lito repository")
        demo_path = self.repo_path / "demos" / "lito" / "fastapi_lito_demo.py"
        src_path = self.repo_path / "src"
        if not demo_path.exists() or not src_path.exists():
            raise RuntimeError(f"invalid ml-lito repository path: {self.repo_path}")
        sys.path.insert(0, str(src_path))
        sys.path.insert(0, str(self.repo_path))
        trellis_path = self.repo_path / "third_party" / "TRELLIS"
        if trellis_path.exists():
            sys.path.insert(0, str(trellis_path))
        spec = importlib.util.spec_from_file_location("hapa_lito_upstream_demo", demo_path)
        if spec is None or spec.loader is None:
            raise RuntimeError(f"could not load LiTo demo module from {demo_path}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self._demo = module
        return module

    def _load_models(self, demo) -> None:
        if getattr(demo, "model", None) is not None and getattr(demo, "st_model", None) is not None:
            return
        if os.environ.get("HAPA_LITO_DISABLE_TORCH_COMPILE") == "1":
            original_compile = getattr(demo.torch, "compile", None)
            if original_compile is not None:
                demo.torch.compile = lambda module, *args, **kwargs: module
            try:
                demo.load_models(checkpoint_url=self.checkpoint_url, download_dir_root=str(self.download_dir))
            finally:
                if original_compile is not None:
                    demo.torch.compile = original_compile
            return
        demo.load_models(checkpoint_url=self.checkpoint_url, download_dir_root=str(self.download_dir))
