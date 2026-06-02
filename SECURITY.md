# Security

`.hapaLiTo` is a local Hapa node.

- Bind to `127.0.0.1` by default.
- `/health` and `/local/session` are the only unauthenticated local bootstrap routes.
- `/local/session` is loopback-only.
- `/capabilities` and `/v1/*` require bearer auth.
- Asset downloads are restricted to the configured artifact root.
- Tokens are stored in `.node_token` with best-effort `0600` permissions.
