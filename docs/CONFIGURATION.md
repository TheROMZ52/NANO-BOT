# Configuration Reference

All secrets and deployment-specific values are supplied through environment variables. The application must validate required settings at startup and fail with a clear, redacted error.

## Required settings

| Variable | Description |
|---|---|
| `RUBIKA_TOKEN` | Rubika bot credential |
| `OPENROUTER_API_KEY` | OpenRouter API key |
| `OPENROUTER_MODEL` | Model identifier available to the account |
| `DATABASE_URL` | PostgreSQL connection URL |
| `WEBHOOK_URL` | Public HTTPS base URL when webhook mode is used |
| `WEBHOOK_SECRET` | Random secret for webhook verification when supported by the integration |

## Optional settings

| Variable | Suggested default | Description |
|---|---:|---|
| `APP_ENV` | `development` | Runtime environment |
| `HOST` | `0.0.0.0` | HTTP bind address |
| `PORT` | `8080` | HTTP port |
| `LOG_LEVEL` | `INFO` | Logging verbosity |
| `REDIS_URL` | empty | Optional Redis connection |
| `OPENROUTER_BASE_URL` | `https://openrouter.ai/api/v1` | OpenRouter API base URL |
| `OPENROUTER_TIMEOUT` | `45` | Request timeout in seconds |
| `MAX_HISTORY_MESSAGES` | `12` | Maximum recent messages per session |
| `MAX_OUTPUT_TOKENS` | `800` | Response token ceiling |
| `GROUP_SMART_MODE` | `true` | Enable smart group filtering globally |
| `GROUP_REPLY_COOLDOWN` | `20` | Minimum seconds between ordinary group replies |
| `MEMORY_RETENTION_DAYS` | deployment-defined | Raw message retention period |

Defaults are planning values and must be validated during implementation and testing.

## Example

See the root `.env.example` for placeholder-only values.

## Secret handling

- Never commit a populated `.env` file.
- Never print tokens or authorization headers in logs.
- Rotate credentials if they are accidentally exposed.
- Use the hosting provider's secret manager in production.
- Restrict database credentials to the minimum required privileges.
- Do not place API keys in prompts or chat messages.
