# Configuration Reference

All deployment-specific values are supplied through environment variables. Never commit populated secrets to GitHub.

## Services

- Vercel runs the FastAPI application as request-driven Python Functions.
- Supabase provides PostgreSQL persistence through its REST/Data API.
- OpenRouter provides model inference.
- DDGS performs keyless metasearch against supported public search backends; it does not require a Tavily or Google API key.
- Rubika delivers updates to the configured webhook and accepts outbound Bot API requests.
- No long-running polling process or dedicated VPS is required.

## Required environment variables

| Variable | Description |
|---|---|
| `OPENROUTER_API_KEY` | OpenRouter API key |
| `OPENROUTER_MODEL` | Primary model identifier. This is required; the application does not silently choose a primary model. |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | Server-only Supabase credential; never expose to clients |
| `RUBIKA_TOKEN` | Rubika bot credential |
| `WEBHOOK_SECRET` | Long random secret embedded in the webhook URL path |
| `RUBIKA_SETUP_SECRET` | Temporary one-time secret for webhook registration; remove after successful setup |

## Optional settings

| Variable | Runtime default | Description |
|---|---:|---|
| `APP_ENV` | `development` | Runtime environment |
| `LOG_LEVEL` | `INFO` | Logging verbosity |
| `OPENROUTER_BASE_URL` | `https://openrouter.ai/api/v1` | OpenRouter API base URL |
| `OPENROUTER_TIMEOUT` | `45` | Request timeout in seconds |
| `MAX_HISTORY_MESSAGES` | `12` | Maximum recent messages per user and chat (repository clamps to 1–50) |
| `MAX_OUTPUT_TOKENS` | `1200` | Output token ceiling; client clamps to 64–4096 |
| `MEMORY_RETENTION_DAYS` | `30` | Parsed configuration value; automatic retention enforcement is not implemented yet |
| `NANO_OWNER_RUBIKA_ID` | unset | Optional Rubika account ID used to identify the configured project owner in the system prompt |
| `BASE_URL` | derived from `VERCEL_URL` when available | Public deployment origin used to construct webhook URLs |

No search API key is required. DDGS can choose among its available backends automatically. Public search services may impose rate limits or temporarily block requests, so search availability is best-effort rather than guaranteed.

## OpenRouter model selection and fallback

The primary model is read from `OPENROUTER_MODEL`. The checked-in `.env.example` uses `openrouter/free` as a sample value only.

The current client tries these candidates in order, removing duplicates:

1. The configured `OPENROUTER_MODEL`.
2. `nvidia/nemotron-3.5-super-vl:free`.
3. `openrouter/free`.

Each candidate is sent as a separate Chat Completions request. The client moves to the next candidate after HTTP/provider failures, malformed or empty text responses, or connection failures. For HTTP 429, it retries the current model only when a numeric `Retry-After` value is greater than zero and no more than four seconds, with at most three attempts for that model. Other failures move to the next candidate.

Free model availability, rate limits, and provider routing are controlled by OpenRouter and may change independently of this application.

## Database setup

SQL migrations are stored in `supabase/migrations/`:

1. `202612250001_init_nano_ai.sql` — application tables, indexes, RLS, and server-role grants.
2. `202612250002_memory_visibility.sql` — private/shared memory visibility and index.
3. `202612250003_backfill_persian_cpp_memory.sql` — targeted backfill for the existing C++ preference.

Review migrations before applying them to a database. The application uses a server-side Supabase REST client. Never place the service-role credential in client-side code.

## Rubika webhook

The application exposes:

- `POST /api/rubika/webhook/{secret}` to receive supported `NewMessage` updates.
- `GET /api/rubika/register/{setup_secret}` to register `ReceiveUpdate` and `ReceiveInlineMessage` endpoints through `updateBotEndpoints`.
- `GET /api/health` for configuration status.
- `GET /api/health/ready` for required-configuration readiness.
- `GET /api/health/openrouter/{setup_secret}` for a protected OpenRouter credential check.

The registration route requires `RUBIKA_SETUP_SECRET` and a configured `BASE_URL` (or Vercel-derived origin). Remove the setup secret after successful registration. The permanent webhook secret is embedded in the URL path because the documented webhook contract used by this project does not provide a signed request header.

Only supported human-user text messages are processed; unsupported update types and non-text messages are ignored.

## Group behavior and consent

The database has a per-chat `smart_mode_enabled` flag defaulting to false. The current application reads this flag, but does not yet expose a complete administrator-authorized enable/disable command or UI.

When smart mode is off, ordinary group messages are ignored. Explicit commands, the configured Nano prefix, and replies to a stored Nano AI message have separate activation paths. Do not treat this as a substitute for documented group consent: group-wide processing must be enabled only with administrator approval and member notice. Platform permissions must not be bypassed.

## Local development

Install dependencies with `pip install -r requirements.txt` and run:

```bash
uvicorn main:app --reload
```

## Secret handling

- Never commit a populated `.env` file.
- Never print tokens or authorization headers in logs.
- Rotate credentials if they are accidentally exposed.
- Set production secrets in Vercel Project Settings, not in source files.
- Keep the Supabase service-role key server-side only; it bypasses RLS.
- Do not place API keys in prompts or chat messages.
