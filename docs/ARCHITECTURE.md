# .hapaLiTo Architecture

`.hapaLiTo` follows the Hapa node spine used by `.hapaTrellis` and `.hapaDrama`:

1. Canonical command contract.
2. Local FastAPI router.
3. SQLite queue and projection store.
4. Worker/executor engine seam.
5. Artifact root for generated assets.
6. Hypercore-ready card minting with provenance.
7. CLI and SwiftUI adapters over the same command spine.

## Engine Boundary

The executor selects an engine adapter:

- `stub`: deterministic local assets for tests and UI work.
- `lito-mlx`: imports Apple `ml-lito` demo functions and runs the MLX/MPS image-to-3D path.

Native LiTo outputs are `PLY` and `SPZ`. `GLB` and `OBJ` are contract-supported conversion targets and should remain marked partial until a validated converter lands.

## Director Track

Tasks report these stages:

- `input.validating`
- `input.staging`
- `image.preprocessing`
- `model.loading`
- `model.warming`
- `lito.sampling`
- `lito.decoding`
- `asset.exporting`
- `asset.validating`
- `card.minting`
- `complete`

## Persistence

SQLite stores queryable local truth for tasks, assets, and events. Artifact files and card JSON are written under the artifact root. If `HAPA_LITO_HYPERCORE_STORAGE_DIR` is configured, `.hapaLiTo` appends each minted card to a per-card Hypercore and indexes it in `card-library`.
