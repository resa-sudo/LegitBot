# Запуск и развёртывание

Команды Windows — в [README_RU](../README_RU.md), Unix — в [README](../README.md). Python 3.12/3.13 и `requirements.lock`. Нужен исходящий HTTPS к Telegram, входящий порт боту не нужен. По умолчанию внешнего AI нет.

Не присылайте токен в чат. Заполните его в локальном `.env`, запустите `python -m legitbot`, напишите боту в личном чате. Без токена программа останавливается с инструкцией. Неверный provider/TTL и openai без ключа отклоняются до polling.

## Docker

После создания `.env`:

```sh
docker compose config --quiet
docker compose up --build -d
docker compose logs -f --tail=50
docker compose down
```

Compose: непривилегированный пользователь, read-only root, RAM `/tmp`, именованный том `sessions` в `/app/.runtime`. Обычный `down` сохраняет прогресс; не добавляйте `--volumes`, если хотите продолжить сессию. Не запускайте локальную копию параллельно контейнеру с тем же токеном.

512 MiB/1 CPU — стартовая настройка, не benchmark. Сначала проверьте реальные снимки. На сервере ограничьте доступ к `.env` и тому. Нет внешнего health endpoint: проверяйте процесс, безопасный журнал и `/help`.

## GitHub Pages

Без сервера можно скачать [standalone.html](../site/standalone.html) и открыть двойным щелчком. После изменения сайта пересоберите его: `python scripts/bundle_demo.py`.

Локально: `python -m http.server 8000 --directory site`, затем http://localhost:8000. Сайт не обращается к backend, не собирает аналитику, не загружает фото и не сохраняет демо после reload. Шрифт Manrope хранится вместе с OFL-лицензией.

Сайт опубликован и проверен в браузере: https://resa-sudo.github.io/LegitBot/ . Текущий источник Pages — отдельная ветка `gh-pages`, корень `/`; в ней только содержимое `site/`. Исходники портфолио находятся в `main`; изменения подготовлены в [PR №1](https://github.com/resa-sudo/LegitBot/pull/1).

Для обновления после изменения и коммита сайта из рабочей ветки:

```sh
python scripts/sync_demo.py
python scripts/bundle_demo.py
# Сначала проверьте и закоммитьте изменения site/.
git subtree split --prefix=site --branch=gh-pages
git push origin gh-pages
```

Не используйте force push: при расхождении истории сначала разберите различия. Текущая публикация выполнена из последовательной истории site/. После push дождитесь Pages build и проверьте публичный URL.

Также подготовлен ручной `.github/workflows/pages.yml` как альтернатива branch deployment после merge. Чтобы перейти на него: Settings → Pages → Source: GitHub Actions, затем Actions → Publish demo → Run workflow. Меню workflow появится после попадания файла в default branch. Не смешивайте два способа публикации без явного переключения source.

Документные ссылки сайта указывают на `main`. После изменений сайта пересобирайте standalone и проверяйте ссылки; feature-ветка для работы опубликованного сайта больше не требуется.

[GitHub: custom workflows with Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages). Только `site/` включается в Pages artifact; токены и FSM туда не попадают.

## Диагностика

| Симптом | Действие |
|---|---|
| Нет токена / неверный формат | Исправить `.env` локально |
| Не удаётся стартовать | Проверить сеть, права runtime и второй процесс |
| Прогресс пропал | Проверить TTL, reset/cancel, тот же runtime/том |
| Фото отвергается | 480 px+, ровный свет и резкость; затем оценить пороги на реальных фото |
| OpenAI недоступен | Проверить ключ/баланс отдельно; не обходить ошибку автоматическим приёмом |
| Docker pipe отсутствует | Запустить движок; `docker --version` не доказывает его готовность |

CI проверяет Python 3.12/3.13, демо, ссылки, зависимости и container build. CI не развёртывает бота и не получает секреты.
