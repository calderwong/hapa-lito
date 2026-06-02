# Hapa 3D Cross-Node Benchmarks

This harness runs the same image-to-3D work requests through `.hapaLiTo` and
`.hapaTrellis` while preserving each node's truthful native command contract.

The shared request dimensions are:

- same input image
- same seed
- standard quality by default
- card minting enabled
- queue/executor path used in-process

The output formats differ by engine:

- LiTo real engine: `ply` or `spz`
- Trellis real engine: `glb` or `obj`

Run stub parity:

```bash
cd <hapa-lito repo>
python3 benchmarks/hapa3d_benchmark.py --mode stub
```

Run one real cross-node case:

```bash
cd <hapa-lito repo>
python3 benchmarks/hapa3d_benchmark.py --mode real --case alpha-ring
```

Run all real cases:

```bash
cd <hapa-lito repo>
python3 benchmarks/hapa3d_benchmark.py --mode real
```

Outputs land under `data/benchmarks/<timestamp>/`:

- `inputs/`: deterministic PNG test images
- `work/<node>/<case>/`: node-local runtime DB and artifacts
- `logs/<node>/<case>.log`: full model/stdout trace
- `summary.json`: machine-readable benchmark report
- `summary.md`: human-readable report

The default real-mode settings intentionally use bounded but real paths:

- LiTo: `lito-mlx`, 12 sampling steps, `ply`, `HAPA_LITO_DISABLE_TORCH_COMPILE=1`
- Trellis: `trellis-mac`, 512 pipeline, 512 texture size, `--no-texture`, `glb`
