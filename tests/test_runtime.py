"""Offline runtime regression tests: real FSM storage, no network or credentials."""
import asyncio
import gc
import json
import logging
import os
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, patch

from aiogram import Bot
from aiogram.fsm.storage.base import StorageKey
from aiogram.types import Chat, ErrorEvent, Message, Update, User

from legitbot import analytics
from legitbot.__main__ import configuration, create_dispatcher
from legitbot.af1_flow import AF1
from legitbot.flow import Check
from legitbot.runtime import BoundedBuffer, EventIsolation, ProcessLock, RequestGuard, SafeLogFilter, safe_error
from legitbot.storage import JsonStorage


class StorageTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name) / "sessions"
        self.now = 100.0
        self.storage = JsonStorage(self.directory, ttl_seconds=60, clock=lambda: self.now)
        self.key = StorageKey(bot_id=10, chat_id=20, user_id=20)

    async def test_restart_round_trip_and_user_isolation(self):
        await self.storage.set_state(self.key, AF1.photos)
        await self.storage.set_data(self.key, {"photo_index": 4, "photos": {"TOP_VIEW": {"file_id": "demo"}}})
        restarted = JsonStorage(self.directory, ttl_seconds=60, clock=lambda: self.now)
        self.assertEqual(await restarted.get_state(self.key), AF1.photos.state)
        self.assertEqual((await restarted.get_data(self.key))["photo_index"], 4)
        other = StorageKey(bot_id=10, chat_id=21, user_id=21)
        self.assertEqual(await restarted.get_data(other), {})
        path = next(self.directory.glob("*.json"))
        self.assertEqual(len(path.stem), 64)
        self.assertNotIn("chat_id", path.read_text())

    async def test_expiry_on_access_and_janitor_cleanup(self):
        await self.storage.set_state(self.key, AF1.photos)
        self.now = 161
        self.assertIsNone(await self.storage.get_state(self.key))
        self.assertFalse(list(self.directory.glob("*.json")))
        await self.storage.set_state(self.key, AF1.photos)
        self.now = 222
        self.storage.cleanup()
        self.assertFalse(list(self.directory.glob("*.json")))

    async def test_clear_removes_file_and_copy_is_not_mutable_alias(self):
        await self.storage.set_state(self.key, AF1.photos)
        await self.storage.set_data(self.key, {"photos": {"x": 1}})
        value = await self.storage.get_data(self.key)
        value["photos"]["x"] = 2
        self.assertEqual((await self.storage.get_data(self.key))["photos"]["x"], 1)
        await self.storage.set_state(self.key, None)
        await self.storage.set_data(self.key, {})
        self.assertFalse(list(self.directory.glob("*.json")))

    async def test_interrupted_replace_preserves_previous_snapshot(self):
        await self.storage.set_state(self.key, AF1.photos)
        await self.storage.set_data(self.key, {"photo_index": 2})
        with patch("legitbot.storage.os.replace", side_effect=OSError("secret path")):
            with self.assertRaises(OSError):
                await self.storage.set_data(self.key, {"photo_index": 3})
        self.assertEqual((await self.storage.get_data(self.key))["photo_index"], 2)
        self.assertFalse(list(self.directory.glob("*.tmp")))

    async def test_corrupt_json_and_nonfinite_expiry_removed_without_content_logging(self):
        for content in ('{secret-private-data', json.dumps({"version": 1, "state": None, "data": {}, "expires_at": float("nan")})):
            self.storage._path(self.key).write_text(content)
            with self.assertLogs("legitbot.storage", level="WARNING") as logs:
                self.assertEqual(await self.storage.get_data(self.key), {})
            self.assertNotIn("secret-private-data", str(logs.output))


