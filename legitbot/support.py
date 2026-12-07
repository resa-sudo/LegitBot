"""Commands available at every collection step; no network services required."""
import os

from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from . import analytics
from .photo_validation import get_provider


async def help_command(message: Message) -> None:
    await message.answer(
        "LegitBot собирает фото; подлинность не определяет.\n\n"
        "Основной сценарий: Nike → Air Force 1 → Air Force 1 Low '07 White. "
        "13 зон, одна фотография на сообщение. Документы и альбомы не принимаются. "
        "Снимайте при рассеянном свете, держите камеру ровно, не обрезайте нужную деталь. "
        "Не снимайте приклеенные стельки силой; коробку можно пропустить.\n\n"
        "Локальная проверка оценивает резкость, освещение и размер. Она может ошибаться "
        "и не распознаёт предмет или ракурс. Другие бренды используют старый сбор без проверки качества.\n\n"
        "/resume — продолжить с сохранённого шага\n"
        "/start — удалить текущий сбор и начать заново\n"
        "/cancel — отменить и удалить текущий сбор\n"
        "/privacy — как используются данные\n"
        "/delete — удалить данные текущего сбора"
    )


async def privacy(message: Message, state: FSMContext) -> None:
    ttl = getattr(state.storage, "ttl_seconds", None)
    storage_notice = (
        f"Текущий шаг, модель и Telegram file_id хранятся на сервере до {ttl // 3600} ч "
        "после последнего сохранения шага или /resume. Очистка — при обращении и раз в минуту; "
        "когда бот выключен, истёкшие записи удаляются при следующем запуске. "
        if ttl is not None else
        "В этом запуске текущий шаг и Telegram file_id хранятся только в памяти до перезапуска. "
    )
    provider_notice = (
        "Владелец включил OpenAI: фото в сценарии AF1 передаётся этому сервису для проверки ракурса и качества "
        "без Telegram ID и переписки. Действуют правила хранения OpenAI. "
        if get_provider() == "openai" else
        "Качество фото AF1 проверяется локально; фото не передаются OpenAI. "
    )
    metrics_notice = (
        "Ведутся только ежедневные суммарные счётчики действий и длительности сбора (30 дней), "
        "без пользовательских ID, текста и фото. Из них нельзя выделить ваши действия. "
        "Старые агрегаты удаляются при запуске, записи и раз в минуту работающим ботом. "
        if os.getenv("ENABLE_ANALYTICS", "true").strip().lower() == "true" else
        "Сбор агрегированных счётчиков отключён. "
    )
    await message.answer(
        "Данные и ограничения\n\n" + storage_notice
        + "Байты фото AF1 скачиваются только в оперативную память на время проверки. "
        "Профиль Telegram и сообщения целиком не сохраняются; введённое название модели "
        "сохраняется как часть текущего сбора — не добавляйте в него личные данные. "
        "Ключ сессии — производный от Telegram ID; это не шифрование.\n\n"
        + provider_notice + "Общий сбор для других брендов не проверяет качество и не отправляет фото в OpenAI. "
        + metrics_notice + "\n\n"
        "/delete, /cancel и /start удаляют текущие данные из хранилища бота. "
        "Это не удаляет сообщения и фото из Telegram и не отзывает данные, уже переданные внешнему провайдеру. "
        "Удаляйте сообщения средствами Telegram. Не отправляйте лица, чеки с личными данными и платёжные сведения."
    )


async def delete_data(message: Message, state: FSMContext) -> None:
    from .flow import CHECK_BUTTON, keyboard
    await state.clear()
    analytics.record("data_deleted")
    await message.answer(
        "Данные текущего сбора удалены из хранилища бота. "
        "Сообщения в Telegram удаляются отдельно средствами Telegram. Можно начать новый сбор.",
        reply_markup=keyboard(CHECK_BUTTON),
    )


async def resume(message: Message, state: FSMContext) -> None:
    from . import af1_flow as af1
    from .flow import (BRANDS, BEGIN_BUTTON, CHECK_BUTTON, Check, ask_model,
                       finish_photos, keyboard, request_photo, show_lines)
    current = await state.get_state()
    data = await state.get_data()
    if current is None:
        await message.answer(
            "Нет сохранённого сбора: он ещё не начат, удалён или истёк срок хранения. "
            "Начните новый сбор.", reply_markup=keyboard(CHECK_BUTTON))
        return
    try:
        if current == af1.AF1.photos.state:
            index = data["photo_index"]
            if not isinstance(index, int) or not 0 <= index < 13 or not isinstance(data.get("photos"), dict):
                raise ValueError
            await af1.prompt(message, index)
        elif current == af1.AF1.review.state:
            if not isinstance(data.get("photos"), dict):
                raise ValueError
            await af1.review(message, state)
        elif current == af1.AF1.retake.state:
            if not isinstance(data.get("photos"), dict):
                raise ValueError
            await af1.retake_menu(message, state)
        elif current == af1.AF1.model.state:
            await af1.show_models(message, state)
        elif current == Check.brand.state:
            await message.answer("Выберите бренд кроссовок", reply_markup=keyboard(*BRANDS, cancel=True))
        elif current == Check.line.state:
            await show_lines(message, state)
        elif current == Check.model.state:
            await ask_model(message, state)
        elif current == Check.confirmation.state:
            if not isinstance(data.get("model"), str) or not data.get("brand"):
                raise ValueError
            from .photo_requirements import MODEL
            is_af1 = (data.get("brand") == "Nike" and data.get("line") == "Air Force 1"
                      and data.get("model") == MODEL)
            if is_af1:
                notice = ("Фото передаются OpenAI для проверки ракурса и качества. "
                          if get_provider() == "openai" else
                          "Качество фото AF1 проверяется локально, без распознавания ракурса. ")
            else:
                notice = "Общий сбор материалов: фото не проверяются на качество и не отправляются в OpenAI. "
            await message.answer(
                f"Модель: {data['model']}\n\n{notice}Подлинность не определяется.",
                reply_markup=keyboard(BEGIN_BUTTON, "Назад", cancel=True))
        elif current == Check.photos.state:
            index = data["photo_index"]
            if not isinstance(index, int) or not 0 <= index < 9 or not isinstance(data.get("photos"), list):
                raise ValueError
            await request_photo(message, index)
        elif current == Check.ready.state:
            await finish_photos(message, state)
        else:
            raise ValueError
    except (KeyError, ValueError, TypeError):
        await message.answer("Сохранённый шаг повреждён или несовместим с этой версией. "
                             "Для нового сбора используйте /start; для удаления — /delete.")
        return
    await state.set_state(current)  # Refresh retention even when only reprinting a prompt.
    analytics.record("session_resumed")


async def unknown_command(message: Message) -> None:
    await message.answer("Неизвестная команда. /help — справка, /resume — продолжить текущий сбор.")
