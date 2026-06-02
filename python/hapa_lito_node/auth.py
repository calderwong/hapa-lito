from __future__ import annotations

from fastapi import HTTPException, Request

from .config import Settings


class BearerAuth:
    def __init__(self, settings: Settings):
        self.settings = settings

    async def __call__(self, request: Request) -> None:
        header = request.headers.get("Authorization", "")
        prefix = "Bearer "
        if not header.startswith(prefix):
            raise HTTPException(status_code=401, detail="missing bearer token")
        token = header[len(prefix) :].strip()
        if token != self.settings.token:
            raise HTTPException(status_code=403, detail="invalid bearer token")
