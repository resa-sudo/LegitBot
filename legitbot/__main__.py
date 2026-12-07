"""Run from the repository root: python -m legitbot."""
import asyncio
import contextlib
import logging
import os
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramUnauthorizedError
from aiogram.fsm.storage.base import BaseStorage
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand
from aiogram.utils.token import TokenValidationError
from dotenv import load_dotenv

from . import analytics
from .flow import create_router
from .photo_validation import get_provider
from .runtime import EventIsolation, ProcessLock, RequestGuard, configure_logging, safe_error
from .storage import JsonStorage

logger = logging.getLogger("legitbot.main")


def create_dispatcher(storage: BaseStorage | None = None, *, guarded: bool = False) -> Dispatcher:
    dispatcher = Dispatcher(
        storage=storage or MemoryStorage(),
        events_isolation=EventIsolation(),
    )
    if guarded:
        # Rate-limit arrival before waiting on a per-user FSM lock.
        dispatcher.update.outer_middleware.unregister(dispatcher.fsm)
        dispatcher.update.outer_middleware(RequestGuard())
        dispatcher.update.outer_middleware(dispatcher.fsm)
    dispatcher.include_router(create_router())
    dispatcher.errors.register(safe_error)
    return dispatcher


def configuration() -> tuple[str, Path, int, bool]:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise ValueError("Не задан TELEGRAM_BOT_TOKEN. Скопируйте .env.example в .env и добавьте токен от @BotFather.")
    provider = get_provider()
    if provider not in {"local", "openai"}:
        raise ValueError("PHOTO_VALIDATION_PROVIDER должен быть local или openai.")
    if provider == "openai" and not os.getenv("OPENAI_API_KEY", "").strip():
        raise ValueError("Для явно выбранного openai нужен OPENAI_API_KEY в локальном .env.")
    try:
        ttl = int(os.getenv("SESSION_TTL_HOURS", "24"))
        if not 1 <= ttl <= 168:
            raise ValueError
    except ValueError:
        raise ValueError("SESSION_TTL_HOURS должен быть целым числом от 1 до 168.") from None
    enabled = os.getenv("ENABLE_ANALYTICS", "true").strip().lower()
    if enabled not in {"true", "false"}:
        raise ValueError("ENABLE_ANALYTICS должен быть true или false.")
    runtime = Path(os.getenv("RUNTIME_DIR", ".runtime")).resolve()
    return token, runtime, ttl * 3600, enabled == "true"


async def main() -> None:
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    try:
        token, runtime, ttl, metrics_enabled = configuration()
    except ValueError as error:
        raise SystemExit(str(error)) from None
    try:
        bot = Bot(token=token)
    except TokenValidationError:
        raise SystemExit("Неверный формат TELEGRAM_BOT_TOKEN. Проверьте токен в .env.") from None

    try:
        with ProcessLock(runtime / "bot.lock"):
            storage = JsonStorage(runtime / "sessions", ttl_seconds=ttl)
            dispatcher = create_dispatcher(storage, guarded=True)
            analytics.configure(runtime / "metrics.json" if metrics_enabled else None)
            janitor = asyncio.create_task(storage.janitor(analytics.cleanup))
            logger.info("Photo validation provider: %s", get_provider())
            try:
                async with bot:
                    await bot.get_me()
                    await bot.set_my_commands([
                        BotCommand(command="start", description="Начать заново (удалить текущий сбор)"),
                        BotCommand(command="resume", description="Продолжить текущий сбор"),
                        BotCommand(command="help", description="Как фотографировать и что умеет бот"),
                        BotCommand(command="privacy", description="Хранение и удаление данных"),
                        BotCommand(command="delete", description="Удалить данные текущего сбора"),
                        BotCommand(command="cancel", description="Отменить сбор"),
                    ])
                    logger.info("Бот запущен. Остановка: Ctrl+C.")
                    await dispatcher.start_polling(
                        bot, close_bot_session=False, allowed_updates=["message"],
                        tasks_concurrency_limit=4,
                    )
            finally:
                janitor.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await janitor
                await storage.close()
                await dispatcher.fsm.events_isolation.close()
                analytics.configure(None)
    except TelegramUnauthorizedError:
        raise SystemExit("Telegram отклонил токен. Проверьте TELEGRAM_BOT_TOKEN в .env.") from None
    except Exception as error:
        logger.error("Startup/runtime failed (%s)", type(error).__name__)
        raise SystemExit("Не удалось запустить бота. Проверьте сеть, права на RUNTIME_DIR и отсутствие второго экземпляра.") from None
    finally:
        await bot.session.close()


if __name__ == "__main__":
    configure_logging()
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
