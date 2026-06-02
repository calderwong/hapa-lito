from __future__ import annotations

import json
import struct
from pathlib import Path
from typing import Dict


class StubLiToAdapter:
    name = "stub"

    def generate(self, payload: Dict[str, object], output_dir: Path) -> Path:
        output_dir.mkdir(parents=True, exist_ok=True)
        output_format = str(payload.get("output_format", "ply"))
        if output_format == "ply":
            return self._write_ply(output_dir / "lito-stub.ply")
        if output_format == "spz":
            return self._write_spz(output_dir / "lito-stub.spz")
        if output_format == "glb":
            return self._write_glb(output_dir / "lito-stub.glb")
        if output_format == "obj":
            return self._write_obj(output_dir / "lito-stub.obj")
        raise ValueError(f"unsupported stub output format: {output_format}")

    def _write_ply(self, path: Path) -> Path:
        path.write_text(
            "\n".join(
                [
                    "ply",
                    "format ascii 1.0",
                    "comment Hapa LiTo deterministic stub asset",
                    "element vertex 4",
                    "property float x",
                    "property float y",
                    "property float z",
                    "property uchar red",
                    "property uchar green",
                    "property uchar blue",
                    "element face 2",
                    "property list uchar int vertex_indices",
                    "end_header",
                    "-0.5 -0.5 0.0 0 220 255",
                    "0.5 -0.5 0.0 255 0 180",
                    "0.5 0.5 0.0 255 210 0",
                    "-0.5 0.5 0.0 0 255 140",
                    "3 0 1 2",
                    "3 0 2 3",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        return path

    def _write_spz(self, path: Path) -> Path:
        path.write_bytes(b"SPZSTUB\0hapa-lito deterministic fixture\n")
        return path

    def _write_obj(self, path: Path) -> Path:
        path.write_text(
            "\n".join(
                [
                    "# Hapa LiTo deterministic stub asset",
                    "v -0.5 -0.5 0.0",
                    "v 0.5 -0.5 0.0",
                    "v 0.5 0.5 0.0",
                    "v -0.5 0.5 0.0",
                    "f 1 2 3",
                    "f 1 3 4",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        return path

    def _write_glb(self, path: Path) -> Path:
        gltf = {
            "asset": {"version": "2.0", "generator": "hapa-lito-stub"},
            "scene": 0,
            "scenes": [{"nodes": []}],
        }
        json_chunk = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
        padding = (4 - len(json_chunk) % 4) % 4
        json_chunk += b" " * padding
        length = 12 + 8 + len(json_chunk)
        with path.open("wb") as handle:
            handle.write(b"glTF")
            handle.write(struct.pack("<I", 2))
            handle.write(struct.pack("<I", length))
            handle.write(struct.pack("<I", len(json_chunk)))
            handle.write(b"JSON")
            handle.write(json_chunk)
        return path
