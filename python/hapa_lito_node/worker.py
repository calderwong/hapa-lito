from __future__ import annotations

import threading
import time

from .config import Settings
from .executor import LiToExecutor
from .persistence import LiToStore


class LiToWorker:
    def __init__(self, settings: Settings, store: LiToStore):
        self.settings = settings
        self.store = store
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="hapa-lito-worker", daemon=True)
        self.running = False

    def start(self) -> None:
        if self.running:
            return
        self.running = True
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread.is_alive():
            self._thread.join(timeout=5)
        self.running = False

    def _run(self) -> None:
        executor = LiToExecutor(self.settings, self.store)
        while not self._stop.is_set():
            task = self.store.claim_next_task()
            if task is None:
                time.sleep(self.settings.worker_poll_seconds)
                continue
            executor.execute(task)
