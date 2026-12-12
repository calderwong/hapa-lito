# Feature Parity

| Capability | API | CLI | SwiftUI | Data source | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Health/session | `/health`, `/local/session` | `health` | startup client | runtime settings | API smoke | verified |
| Capabilities | `/capabilities` | `capabilities`, `doctor` | status rail | router/settings | baseline/API smoke | verified |
| Generate 3D asset | `/v1/commands` | `generate` | Forge command | command spine/queue | baseline/API smoke | verified with stub |
| Folder batch queue | `/v1/commands` | repeated `--input-path` or folder | Forge drop zone | router expansion | baseline | verified with stub |
| Asset validation | executor | `generate --wait` | Navigate readiness | artifact root | baseline | verified with stub |
| Card minting | executor result | `generate --wait` | Compose card panel | card JSON | baseline | verified with stub |
| LiTo MLX engine | engine adapter | `doctor`, `generate --engine lito-mlx` | engine selector | upstream Apple repo | gated real smoke | partial |
| Native 3D preview | asset route | asset download | Navigate viewer | generated asset | SwiftUI/manual | scaffold |
| Hypercore append | optional bridge | doctor/self-test | Compose mint status | card-library bridge | bridge smoke | partial |
| GLB/OBJ conversion | contract | format option | format picker | converter adapter | asset validation | partial |

## Interface access and test limits

The [CLI](../python/hapa_lito_node/cli.py) runs as `PYTHONPATH=python python3 -m hapa_lito_node.cli`. Use the [API implementation](../python/hapa_lito_node/app.py) to distinguish local session bootstrap from protected requests. Keep the returned credential out of logs. These checks extend the evidence above. Real MLX runs, native viewing and external acknowledgements require separate evidence.

| Capability | API | CLI | UI | Data source | Auth | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Establish a connection | `GET /health`, `GET /local/session` | `health` uses the health route | SwiftUI startup client | Runtime settings | Public health, loopback-only session | Inspect the [smoke test](../tests/run_api_smoke.py) for session acquisition and use on a protected request. | partial |
| Inspect engine support | `GET /capabilities` | `capabilities`, local `doctor` | Status rail and engine selector | Router, settings and installed adapters | Bearer for HTTP, local access for diagnostics | Compare the advertised engine with the local adapter report before queueing work. | partial |
| Submit an image | `POST /v1/commands` | `generate` | Forge | Input image and queue | Bearer and permission to process the input | In an isolated stub test, compare returned task IDs with queue records. Stub success leaves real inference untested. | partial |
| Follow a generation | `GET /v1/tasks`, `GET /v1/tasks/{task_id}` | `tasks`, `task-get`, `generate --wait` | Forge workflow | Task store | Bearer | Look up the original task ID after a timeout. Confirm completion before inspecting artifacts. | partial |
| Inspect output | `GET /v1/assets`, `GET /v1/assets/{asset_id}/download` | `assets`, `asset-download` | Navigate viewer scaffold | Asset records and artifact files | Bearer and authorized output access | Check a fixture asset ID and format against the stored file. Test native rendering separately. | partial |
