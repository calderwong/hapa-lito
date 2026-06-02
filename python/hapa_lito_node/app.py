from __future__ import annotations

import json
import os
import sys
from contextlib import asynccontextmanager
from typing import Dict

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse

from .auth import BearerAuth
from .config import Settings, load_settings, write_runtime
from .models import CommandEnvelope
from .persistence import LiToStore
from .router import LiToRouter
from .worker import LiToWorker


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = load_settings()
    write_runtime(settings)
    store = LiToStore(settings.db_path)
    router = LiToRouter(settings, store)
    worker = LiToWorker(settings, store)
    worker.start()
    app.state.settings = settings
    app.state.store = store
    app.state.router = router
    app.state.worker = worker
    try:
        yield
    finally:
        worker.stop()
        store.close()


app = FastAPI(title="hapa-lito", version="0.1.0", lifespan=lifespan)


def settings_dep() -> Settings:
    return app.state.settings


def router_dep() -> LiToRouter:
    return app.state.router


async def auth_dep(request: Request, settings: Settings = Depends(settings_dep)) -> None:
    await BearerAuth(settings)(request)


def _is_loopback_request(request: Request) -> bool:
    client_host = request.client.host if request.client else ""
    return client_host in {"127.0.0.1", "::1", "localhost"}


@app.get("/", response_class=HTMLResponse)
def index(settings: Settings = Depends(settings_dep)) -> HTMLResponse:
    bootstrap = {
        "service": "hapa-lito",
        "node": ".hapaLiTo",
        "baseUrl": f"http://{settings.host}:{settings.port}",
        "engine": settings.engine,
        "artifactRoot": str(settings.artifact_root),
    }
    html = (
        "<!doctype html><meta charset='utf-8'><title>.hapaLiTo</title>"
        "<body style='background:#020617;color:#dbeafe;font-family:ui-monospace,Menlo,monospace'>"
        "<h1>.hapaLiTo</h1><pre>"
        + json.dumps(bootstrap, indent=2)
        + "</pre></body>"
    )
    return HTMLResponse(html, headers={"Cache-Control": "no-store"})


@app.get("/health")
def health(settings: Settings = Depends(settings_dep)) -> Dict[str, object]:
    return {
        "ok": True,
        "service": "hapa-lito",
        "node": ".hapaLiTo",
        "api_version": "1.0",
        "runtime": {"python_version": sys.version.split()[0], "pid": os.getpid()},
        "auth": {"bearer_required": True, "local_session": "/local/session"},
        "base_url": f"http://{settings.host}:{settings.port}",
    }


@app.get("/local/session")
def local_session(request: Request, settings: Settings = Depends(settings_dep)) -> Dict[str, object]:
    if not _is_loopback_request(request):
        raise HTTPException(status_code=403, detail="local session is loopback-only")
    return {
        "ok": True,
        "service": "hapa-lito",
        "node": ".hapaLiTo",
        "api_version": "1.0",
        "base_url": f"http://{settings.host}:{settings.port}",
        "token": settings.token,
        "token_path": str(settings.token_path),
        "artifact_root": str(settings.artifact_root),
    }


@app.get("/capabilities")
def capabilities(_: None = Depends(auth_dep), router: LiToRouter = Depends(router_dep)) -> Dict[str, object]:
    return router.capabilities()


@app.post("/v1/commands")
def commands(envelope: CommandEnvelope, _: None = Depends(auth_dep), router: LiToRouter = Depends(router_dep)) -> Dict[str, object]:
    try:
        return router.dispatch(envelope)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"not found: {exc}") from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/v1/tasks")
def tasks(limit: int = 50, _: None = Depends(auth_dep), router: LiToRouter = Depends(router_dep)) -> Dict[str, object]:
    return {"ok": True, "tasks": [task.model_dump() for task in router.store.list_tasks(limit)]}


@app.get("/v1/tasks/{task_id}")
def task_get(task_id: str, _: None = Depends(auth_dep), router: LiToRouter = Depends(router_dep)) -> Dict[str, object]:
    try:
        return {"ok": True, "task": router.store.get_task(task_id).model_dump()}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"task not found: {task_id}") from exc


@app.get("/v1/assets")
def assets(limit: int = 50, _: None = Depends(auth_dep), router: LiToRouter = Depends(router_dep)) -> Dict[str, object]:
    return {"ok": True, "assets": [asset.model_dump() for asset in router.store.list_assets(limit)]}


@app.get("/v1/assets/{asset_id}")
def asset_get(asset_id: str, _: None = Depends(auth_dep), router: LiToRouter = Depends(router_dep)) -> Dict[str, object]:
    try:
        return {"ok": True, "asset": router.store.get_asset(asset_id).model_dump()}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"asset not found: {asset_id}") from exc


@app.get("/v1/assets/{asset_id}/download")
def asset_download(asset_id: str, _: None = Depends(auth_dep), router: LiToRouter = Depends(router_dep)) -> FileResponse:
    try:
        return FileResponse(router.asset_download_path(asset_id))
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=f"asset not found: {asset_id}") from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/v1/events")
def events(limit: int = 100, _: None = Depends(auth_dep), router: LiToRouter = Depends(router_dep)) -> Dict[str, object]:
    return {"ok": True, "events": [event.model_dump() for event in router.store.list_events(limit)]}


@app.get("/v1/telemetry")
def telemetry(_: None = Depends(auth_dep), router: LiToRouter = Depends(router_dep)) -> Dict[str, object]:
    tasks_recent = router.store.list_tasks(100)
    counts = router.store.counts_by_status(500)
    return {
        "ok": True,
        "service": "hapa-lito",
        "node": ".hapaLiTo",
        "api_version": "1.0",
        "status": "online",
        "worker_running": app.state.worker.running,
        "metrics": {
            "tasks_recent": len(tasks_recent),
            "queue_depth": counts.get("queued", 0),
            "running": counts.get("running", 0),
            "succeeded": counts.get("succeeded", 0),
            "failed": counts.get("failed", 0),
        },
        "recent_tasks": [task.model_dump() for task in tasks_recent[:12]],
    }


@app.get("/v1/docs")
def docs_index(_: None = Depends(auth_dep), router: LiToRouter = Depends(router_dep)) -> Dict[str, object]:
    return {"ok": True, "docs": router.docs_index()}


@app.get("/v1/docs/{name}", response_class=PlainTextResponse)
def docs_read(name: str, _: None = Depends(auth_dep), router: LiToRouter = Depends(router_dep)) -> PlainTextResponse:
    try:
        doc = router.read_doc(name)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"doc not found: {name}") from exc
    return PlainTextResponse(doc["markdown"], headers={"X-Hapa-Doc-Path": doc["path"]})
