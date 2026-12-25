# Configuration Reference

All secrets and deployment-specific values are supplied through environment variables. Never commit populated secrets to GitHub.

## Hosting

- Vercel runs the FastAPI application as request-driven Python Functions.
- Supabase provides PostgreSQL persistence through its REST/Data API.
- OpenRouter provides model inference.
- No long-running polling process or dedicated VPS is required in the initial webhook design.

## Environment variables

| Variable | Required for | Description |
|---|---|---|
| `OPENROUTER_API_KEY` | AI requests | OpenRouter API key |
| `OPENROUTER_MODEL` | AI requests | Model identifier available to the account |
| `SUPABASE_URL` | Database | Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | Database | Server-only service role key; never expose to clients |
| `RUBIKA_TOKEN` | Rubika adapter | Rubika bot credential; not used by the current scaffold |
| `WEBHOOK_SECRET` | Webhook | Configure only if supported by the verified official Rubika webhook contract |

## Optional settings

| Variable | Default | Description |
|---|---:|---|
| `APP_ENV` | `development` | Runtime environment |
| `LOG_LEVEL` | `INFO` | Logging verbosity |
| `OPENROUTER_BASE_URL` | `https://openrouter.ai/api/v1` | OpenRouter API base URL |
| `OPENROUTER_TIMEOUT` | `45` | Request timeout in seconds |
| `MAX_HISTORY_MESSAGES` | `12` | Maximum recent messages per session |
| `MAX_OUTPUT_TOKENS` | `800` | Response token ceiling |
| `GROUP_SMART_MODE` | `true` | Enable smart group filtering globally |
| `GROUP_REPLY_COOLDOWN` | `20` | Minimum seconds between ordinary group replies |
| `MEMORY_RETENTION_DAYS` | `30` | Raw message retention period |

## Database setup

The initial schema is in `supabase/migrations/202612250001_init_nano_ai.sql`. Review and apply it only to a dedicated Nano AI Supabase project. The migration enables RLS on every application table, revokes table access from `anon` and `authenticated`, and grants access to the server-side `service_role`.

The current application has a Supabase REST client and repositories, but no production database has been selected or connected yet.

## Local development

Install dependencies with `pip install -r requirements.txt` and run:

```bash
uvicorn app:app --reload
```

- `GET /api/health` reports application status and whether required provider settings exist.
- `GET /api/health/ready` returns HTTP 503 until OpenRouter and Supabase settings are present.
- `POST /api/rubika/webhook` currently returns HTTP 501 intentionally.

## Secret handling

- Never commit a populated `.env` file.
- Never print tokens or authorization headers in logs.
- Rotate credentials if they are accidentally exposed.
- Set production secrets in Vercel Project Settings, not in source files.
- Keep the Supabase service-role key server-side only; it bypasses RLS.
- Do not place API keys in prompts or chat messages.
