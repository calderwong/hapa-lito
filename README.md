# .hapaLiTo

<!-- HAPA_ECOSYSTEM_CONTEXT_START -->
## Hapa ecosystem context

Unless this repository explicitly declares a narrower, evidence-backed maturity for a particular capability, treat its Hapa-facing work as **First Pass / Prototype Stage**. Interfaces and workflows may change. There is no general promise of stability, compatibility, uptime, production support, or fitness for a particular use. A label such as **Core** describes current ecosystem importance, not production readiness; a declared release, verified state, MVP, scaffold, or archive status applies only to the named surface and supporting evidence.

Use Hapa as an artist kit. Apps and nodes are work surfaces or specialized paints; Cards and Decks are reusable swatches, recipes, constraints, and remembered techniques; agents are paintbrushes that apply and combine them; Hapa protocols keep the canvas attributable, bounded, and reversible. Start from the closest existing app, Card, agent pattern, or protocol as a **jump-off point**, adapt that pre-existing wisdom to the new problem, verify the result, and preserve source ownership, custody, licenses, attribution, and lineage.

Calder welcomes **for-profit and nonprofit teams and organizations** to suggest a clearly attributed ecosystem presence, service integration, public-interest pilot, connector, Card/Deck, agent route, or future decentralized-commerce experiment. This is an open invitation to explore, not a promise of partnership, acceptance, compatibility, decentralization, funding, commerce capability, or commercial outcome. Canonical guidance: `$HAPA_FRONT_DOOR_ROOT/docs/ECOSYSTEM_STAGE_AND_PARTICIPATION.md` ([public copy](https://github.com/calderwong/hapa/blob/main/docs/ECOSYSTEM_STAGE_AND_PARTICIPATION.md)).
<!-- HAPA_ECOSYSTEM_CONTEXT_END -->

[Interface coverage and verification](docs/FEATURE_PARITY.md)

`.hapaLiTo` is a Hapa Protocol node for Apple LiTo image-to-3D generation. It accepts a single image or a folder of images, queues generation work, exports validated 3D assets, and mints provenance-rich Hypercore-ready Cards.

Status: scaffold with verified queue, API/CLI command parity, stub asset generation, card manifests, and a LiTo MLX adapter seam. The real LiTo engine is gated by the upstream Apple `ml-lito` environment and model license.

## Ownership and upstream attribution

| Role | Source | What it owns |
| --- | --- | --- |
| Hapa LiTo node | This repository | Hapa auth, queue, persistence, Cards, telemetry, UI/API/CLI, desktop shells, stub engine, and LiTo adapter. |
| Upstream Apple LiTo | [apple/ml-lito](https://github.com/apple/ml-lito) | LiTo research, model/checkpoints, demo code, native outputs, setup, and upstream performance/quality claims. |

**Hapa relationship: Integrated.** Hapa does not claim authorship of Apple LiTo. The Hapa-owned contribution is the surrounding node contract and ecosystem integration; the real engine remains governed by Apple’s repository and model license.

## Hapa Ecosystem Context

<p>
  <img src="docs/assets/hapa-ecosystem-context/overview.jpg" alt="Hapa ecosystem context visual showing modular nodes, human and AI-agent interfaces, Hapa Cards, avatar-agents, Second Brain, and wiki enrichment loop" width="100%">
</p>

Hapa is built as a constellation of modular nodes. Each node owns a focused capability, but participates in a shared protocol for provenance, handoff, cards, memory, and operations.

Every node is designed for both human operators and AI agents. The target contract is three surfaces: a UI for direct human review/control, an API for node-to-node and agent calls, and a CLI for scripted runs, audits, and handoffs. Individual repos may be at different maturity levels, but the public contract is that humans and agents can inspect, operate, and verify the node.

Hapa nodes power AI agents and avatar-agents that build new nodes and enhance existing ones. As work moves through the ecosystem, it is mined for utility, wisdom, and repeatable logic, then distilled into Hapa Cards: portable packets of skills, context, memories, and operational patterns.

Humans and AIs use Hapa Cards to discuss, ideate, prototype, and deploy increasingly complex workflows through a playable, card-collecting mechanic. Collaboration history, skills, work artifacts, and canonical decisions are stored in [hapa-second-brain](https://github.com/calderwong/hapa-second-brain), enriched into [Hapa Worldbuilding Wiki](https://github.com/calderwong/hapa-worldbuilding-wiki) entries, and converted back into cards. Avatar-agents can also be combined or specialized into purpose-built identities with their own storage, lore, canon, card decks, skills, and protocols.

## Hapa Invariants

- Integrity > Flow > Form > Decoration.
- One canonical command spine feeds API, CLI, and SwiftUI.
- Hypercore/P2P is network truth; SQLite is local query truth.
- UI state must reflect real task, asset, license, and engine status.
- Generated artifacts stay outside Git.

## Quick Start

```bash
cd <hapa-lito repo>
./scripts/bootstrap_python.sh
PYTHON_BIN=.venv/bin/python ./scripts/smoke_bounded.sh
```

Run the node:

```bash
PYTHONPATH=python python3 -m hapa_lito_node.cli serve --port 8759
```

Submit a stub generation:

```bash
PYTHONPATH=python python3 -m hapa_lito_node.cli generate \
  --input-path /path/to/image.png \
  --output-format ply \
  --quality standard \
  --wait
```

## Command Contract

```json
{
  "api_version": "1.0",
  "command": "generate.3d_asset",
  "payload": {
    "input_paths": ["string"],
    "output_format": "glb",
    "quality": "standard",
    "mint_as_card": true,
    "queue": true
  }
}
```

Compatibility note: `.hapaLiTo` also accepts existing Hapa `v1/kind` envelopes so `.hapaTrellis`, `.hapaDrama`, and older node clients can call it without schema drift.

## Native Outputs

Apple LiTo's macOS demo path natively produces Gaussian-splat-style `PLY` and optional `SPZ` assets. `.hapaLiTo` treats those as first-class LiTo outputs. `GLB` and `OBJ` are contract-supported but require a conversion adapter before they should be marked production-verified.

## LiTo Engine

Set these when the upstream Apple repo is installed:

```bash
export HAPA_LITO_ENGINE=lito-mlx
export HAPA_LITO_ML_LITO_PATH=/path/to/ml-lito
export HAPA_LITO_CHECKPOINT_URL=https://ml-site.cdn-apple.com/models/lito/lito_dit_rgba.ckpt
```

Then run:

```bash
PYTHONPATH=python python3 -m hapa_lito_node.cli doctor
```

The adapter imports the upstream `demos/lito/fastapi_lito_demo.py` functions directly and keeps Hapa's loopback auth, queue, provenance, and telemetry around the model.

For the full Apple Pixi runtime:

```bash
cd "$HAPA_LITO_ML_LITO_PATH"
pixi install
pixi run python -m pip install "git+https://github.com/nianticlabs/spz.git"
DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer \
  MACOSX_DEPLOYMENT_TARGET=11.0 CC=clang CXX=clang++ \
  pixi run python -m pip install --no-build-isolation "git+https://github.com/facebookresearch/pytorch3d.git@stable"
```

Launch the real LiTo-backed node:

```bash
scripts/launch_hapa_lito_lito.sh
```

Run a bounded real-engine smoke:

```bash
scripts/lito_real_smoke.sh
```

The smoke defaults to 12 sampling steps, matching the node's `standard` quality
path. You can override it with `HAPA_LITO_SMOKE_STEPS`.

For local verification where first-run compilation is the bottleneck, add
`HAPA_LITO_DISABLE_TORCH_COMPILE=1`. The production launcher leaves the Apple
demo's default compile path enabled.

The first real run downloads Apple checkpoints: about 7.0 GiB for `lito_dit_rgba.ckpt` and about 1.1 GiB for `lito_new.ckpt`.

## Xcode

Generate and build the Xcode project:

```bash
cd <hapa-lito repo>
xcodegen generate
DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer \
  xcodebuild -project HapaLiTo.xcodeproj -scheme HapaLiToApp -configuration Debug -destination 'platform=macOS' CODE_SIGNING_ALLOWED=NO build
```

Desktop launcher:

```bash
scripts/launch_hapa_lito_desktop.sh
```

This starts or reuses the real LiTo backend on `127.0.0.1:8759`, builds the
SwiftUI app into local `DerivedData/` if needed, and opens `HapaLiTo.app`. When
the backend is not already running, the launcher opens a Terminal-backed server
session so macOS privacy controls allow access to the Desktop node checkout,
the configured LiTo repo and the local model cache.
Double-click launchers are installed at:

```text
$HOME/Desktop/Launch Hapa LiTo.command
$HOME/Desktop/Launch Hapa LiTo.app
```

## Cross-Node Benchmarks

Shared `.hapaLiTo` / `.hapaTrellis` benchmark cases live in:

```text
<hapa-lito repo>/benchmarks
```

Run stub parity:

```bash
python3 benchmarks/hapa3d_benchmark.py --mode stub
```

Run one real cross-node case:

```bash
python3 benchmarks/hapa3d_benchmark.py --mode real --case alpha-ring
```

Run the known Trellis shoe reference through both nodes:

```bash
python3 benchmarks/hapa3d_benchmark.py --mode real --case shoe-reference
```

## Related Hapa nodes

- [Hapa Avatar Node](https://github.com/calderwong/hapa-avatar-node) — Avatar/phamiliar lineage node that can use LiTo image-to-3D assets.
- [Hapa Anvil Node](https://github.com/calderwong/hapa-anvil-node) — Card forge/evaluation node for minted 3D asset cards and provenance manifests.
- [Hapa MLX Station](https://github.com/calderwong/hapa-mlx-station) — Apple Silicon media station adjacent to LiTo model/runtime work.
- [Hapa Space](https://github.com/calderwong/hapa-space) — Unity runtime where generated 3D assets can become fleet or interior objects.
- [Hapa Telemetry Node](https://github.com/calderwong/hapa-telemetry-node) — Discovery and runtime status surface for this local service.
- [Overwatch](https://github.com/calderwong/overwatch) — Operations tracker for model-license gates, smoke tests, and generated-asset review.

## License Truth

Apple's LiTo model license is research-only. `.hapaLiTo` exposes this in `/capabilities`, generated card provenance, and docs. Do not represent LiTo model outputs as commercially cleared unless the model license changes or a separate licensed model is configured.

## Hypercore Card Minting

By default the node writes a card manifest into each run directory. To append cards into a Hypercore storage root, set:

```bash
export HAPA_LITO_HYPERCORE_STORAGE_DIR=/path/to/hapa/hypercore/storage
export HAPA_LITO_NODE_MODULES_DIR=/path/to/hapa-dev-proto/node_modules
```

When configured, `.hapaLiTo` creates one card core and appends a `card-index` record into `card-library`.

<!-- HAPA_NODE_ATLAS_DEMO:START -->
## See It In Action

<a href="https://calderwong.github.io/hapa-node-atlas/">
  <img src="https://calderwong.github.io/hapa-node-atlas/assets/atalas-hero-loop-poster.jpg" alt="Hapa Node Atlas live demo" width="360">
</a>

[Open the Hapa Node Atlas demo](https://calderwong.github.io/hapa-node-atlas/)
<!-- HAPA_NODE_ATLAS_DEMO:END -->

## License

[MIT](LICENSE): free to use, change and sell. The notice stays with it. Who made it, what is in it from others and what is not given: [NOTICE.md](NOTICE.md). Why this license: [Licenses and credit](https://github.com/calderwong/hapa/blob/main/docs/LICENSING.md).
