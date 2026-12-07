"""Runtime boundaries: private chats, bounded work, single process, safe logs."""
import asyncio
import logging
import os
import time
from collections import OrderedDict
from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path
from weakref import WeakValueDictionary

from aiogram import BaseMiddleware
from aiogram.fsm.storage.base import BaseEventIsolation
from aiogram.types import ErrorEvent, Update


class BoundedBuffer(BytesIO):
    def __init__(self, limit: int):
        super().__init__()
        self.limit = limit

    def write(self, content):
        if self.tell() + len(content) > self.limit:
            raise ValueError("Image exceeds size limit")
        return super().write(content)


class RequestGuard(BaseMiddleware):
    """Token bucket per private user, bounded RAM, no persisted identifiers."""
    def __init__(self, burst=8, refill_seconds=1.0, max_users=10000, clock=time.monotonic):
        self.burst = burst
        self.refill_seconds = refill_seconds
        self.max_users = max_users
        self.clock = clock
        self.buckets = OrderedDict()

    async def __call__(self, handler, event: Update, data: dict):
        message = event.message
        if message is None or message.chat.type != "private" or not message.from_user:
            return None
        identity = message.from_user.id
        now = self.clock()
        while self.buckets and next(iter(self.buckets.values()))[1] < now - 3600:
            self.buckets.popitem(last=False)
        tokens, last, warned = self.buckets.pop(identity, (self.burst, now, False))
        tokens = min(self.burst, tokens + max(0, now - last) / self.refill_seconds)
        accepted = tokens >= 1
        if accepted:
            tokens -= 1
        self.buckets[identity] = (tokens, now, not accepted)
        while len(self.buckets) > self.max_users:
            self.buckets.popitem(last=False)
        if not accepted:
            if not warned:
                await message.answer("Слишком много сообщений. Подождите несколько секунд и повторите последнее действие.")
            return None
        return await handler(event, data)


class EventIsolation(BaseEventIsolation):
    """Keep locks only while an event holds/waits for them, not for every user ever."""
    def __init__(self):
        self.locks = WeakValueDictionary()

    @asynccontextmanager
    async def lock(self, key):
        lock = self.locks.setdefault(key, asyncio.Lock())
        async with lock:
            yield

    async def close(self):
        self.locks.clear()


async def safe_error(event: ErrorEvent) -> bool:
    logging.getLogger(__name__).warning("Update failed (%s)", type(event.exception).__name__)
    message = event.update.message
    if message and message.chat.type == "private":
        try:
            await message.answer("Не удалось завершить действие. Попробуйте /resume, чтобы продолжить, или /cancel, чтобы начать заново.")
        except Exception as error:
            logging.getLogger(__name__).warning("Error notice failed (%s)", type(error).__name__)
    return True


class SafeLogFilter(logging.Filter):
    """Do not let third-party HTTP/Telegram logs print URLs, bodies or tokens."""
    def filter(self, record):
        return record.name.startswith("legitbot.") and not record.exc_info


def configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.addFilter(SafeLogFilter())
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)


class ProcessLock:
    """OS releases this lock after a crash. Never rely on stale PID files."""
    def __init__(self, path: Path):
        self.path = path
        self.file = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.file = self.path.open("a+b")
        self.file.seek(0)
        if self.path.stat().st_size == 0:
            self.file.write(b"0")
            self.file.flush()
        self.file.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(self.file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.file.close()
            raise RuntimeError("Another bot process owns the runtime directory") from None
        return self

    def __exit__(self, *_):
        if self.file:
            self.file.close()
