# LegitBot

**Подготовка фотографий перед покупкой кроссовок.** Telegram-бот проводит по 13 ракурсам Nike Air Force 1 Low ’07 White, проверяет техническое качество снимков и помогает исправить неподходящие фотографии.

**Подлинность не определяется.** Нет real/fake, подтверждённой точности, экспертов или оплаты. Pillow не распознаёт предметы; опциональный OpenAI проверяет ракурс, а не оригинальность.

[Открыть демо](https://resa-sudo.github.io/LegitBot/) · [English](README.md) · [Кейс за 5–10 минут](docs/product-case-study.md) · [Архитектура](docs/architecture.md) · [Что проверено](docs/testing.md)

## Демо за минуту

[Публичный сайт](https://resa-sudo.github.io/LegitBot/) уже опубликован: откройте ссылку и пройдите сценарий без установки.

**Без установки:** откройте [standalone.html](site/standalone.html), нажмите в GitHub «Download raw file» и откройте скачанный файл браузером. Python, сервер и Telegram не нужны; шрифт и логика включены в файл.

Из корня выполните `python -m http.server 8000 --directory site`, откройте http://localhost:8000. Зависимости и токен не нужны. Условные фотографии не загружаются; попробуйте размытый кадр, несъёмные стельки, отсутствие коробки и пересъёмку. [GitHub Pages](docs/deployment.md).

![Реализованное браузерное демо, не Telegram](docs/assets/desktop.jpg)

## Что работает

**Предметная база:** [методика осмотра и пять источников](docs/authenticity-methodology.md), [карта всех 13 зон](docs/knowledge/af1-inspection.json). Для каждой зоны указаны предмет осмотра, ограничения и следующее действие. Внешние рекомендации отделены от собственных решений по съёмке; связь с конфигурацией бота проверяется в CI. Методика ещё не валидирована независимым экспертом и не включает автоматический вердикт.

- 13 зон AF1, четыре статуса и пересъёмка одной зоны с сохранением остальных.
- Коробка необязательна. При несъёмных стельках верх снимается внутри, два скрытых ракурса отмечаются как недоступные. Силу применять нельзя.
- Quality gate: декодирование, разрешение, яркость, детали. Пороги — `QualityThresholds`.
- Восстановление после restart, помощь, удаление данных, ограничение частоты и размера скачивания.
- Личные чаты, изоляция событий, блокировка второго процесса в той же runtime-папке.
- TTL текущих сессий, агрегированные события без идентификаторов, безопасные ошибки.
- Общий сбор для других брендов сохранён; качество и подлинность в нём не проверяются.
- Тесты, Docker, фиксированные зависимости и GitHub Actions.

## Windows PowerShell

Установите Python 3.12 или 3.13. Не запускайте несколько экземпляров с одним токеном.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
Copy-Item .env.example .env
notepad .env
```

В `.env` локально заполните `TELEGRAM_BOT_TOKEN` токеном от BotFather. Не отправляйте его в чат и Git. `PHOTO_VALIDATION_PROVIDER=local` не требует ключа и не вызывает OpenAI.

```powershell
.\.venv\Scripts\python.exe -m legitbot
```

В личном чате: `/start` → «Проверить кроссовки» → Nike → Air Force 1 → Air Force 1 Low ’07 White → начало сбора.

| Команда | Поведение |
|---|---|
| `/resume` | Продолжить текущий шаг и продлить срок сессии |
| `/help` | Возможности, ограничения и советы |
| `/privacy` | Хранение и удаление |
| `/delete` | Удалить текущую сессию из хранилища бота |
| `/cancel` | Отменить и очистить сбор |
| `/start` | Очистить сбор и начать заново |

По умолчанию сессия живёт 24 часа после сохранённого изменения или `/resume`. Сохраняются file_id и шаги, сами фото на диск не записываются. Удаление в боте не удаляет сообщения и файлы из Telegram. [Подробности](docs/architecture.md).

Docker: после заполнения `.env` — `docker compose up --build -d`. Остановка — `docker compose down`; именованный том сохраняет сессии. [Развёртывание](docs/deployment.md).

## Проверки

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe scripts/sync_demo.py --check
.\.venv\Scripts\python.exe scripts/check_links.py
node --test tests/demo.test.mjs
.\.venv\Scripts\python.exe scripts/economics.py
```

Node 24 нужен только для тестов веб-демо. Telegram и OpenAI в тестах подменены. Тесты не подтверждают точность аутентификации. [Протокол](docs/testing.md).

## Портфолио

- [Кейс](docs/product-case-study.md), [сегменты, JTBD, CJM, исследования](docs/user-research.md).
- [Стратегия, ICE backlog, roadmap](docs/product-strategy.md).
- [Конкуренты](docs/market-research.md), [первые 100 пользователей](docs/go-to-market.md), [бренд](docs/brand.md).
- [Метрики](docs/metrics.md), [редактируемая экономика](docs/unit-economics.md).
- [Резюме, выступления, интервью](docs/career-kit.md).
- [Исходный аудит](docs/initial-audit.md), [решения](docs/decision-log.md), [архитектура](docs/architecture.md).

Интервью, пользователи, выручка и A/B-тесты не заявляются. Платная услуга — будущая гипотеза. Публичный работающий бот не заявлен; перед пилотом владелец настраивает токен и выполняет smoke test.
