# Протокол проверки · 7 декабря 2026

Это журнал фактически выполненных проверок, не обещание точности распознавания.

| Проверка | Результат |
|---|---|
| Исходный commit `abfb21f`, Python 3.12.10 | 48 unittest, OK, 10.801 s |
| Доработанный backend и экономика, Pillow 13.0.0 | 79 unittest, OK, 16.698 s |
| Browser reducer, Node 24.18.0 | 3 теста, 0 failures |
| Импорты, compileall, pip check | Успешно |
| pip-audit на первом разрешении зависимостей | 42 advisory в Pillow 12.3.0; исправление указано 13.0.0 |
| pip-audit после обновления lock до Pillow 13.0.0 | No known vulnerabilities found |
| Финмодель | CLI выполнен для 4 предложений × 3 сценария; 8 тестов формул/границ входят в общий suite |
| Браузер 1440×1000 и 390×844 | Демо отображается, горизонтального overflow не обнаружено; error console пуста |
| Браузерный сценарий | Отказ размытого фото сохраняет шаг; несъёмные стельки + нет коробки = 10 received / 3 unavailable; пересъёмка сохраняет остальное; reset очищает |
| Ссылки и синхронизация | 102 локальные/repository ссылки, 0 ошибок; все 13 инструкций совпадают с backend; standalone совпадает с исходниками |
| Git diff whitespace | `git diff --check` без ошибок |

Актуальные результаты CI доступны у коммита/PR. Локальный прогон выполнен на Windows. Удалённый [CI run 47809521280](https://github.com/resa-sudo/LegitBot/actions/runs/47809521280) подтвердил success всех четырёх jobs: Python 3.12, Python 3.13, dependencies и container (build + запуск импортов). Следующий [run 47810215306](https://github.com/resa-sudo/LegitBot/actions/runs/47810215306) также success. Docker CLI установлен, но локальный движок выключен: local container build не заявлен.

Публичный https://resa-sudo.github.io/LegitBot/ открыт в браузере после deployment; проверены начальный экран, переход 1→2, reset и отсутствие console errors. Полный сценарий и mobile ранее проверены на той же статической версии локально.

## Воспроизведение

После установки `requirements.lock` в виртуальное окружение:

```sh
python -m unittest discover -s tests -v
python -m compileall -q legitbot scripts
python -m pip check
python scripts/sync_demo.py --check
python scripts/check_links.py
node --test tests/demo.test.mjs
python scripts/economics.py
```

Для security audit отдельно установите `pip-audit==2.10.1`, затем `python -m pip_audit -r requirements.lock`. Проверяются известные записи базы, не все потенциальные уязвимости. В Windows sandbox запрет loopback может блокировать создание asyncio self-pipe ещё до теста; тесты прогонялись с разрешённым локальным loopback, реальные Telegram/OpenAI вызовы подменены.

## Что покрывают тесты

FSM: основной AF1/legacy путь, неверные вложения/альбомы, back/cancel/reset, отдельные пользователи, статусы, пересъёмка, несъёмные стельки и отсутствие коробки. Quality: локальные синтетические изображения, malformed responses, timeout, отсутствие API-ключа, fail-closed, отсутствие чувствительного содержимого в логах. Runtime: storage recreation, TTL, delete, атомарный replace failure, повреждённый JSON, process lock, rate refill, private boundary, weak event locks, команды, дедупликация aggregate milestones. Экономика: формулы, безубыточность, отрицательная маржа и невалидные допущения.

Скриншоты [desktop](assets/desktop.jpg) и [mobile](assets/mobile.jpg) показывают браузерную реализацию. Это не скриншоты Telegram и не свидетельство проведённого пользовательского исследования. Статический UI detector сообщил два предупреждения о внутренних отступах full-width секций; вложенный `.wrap` даёт 20–48px, визуально проверен.

Самодостаточный `site/standalone.html` собран без внешних script/style/font-зависимостей; исходная логика проверена, но прямое открытие через file:// не проверено: браузерный инструмент разрешает только HTTP(S).

## Перед настоящим пилотом — ещё не выполнено

1. Владелец задаёт токен локально и запускает единственный процесс. Проверяет `/start`, `/help`, `/privacy` в личном чате.
2. Реальные AF1 фото: подходящий кадр, тёмный, пересвеченный, размытый, слишком маленький; подтвердить приемлемость эвристик, особенно на белой гладкой обуви.
3. Прервать сбор, перезапустить процесс/контейнер, вызвать `/resume`; завершить 13 зон или 10+3.
4. Проверить пересъёмку, `/delete`, истечение TTL и отсутствие персонального содержимого в логах.
5. Только при явном выборе OpenAI — проверить расходы/уведомление и ракурс на реальных снимках. Нельзя считать unit tests доказательством качества модели.
6. Провести пилот/интервью по [исследовательскому плану](user-research.md); измерить реальные отказы и завершение. Нагрузочный и security penetration test не проведены.
