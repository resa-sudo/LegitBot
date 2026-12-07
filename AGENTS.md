# LegitBot — contributor instructions

## Product truth
- Python 3.12+, aiogram 3. Current deliverable is photo preparation, not authentication.
- AF1 Low '07 White: 13 configured zones, single photos, review and selective retake.
- BOX_LABEL can be unavailable/no_box. Fixed insoles: top photographed inside shoe;
  INSOLES_BOTTOM and UNDER_INSOLE unavailable/insole_not_removable. Never force removal.
- Legacy 9-step flow for other brands remains for compatibility and has no quality validation;
  it also supports fixed insoles. Nike lines other than AF1 show an honest placeholder.
- No authenticity decisions, payment, certificates, expert queue, or fake accuracy claims.

## Implementation
- Preserve working components. Keep business records/configuration separate from Telegram handlers.
- main uses JsonStorage for CURRENT session only, with atomic JSON replacement and expiry;
  tests default to MemoryStorage. EventIsolation serializes each user and releases unused locks.
- Single process per RUNTIME_DIR; OS file lock guards duplicate launches. Do not horizontally scale
  this store; an explicitly designed transactional store is required before that.
- SESSION_TTL_HOURS defaults to 24 (range 1..168). Cleanup on access/start and every 60 seconds
  while running; expired files cannot disappear while the bot is off.
- Session filenames hash bot/chat/user identity. This is pseudonymization, not encryption.
  Protect directory/volume permissions. Never commit runtime data, .env, tokens, logs or photos.
- /start, /cancel and /delete clear current local FSM; /resume preserves and redisplays the step.
  Local deletion does not delete Telegram messages or data previously sent to a provider.
- Local validation is default, no API key. It checks technical image quality, never subject,
  camera angle or authenticity. Thresholds belong in QualityThresholds only.
- OpenAI requires explicit PHOTO_VALIDATION_PROVIDER=openai and OPENAI_API_KEY. Keep existing
  SDK integration; pass only image bytes and zone instructions, store=False, no Telegram metadata.
- On provider/download failure, preserve state and earlier photos; never accept automatically.
- Bounded download <=12 MiB; image <=25M pixels. Single photos only, no documents/albums.
- Log fixed descriptions and exception TYPE only. Never log exception bodies, tokens, URLs,
  image data, user text, or generated model text. Keep third-party HTTP logging filtered.
- Daily analytics are aggregates only, optional ENABLE_ANALYTICS, 30 days. No user identifiers
  or event stream. AF1 milestones deduplicate in current FSM; they are not unique-user metrics.
- Keep /help and /privacy truthful if runtime behavior changes.

## Verification
- Read docs/testing.md and run: python -m unittest discover -s tests -v
- Tests use mocked Telegram/OpenAI and synthetic images. Do not contact live APIs from tests.
- Check imports and token-free startup failure. Without a real local token, explicitly state
  that Telegram connectivity and actual device UX are unverified. Never request secrets in chat.
- Explain work to the owner in plain Russian. User's current explicit request takes precedence
  over these notes. Do not rewrite Git history or publish/enable paid services without authorization.
