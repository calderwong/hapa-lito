from __future__ import annotations

import importlib.util
import platform
import sys
from pathlib import Path
from typing import Dict, Optional


def module_available(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def assess_lito_environment(lito_repo_path: Optional[Path]) -> Dict[str, object]:
    demo_path = lito_repo_path / "demos" / "lito" / "fastapi_lito_demo.py" if lito_repo_path else None
    src_path = lito_repo_path / "src" if lito_repo_path else None
    repo_ready = bool(lito_repo_path and lito_repo_path.exists() and demo_path and demo_path.exists() and src_path and src_path.exists())
    modules = {
        "PIL": module_available("PIL"),
        "torch": module_available("torch"),
        "mlx": module_available("mlx"),
        "rembg": module_available("rembg"),
        "spz": module_available("spz"),
    }
    python_supported = sys.version_info >= (3, 11)
    import_ready = all(modules[name] for name in ["PIL", "torch", "mlx", "rembg", "spz"])
    return {
        "ready": repo_ready and python_supported and import_ready,
        "repo_path": str(lito_repo_path) if lito_repo_path else None,
        "repo_exists": bool(lito_repo_path and lito_repo_path.exists()),
        "demo_exists": bool(demo_path and demo_path.exists()),
        "src_exists": bool(src_path and src_path.exists()),
        "python_supported": python_supported,
        "python_version": platform.python_version(),
        "python_modules": modules,
        "missing": [
            item
            for item, present in {
                "python>=3.11": python_supported,
                "ml-lito repo": repo_ready,
                **modules,
            }.items()
            if not present
        ],
        "platform": {
            "machine": platform.machine(),
            "system": platform.system(),
            "release": platform.release(),
        },
        "model_license": "Apple ML Research Model License - research purposes only",
        "native_output_formats": ["ply", "spz"],
        "conversion_output_formats": ["glb", "obj"],
    }
