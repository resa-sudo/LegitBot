"""Optional daily aggregate counters; no identity or session event stream."""
import json
import logging
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .storage import atomic_json

EVENTS = frozenset({"bot_started", "check_started", "photo_collection_activated", "photo_received", "photo_rejected",
                    "collection_completed", "demo_result_viewed", "check_cancelled",
                    "session_resumed", "data_deleted"})
_path: Path | None = None


def configure(path: Path | None) -> None:
    global _path
    _path = path
    cleanup()


def cleanup() -> None:
    if _path is None or not _path.exists():
        return
    try:
        payload = json.loads(_path.read_text(encoding="utf-8"))
        oldest = (datetime.now(timezone.utc).date() - timedelta(days=29)).isoformat()
        days = {day: values for day, values in payload["days"].items() if day >= oldest}
        if days != payload["days"]:
            atomic_json(_path, {"version": 1, "days": days})
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        logging.getLogger(__name__).warning("Metrics cleanup failed (%s)", type(error).__name__)


def record(name: str, duration: float | None = None) -> None:
    if name not in EVENTS:
        raise ValueError("Unknown analytics event")
    if _path is None:
        return
    try:
        now = datetime.now(timezone.utc).date()
        payload = {"version": 1, "days": {}}
        if _path.exists():
            payload = json.loads(_path.read_text(encoding="utf-8"))
        days = {day: values for day, values in payload["days"].items()
                if day >= (now - timedelta(days=29)).isoformat()}
        counts = days.setdefault(now.isoformat(), {})
        counts[name] = counts.get(name, 0) + 1
        if name == "collection_completed" and duration is not None:
            counts["collection_duration_seconds_sum"] = round(
                counts.get("collection_duration_seconds_sum", 0) + max(0, duration), 3)
            counts["collection_duration_count"] = counts.get("collection_duration_count", 0) + 1
        _path.parent.mkdir(parents=True, exist_ok=True)
        atomic_json(_path, {"version": 1, "days": days})
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        # Analytics must never prevent collection or leak session information.
        logging.getLogger(__name__).warning("Metrics write failed (%s)", type(error).__name__)


async def started(state) -> None:
    data = await state.get_data()
    if "started_at" not in data:
        await state.update_data(started_at=time.time())
        record("check_started")


async def completed(state) -> None:
    data = await state.get_data()
    if not data.get("completion_counted"):
        await state.update_data(completion_counted=True)
        began = data.get("started_at")
        record("collection_completed", time.time() - began if isinstance(began, (int, float)) else None)


async def result_viewed(state) -> None:
    data = await state.get_data()
    if not data.get("result_counted"):
        await state.update_data(result_counted=True)
        record("demo_result_viewed")


async def activated(state) -> None:
    data = await state.get_data()
    if not data.get("activation_counted"):
        await state.update_data(activation_counted=True)
        record("photo_collection_activated")
