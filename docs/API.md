# API

Public local routes:

- `GET /health`
- `GET /local/session`

Bearer-auth routes:

- `GET /capabilities`
- `POST /v1/commands`
- `GET /v1/tasks`
- `GET /v1/tasks/{task_id}`
- `GET /v1/assets`
- `GET /v1/assets/{asset_id}`
- `GET /v1/assets/{asset_id}/download`
- `GET /v1/events`
- `GET /v1/telemetry`
- `GET /v1/docs`
- `GET /v1/docs/{name}`

Example:

```bash
curl -s http://127.0.0.1:8759/local/session
```

Use the returned token:

```bash
curl -s http://127.0.0.1:8759/v1/commands \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"api_version":"1.0","command":"generate.3d_asset","payload":{"input_paths":["/tmp/input.png"],"output_format":"ply","quality":"standard","mint_as_card":true,"queue":true}}'
```
