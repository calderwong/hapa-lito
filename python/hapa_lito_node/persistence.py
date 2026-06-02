from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path
from typing import Dict, List, Optional
from uuid import uuid4

from .models import AssetRecord, EventRecord, TaskRecord, utc_now


class LiToStore:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def _init_schema(self) -> None:
        with self._lock:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    command_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    progress REAL NOT NULL,
                    request_json TEXT NOT NULL,
                    result_json TEXT,
                    error TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    started_at TEXT,
                    completed_at TEXT
                );
                CREATE TABLE IF NOT EXISTS assets (
                    asset_id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    path TEXT NOT NULL,
                    format TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    bytes INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    metadata_json TEXT NOT NULL,
                    FOREIGN KEY(task_id) REFERENCES tasks(task_id)
                );
                CREATE TABLE IF NOT EXISTS events (
                    event_id TEXT PRIMARY KEY,
                    task_id TEXT,
                    type TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_tasks_status_created ON tasks(status, created_at);
                CREATE INDEX IF NOT EXISTS idx_assets_task ON assets(task_id);
                CREATE INDEX IF NOT EXISTS idx_events_created ON events(created_at);
                """
            )
            self._conn.commit()

    def create_task(self, command: Dict[str, object]) -> TaskRecord:
        now = utc_now()
        task_id = str(uuid4())
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO tasks (task_id, command_id, status, stage, progress, request_json, created_at, updated_at)
                VALUES (?, ?, 'queued', 'queued', 0.0, ?, ?, ?)
                """,
                (task_id, str(command.get("command_id", "")), json.dumps(command, sort_keys=True), now, now),
            )
            self._conn.commit()
        self.log_event("task.queued", {"task_id": task_id, "command_id": command.get("command_id")}, task_id)
        return self.get_task(task_id)

    def claim_next_task(self) -> Optional[TaskRecord]:
        now = utc_now()
        with self._lock:
            row = self._conn.execute(
                "SELECT task_id FROM tasks WHERE status = 'queued' ORDER BY created_at ASC LIMIT 1"
            ).fetchone()
            if not row:
                return None
            task_id = row["task_id"]
            self._conn.execute(
                """
                UPDATE tasks
                SET status = 'running', stage = 'starting', progress = 0.01, updated_at = ?, started_at = COALESCE(started_at, ?)
                WHERE task_id = ? AND status = 'queued'
                """,
                (now, now, task_id),
            )
            self._conn.commit()
        self.log_event("task.claimed", {"task_id": task_id}, task_id)
        return self.get_task(task_id)

    def update_task(
        self,
        task_id: str,
        status: Optional[str] = None,
        stage: Optional[str] = None,
        progress: Optional[float] = None,
        result: Optional[Dict[str, object]] = None,
        error: Optional[str] = None,
        completed: bool = False,
    ) -> TaskRecord:
        current = self.get_task(task_id)
        now = utc_now()
        result_json = json.dumps(result, sort_keys=True) if result is not None else None
        completed_at = now if completed else current.completed_at
        with self._lock:
            self._conn.execute(
                """
                UPDATE tasks
                SET status = ?, stage = ?, progress = ?, result_json = COALESCE(?, result_json),
                    error = ?, updated_at = ?, completed_at = ?
                WHERE task_id = ?
                """,
                (
                    status if status is not None else current.status,
                    stage if stage is not None else current.stage,
                    progress if progress is not None else current.progress,
                    result_json,
                    error,
                    now,
                    completed_at,
                    task_id,
                ),
            )
            self._conn.commit()
        self.log_event(
            "task.updated",
            {
                "status": status if status is not None else current.status,
                "stage": stage if stage is not None else current.stage,
                "progress": progress if progress is not None else current.progress,
            },
            task_id,
        )
        return self.get_task(task_id)

    def get_task(self, task_id: str) -> TaskRecord:
        with self._lock:
            row = self._conn.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,)).fetchone()
        if not row:
            raise KeyError(task_id)
        return self._task_from_row(row)

    def list_tasks(self, limit: int = 50) -> List[TaskRecord]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM tasks ORDER BY created_at DESC LIMIT ?", (max(1, min(limit, 500)),)
            ).fetchall()
        return [self._task_from_row(row) for row in rows]

    def create_asset(
        self,
        task_id: str,
        kind: str,
        path: str,
        format: str,
        sha256: str,
        bytes_count: int,
        metadata: Dict[str, object],
    ) -> AssetRecord:
        asset_id = str(uuid4())
        now = utc_now()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO assets (asset_id, task_id, kind, path, format, sha256, bytes, created_at, metadata_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (asset_id, task_id, kind, path, format, sha256, bytes_count, now, json.dumps(metadata, sort_keys=True)),
            )
            self._conn.commit()
        self.log_event("asset.created", {"asset_id": asset_id, "kind": kind, "path": path}, task_id)
        return self.get_asset(asset_id)

    def get_asset(self, asset_id: str) -> AssetRecord:
        with self._lock:
            row = self._conn.execute("SELECT * FROM assets WHERE asset_id = ?", (asset_id,)).fetchone()
        if not row:
            raise KeyError(asset_id)
        return self._asset_from_row(row)

    def list_assets(self, limit: int = 50) -> List[AssetRecord]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM assets ORDER BY created_at DESC LIMIT ?", (max(1, min(limit, 500)),)
            ).fetchall()
        return [self._asset_from_row(row) for row in rows]

    def log_event(self, type: str, payload: Dict[str, object], task_id: Optional[str] = None) -> EventRecord:
        event_id = str(uuid4())
        now = utc_now()
        with self._lock:
            self._conn.execute(
                "INSERT INTO events (event_id, task_id, type, payload_json, created_at) VALUES (?, ?, ?, ?, ?)",
                (event_id, task_id, type, json.dumps(payload, sort_keys=True), now),
            )
            self._conn.commit()
        return EventRecord(event_id=event_id, task_id=task_id, type=type, payload=payload, created_at=now)

    def list_events(self, limit: int = 100) -> List[EventRecord]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM events ORDER BY created_at DESC LIMIT ?", (max(1, min(limit, 1000)),)
            ).fetchall()
        return [
            EventRecord(
                event_id=row["event_id"],
                task_id=row["task_id"],
                type=row["type"],
                payload=json.loads(row["payload_json"]),
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def counts_by_status(self, limit: int = 500) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for task in self.list_tasks(limit):
            counts[task.status] = counts.get(task.status, 0) + 1
        return counts

    def _task_from_row(self, row: sqlite3.Row) -> TaskRecord:
        return TaskRecord(
            task_id=row["task_id"],
            command_id=row["command_id"],
            status=row["status"],
            stage=row["stage"],
            progress=float(row["progress"]),
            request=json.loads(row["request_json"]),
            result=json.loads(row["result_json"]) if row["result_json"] else None,
            error=row["error"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            started_at=row["started_at"],
            completed_at=row["completed_at"],
        )

    def _asset_from_row(self, row: sqlite3.Row) -> AssetRecord:
        return AssetRecord(
            asset_id=row["asset_id"],
            task_id=row["task_id"],
            kind=row["kind"],
            path=row["path"],
            format=row["format"],
            sha256=row["sha256"],
            bytes=int(row["bytes"]),
            created_at=row["created_at"],
            metadata=json.loads(row["metadata_json"]),
        )
