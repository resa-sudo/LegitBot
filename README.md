# LegitBot

**Better photo evidence before a sneaker purchase.** A Telegram MVP guiding buyers through 13 photo zones of Nike Air Force 1 Low ’07 White, technical image checks and individual retakes.

**It does not authenticate sneakers.** No real/fake verdict, accuracy claim, expert service or payment. Local Pillow checks do not recognize objects. Optional OpenAI checks framing, not authenticity.

[Live demo](https://resa-sudo.github.io/LegitBot/) · [Русская версия](README_RU.md) · [Product case study](docs/product-case-study.md) · [Architecture](docs/architecture.md) · [Validation record](docs/testing.md)

![Actual browser demo, not a Telegram screenshot](docs/assets/desktop.jpg)

## Try it without a token

**No installation:** download [standalone.html](site/standalone.html) using GitHub's “Download raw file” button, then open the downloaded file in your browser. The font and demo logic are included. No server, Python or Telegram account is needed.

For local development:

```sh
python -m http.server 8000 --directory site
```

Open **http://localhost:8000**. The browser walkthrough uses explicitly simulated photos, uploads nothing and requires no Python packages. Try a blurry photo, fixed insoles, no box, and a retake. The [public GitHub Pages demo](https://resa-sudo.github.io/LegitBot/) is deployed and browser-checked. [Publishing instructions](docs/deployment.md).

## What works

- 13-zone AF1 collection, status overview and individual retakes.
- Optional box; fixed insoles safely mark two inaccessible zones.
- Local decoding, size, brightness and detail checks; OpenAI is explicit opt-in.
- Current-session recovery after restart; `/resume`, `/help`, `/privacy`, `/delete`.
- Private chats, rate limiting, bounded downloads, event isolation and process guard.
- Session expiry, minimal aggregate counters and safe error handling.
- Original generic flow for other brands, limited to collecting materials.
- Offline tests, pinned dependencies, Docker configuration and GitHub Actions.

## Run the Telegram bot

Python **3.12 or 3.13**. One bot process per token/runtime directory.

```sh
python -m venv .venv
# macOS/Linux
.venv/bin/python -m pip install -r requirements.lock
cp .env.example .env
```

Edit `.env` locally and fill `TELEGRAM_BOT_TOKEN` from BotFather, then run `.venv/bin/python -m legitbot`. The default local provider needs no OpenAI key. Never send tokens in chat or commit them. [PowerShell commands](README_RU.md).

Private chat: `/start` → «Проверить кроссовки» → Nike → Air Force 1 → Air Force 1 Low ’07 White. `/start` and `/cancel` reset the collection; `/resume` keeps it. Default 24-hour session lifetime renews on saved changes or resume. [Data lifecycle](docs/architecture.md).

Docker after editing `.env`: `docker compose up --build -d`. [Deployment and troubleshooting](docs/deployment.md).

## Inspect the product work

**Domain research:** [source-backed inspection methodology (RU)](docs/authenticity-methodology.md) maps five public sources to the 13 capture zones, separates published comparisons from our own capture decisions, and records uncertainty and rejected shortcuts. The [structured guide](docs/knowledge/af1-inspection.json) is checked against the bot configuration in CI. It is not expert-validated and does not enable authentication.

| Question | Evidence |
|---|---|
| Why this problem and MVP? | [Case](docs/product-case-study.md), [research, JTBD and journey](docs/user-research.md) |
| What gets built next? | [Strategy, ICE backlog and roadmap](docs/product-strategy.md) |
| What is known about the market? | [Primary-source competitor research](docs/market-research.md) |
| How would growth be tested? | [First 100-user plan](docs/go-to-market.md), [brand](docs/brand.md) |
| What would be measured? | [Metric tree and measurement limits](docs/metrics.md) |
| Could a paid service work? | [Editable economics](docs/unit-economics.md): four offers × three hypothetical scenarios |
| What can the owner demonstrate? | [Career kit and interview answers](docs/career-kit.md) |

No interviews, users, revenue, A/B tests or authentication benchmarks are invented. Run `python scripts/economics.py`; its inputs are assumptions, not operating results.

## Engineering

`legitbot/`: flows, requirements, quality providers, runtime guard, current-session store and counters. `tests/`: offline behavioral tests. `site/`: buildless demo. `scripts/sync_demo.py`: bot/demo instruction parity. `model/`: editable economic assumptions.

```sh
python -m unittest discover -s tests -v
python scripts/sync_demo.py --check
python scripts/check_links.py
node --test tests/demo.test.mjs
```

Use the virtual environment. Node 24 is needed only for demo tests. [Actual checks and gaps](docs/testing.md) · [Initial audit](docs/initial-audit.md) · [Decision log](docs/decision-log.md).

## Limits

Demo-ready **photo preparation MVP**, not a production authentication business. No public bot token/deployment is provided. Live Telegram/OpenAI need an owner-run smoke test. File storage is for a small single-process pilot, is not encrypted, and does not support horizontal scaling. Image heuristics can reject useful low-contrast pictures or accept the wrong subject. No expert-validated reference dataset is included.
