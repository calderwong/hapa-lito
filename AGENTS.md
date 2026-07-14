# .hapaLiTo Agent Context

Follow Hapa Protocol at all times:

1. Integrity
2. Flow
3. Form
4. Decoration

The authoritative behavior is the command contract plus the Python router. API, CLI, and SwiftUI must remain adapters over the same command spine.

Use the stub engine for deterministic tests. Use `lito-mlx` only when the Apple `ml-lito` repo, Pixi environment, checkpoint, and license constraints are explicitly understood.

Do not commit generated assets, local tokens, model checkpoints, SQLite databases, or artifact outputs.

## Completion Commit Protocol

- A source or documentation task is not complete until its intended changes are verified and recorded in a focused commit.
- Before committing, inspect the worktree and staged diff, then stage only the files intended for the task.
- Never commit credentials, runtime databases, logs, generated media, build outputs, private payloads, or workstation-specific absolute paths.
- Use a focused commit message, preserve the repository's configured identity, and never rewrite global Git identity settings.
- A commit does not authorize a push, merge, deployment, or other external action; those require the task's explicit authority.
- If required verification fails, the task is not complete: keep the failure visible and report the blocker.
