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