class RuntimeTests(unittest.IsolatedAsyncioTestCase):
    async def test_isolation_serializes_same_key_and_releases_idle_locks(self):
        isolation = EventIsolation()
        order = []
        async def action(number):
            async with isolation.lock("same"):
                order.append((number, "start"))
                await asyncio.sleep(0)
                order.append((number, "end"))
        await asyncio.gather(action(1), action(2))
        self.assertEqual(order, [(1, "start"), (1, "end"), (2, "start"), (2, "end")])
        gc.collect()
        self.assertEqual(len(isolation.locks), 0)

    async def test_guard_private_boundary_refill_and_warning_once(self):
        now = [0.0]
        guard = RequestGuard(burst=1, clock=lambda: now[0])
        handler = AsyncMock()
        message = Message(message_id=1, date=datetime.now(timezone.utc),
                          chat=Chat(id=1, type="private"), from_user=User(id=1, is_bot=False, first_name="Test"))
        update = Update(update_id=1, message=message)
        with patch.object(Message, "answer", new_callable=AsyncMock) as answer:
            await guard(handler, update, {})
            await guard(handler, update, {})
            await guard(handler, update, {})
            self.assertEqual(handler.await_count, 1)
            answer.assert_awaited_once()
            now[0] = 2
            await guard(handler, update, {})
            self.assertEqual(handler.await_count, 2)
            group = message.model_copy(update={"chat": Chat(id=-1, type="group")})
            await guard(handler, Update(update_id=2, message=group), {})
            self.assertEqual(handler.await_count, 2)

    async def test_unhandled_error_never_logs_error_body(self):
        event = ErrorEvent(update=Update(update_id=1), exception=ValueError("secret-key-and-photo"))
        with self.assertLogs("legitbot.runtime", level="WARNING") as logs:
            self.assertTrue(await safe_error(event))
        self.assertNotIn("secret-key", str(logs.output))
        self.assertIn("ValueError", str(logs.output))

    def test_bounded_buffer_stops_oversized_download_before_allocation(self):
        with BoundedBuffer(4) as buffer:
            buffer.write(b"123")
            with self.assertRaises(ValueError):
                buffer.write(b"45")
            self.assertEqual(buffer.getvalue(), b"123")

    def test_process_lock_rejects_second_owner(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bot.lock"
            with ProcessLock(path):
                with self.assertRaises(RuntimeError):
                    with ProcessLock(path):
                        pass
            with ProcessLock(path):
                pass

    def test_configuration_rejects_invalid_values_without_echoing_them(self):
        base = {"TELEGRAM_BOT_TOKEN": "offline-placeholder", "PHOTO_VALIDATION_PROVIDER": "local"}
        cases = ({"SESSION_TTL_HOURS": "0"}, {"SESSION_TTL_HOURS": "169"},
                 {"SESSION_TTL_HOURS": "bad"}, {"ENABLE_ANALYTICS": "maybe"},
                 {"PHOTO_VALIDATION_PROVIDER": "secret-invalid-provider"},
                 {"PHOTO_VALIDATION_PROVIDER": "openai", "OPENAI_API_KEY": ""})
        for case in cases:
            with self.subTest(case=case), patch.dict(os.environ, {**base, **case}, clear=True):
                with self.assertRaises(ValueError) as raised:
                    configuration()
                self.assertNotIn("secret-invalid-provider", str(raised.exception))
        with patch.dict(os.environ, base, clear=True):
            self.assertEqual(configuration()[2:], (86400, True))

    def test_log_filter_rejects_http_urls_and_tracebacks(self):
        filter_ = SafeLogFilter()
        self.assertFalse(filter_.filter(logging.LogRecord("httpx", 20, "", 1, "secret-url", (), None)))
        self.assertFalse(filter_.filter(logging.LogRecord("legitbot.test", 40, "", 1, "error", (), (ValueError, ValueError(), None))))
        self.assertTrue(filter_.filter(logging.LogRecord("legitbot.test", 30, "", 1, "TypeError", (), None)))

    def test_metrics_cleanup_removes_old_days_without_new_events(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "metrics.json"
            today = datetime.now(timezone.utc).date().isoformat()
            path.write_text(json.dumps({"version": 1, "days": {"2000-01-01": {"bot_started": 5}, today: {"bot_started": 1}}}))
            analytics.configure(path)
            self.addCleanup(analytics.configure, None)
            self.assertEqual(json.loads(path.read_text())["days"], {today: {"bot_started": 1}})

    def test_corrupt_metrics_never_stop_the_user_flow(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "metrics.json"
            path.write_text('{"days": []}')
            with self.assertLogs("legitbot.analytics", level="WARNING"):
                analytics.configure(path)
                analytics.record("bot_started")
            analytics.configure(None)


class CommandTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.bot = Bot("123456:offline-placeholder")
        self.dp = create_dispatcher(JsonStorage(self.directory))
        patcher = patch.object(Message, "answer", new_callable=AsyncMock)
        self.answer = patcher.start()
        self.addCleanup(patcher.stop)
        self.sequence = 0

    async def asyncTearDown(self):
        await self.dp.storage.close()
        await self.dp.fsm.events_isolation.close()
        await self.bot.session.close()

    def context(self):
        return self.dp.fsm.get_context(bot=self.bot, chat_id=1, user_id=1)

    async def send(self, command):
        self.sequence += 1
        message = Message(message_id=self.sequence, date=datetime.now(timezone.utc),
                          chat=Chat(id=1, type="private"),
                          from_user=User(id=1, is_bot=False, first_name="Test"), text=command)
        await self.dp.feed_update(self.bot, Update(update_id=self.sequence, message=message))

    async def test_resume_after_real_storage_recreation_preserves_photo_index(self):
        await self.context().set_state(AF1.photos)
        await self.context().set_data({"photo_index": 5, "photos": {"TOP_VIEW": {"file_id": "saved"}}})
        await self.dp.storage.close()
        self.dp = create_dispatcher(JsonStorage(self.directory))
        await self.send("/resume")
        self.assertIn("Фото 6 из 13", self.answer.call_args.args[0])
        self.assertEqual((await self.context().get_data())["photos"]["TOP_VIEW"]["file_id"], "saved")
        await self.send("/delete")
        self.assertIsNone(await self.context().get_state())
        self.assertEqual(await self.context().get_data(), {})
        self.assertFalse(list(self.directory.glob("*.json")))

    async def test_help_privacy_unknown_command_do_not_consume_a_photo_or_change_state(self):
        await self.context().set_state(AF1.photos)
        before = {"photo_index": 3, "photos": {}}
        await self.context().set_data(before)
        for command in ("/help", "/privacy", "/unknown"):
            await self.send(command)
            self.assertEqual(await self.context().get_state(), AF1.photos.state)
            self.assertEqual(await self.context().get_data(), before)

    async def test_resume_empty_and_corrupt_state_are_actionable(self):
        await self.send("/resume")
        self.assertIn("Нет сохранённого", self.answer.call_args.args[0])
        await self.context().set_state(AF1.photos)
        await self.context().set_data({"photo_index": 99})
        await self.send("/resume")
        self.assertIn("/delete", self.answer.call_args.args[0])
        self.assertEqual((await self.context().get_data())["photo_index"], 99)

    async def test_resume_every_other_supported_state(self):
        for state, data in (
            (Check.brand, {}), (Check.line, {"brand": "Nike"}),
            (Check.model, {"brand": "Adidas"}), (AF1.model, {"brand": "Nike"}),
            (Check.confirmation, {"brand": "Adidas", "model": "Demo"}),
            (Check.photos, {"photo_index": 2, "photos": []}),
            (Check.ready, {"photos": []}), (AF1.review, {"photos": {}}),
            (AF1.retake, {"photos": {}}),
        ):
            await self.context().set_state(state)
            await self.context().set_data(data)
            await self.send("/resume")
            self.assertEqual(await self.context().get_state(), state.state)
            self.assertNotIn("повреждён", self.answer.call_args.args[0])

    async def test_resumed_confirmation_discloses_only_the_active_flow_provider(self):
        from legitbot.photo_requirements import MODEL
        for provider in ("local", "openai"):
            with patch.dict(os.environ, {"PHOTO_VALIDATION_PROVIDER": provider}):
                for brand in ("Adidas", "New Balance", "Другой бренд"):
                    before = {"brand": brand, "line": None, "model": "Demo model"}
                    await self.context().set_state(Check.confirmation)
                    await self.context().set_data(before)
                    await self.send("/resume")
                    self.assertIn("не проверяются на качество и не отправляются в OpenAI", self.answer.call_args.args[0])
                    self.assertNotIn("Фото передаются OpenAI", self.answer.call_args.args[0])
                    self.assertEqual(await self.context().get_data(), before)
                await self.context().set_data({"brand": "Nike", "line": "Air Force 1", "model": MODEL})
                await self.send("/resume")
                expected = "Фото передаются OpenAI" if provider == "openai" else "проверяется локально"
                self.assertIn(expected, self.answer.call_args.args[0])

    async def test_privacy_discloses_stored_model_text_and_distinguishes_legacy_flow(self):
        await self.context().set_state(Check.confirmation)
        before = {"brand": "Adidas", "model": "User-entered model text"}
        await self.context().set_data(before)
        await self.send("/privacy")
        notice = self.answer.call_args.args[0]
        self.assertIn("введённое название модели сохраняется", notice)
        self.assertIn("Общий сбор для других брендов не проверяет качество", notice)
        self.assertEqual(await self.context().get_data(), before)

    async def test_aggregate_milestones_are_deduplicated_without_identifiers(self):
        path = self.directory / "aggregates" / "metrics.json"
        analytics.configure(path)
        self.addCleanup(analytics.configure, None)
        for _ in range(2):
            await analytics.started(self.context())
            await analytics.activated(self.context())
            await analytics.completed(self.context())
            await analytics.result_viewed(self.context())
        content = path.read_text()
        counts = next(iter(json.loads(content)["days"].values()))
        for event in ("check_started", "photo_collection_activated", "collection_completed", "demo_result_viewed"):
            self.assertEqual(counts[event], 1)
        for forbidden in ("user", "chat", "file_id", "model", "123456"):
            self.assertNotIn(forbidden, content)
        self.assertEqual(counts["collection_duration_count"], 1)


if __name__ == "__main__":
    unittest.main()
