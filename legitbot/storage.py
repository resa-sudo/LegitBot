"""Small single-process FSM store. No photo bytes, history, or database.

Each write atomically replaces one JSON file. Directory access is restricted by
the deployment's account/volume permissions; this is not encrypted storage.
"""
import asyncio
import copy
import hashlib
import json
import logging
import math
import os
import time
from pathlib import Path

from aiogram.fsm.state import State
from aiogram.fsm.storage.base import BaseStorage, StorageKey

logger = logging.getLogger(__name__)


def atomic_json(path: Path, payload: dict) -> None:
    temporary = path.with_suffix(".tmp")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            json.dump(payload, output, ensure_ascii=False, allow_nan=False)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


class JsonStorage(BaseStorage):
    """One bot process only; use EventIsolation for user event ordering."""

    def __init__(self, directory: Path, ttl_seconds: int = 86400, clock=time.time):
        self.directory = Path(directory)
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.ttl_seconds = ttl_seconds
        self.clock = clock
        self.cleanup()

    def _path(self, key: StorageKey) -> Path:
        identity = f"{key.bot_id}:{key.chat_id}:{key.user_id}:{key.thread_id}:{key.business_connection_id}:{key.destiny}"
        digest = hashlib.sha256(identity.encode()).hexdigest()
        return self.directory / f"{digest}.json"

    def _read_path(self, path: Path) -> dict:
        try:
            if path.stat().st_size > 256 * 1024:
                raise ValueError("Oversized session")
            payload = json.loads(path.read_text(encoding="utf-8"))
            if (not isinstance(payload, dict) or payload.get("version") != 1
                    or not isinstance(payload.get("data"), dict)
                    or not isinstance(payload.get("expires_at"), (int, float))
                    or not math.isfinite(payload["expires_at"])
                    or not (payload.get("state") is None or isinstance(payload["state"], str))):
                raise ValueError("Invalid session")
            if payload["expires_at"] <= self.clock():
                path.unlink(missing_ok=True)
                return {}
            return payload
        except FileNotFoundError:
            return {}
        except (ValueError, TypeError, UnicodeError):
            logger.warning("Unreadable session removed")
            path.unlink(missing_ok=True)
            return {}

    def _write(self, path: Path, payload: dict) -> None:
        if not payload.get("state") and not payload.get("data"):
            path.unlink(missing_ok=True)
            return
        payload.update(version=1, expires_at=self.clock() + self.ttl_seconds)
        atomic_json(path, payload)

    async def set_state(self, key: StorageKey, state: str | State | None = None) -> None:
        path = self._path(key)
        payload = self._read_path(path) or {"data": {}}
        payload["state"] = state.state if isinstance(state, State) else state
        self._write(path, payload)

    async def get_state(self, key: StorageKey) -> str | None:
        return self._read_path(self._path(key)).get("state")

    async def set_data(self, key: StorageKey, data: dict) -> None:
        if not isinstance(data, dict):
            raise TypeError("FSM data must be a dict")
        path = self._path(key)
        payload = self._read_path(path) or {"state": None}
        payload["data"] = copy.deepcopy(data)
        self._write(path, payload)

    async def get_data(self, key: StorageKey) -> dict:
        return self._read_path(self._path(key)).get("data", {})

    def cleanup(self) -> None:
        for path in self.directory.glob("*.json"):
            self._read_path(path)
        # A terminated process can leave an interrupted atomic-write temporary.
        for path in self.directory.glob("*.tmp"):
            path.unlink(missing_ok=True)

    async def janitor(self, extra_cleanup=None) -> None:
        while True:
            await asyncio.sleep(60)
            try:
                self.cleanup()
                if extra_cleanup:
                    extra_cleanup()
            except OSError as error:
                logger.warning("Session cleanup failed (%s)", type(error).__name__)

    async def close(self) -> None:
        self.cleanup()
