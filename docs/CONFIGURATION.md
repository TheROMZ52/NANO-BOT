# Configuration Reference

All secrets and deployment-specific values are supplied through environment variables. The application must validate required settings at startup and fail with a clear, redacted error.

## Hosting

- Vercel runs the FastAPI application as request-driven Python Functions.
- Supabase provides PostgreSQL persistence.
- OpenRouter provides model inference.
- No long-running polling process or dedicated VPS is required in the initial webhook design.

## Required settings for the completed bot

| Variable | Description |
|---|---|
| `RUBIKA_TOKEN` | Rubika bot credential |
| `OPENROUTER_API_KEY` | OpenRouter API key |
| `OPENROUTER_MODEL` | Model identifier available to the account |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | Server-only Supabase service role key; never expose to clients |
| `WEBHOOK_SECRET` | Random secret only if supported by the verified Rubika webhook contract |

## Optional settings

| Variable | Suggested default | Description |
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

## Local development

Install dependencies with `pip install -r requirements.txt` and run:

```bash
uvicorn app:app --reload
```

## Secret handling

- Never commit a populated `.env` file.
- Never print tokens or authorization headers in logs.
- Rotate credentials if they are accidentally exposed.
- Set production secrets in Vercel Project Settings, not in source files.
- Keep the Supabase service-role key server-side only.
- Restrict database access and apply row-level security where appropriate.
- Do not place API keys in prompts or chat messages.
