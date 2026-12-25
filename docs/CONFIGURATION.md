# Configuration Reference

All secrets and deployment-specific values are supplied through environment variables. Never commit populated secrets to GitHub.

## Hosting

- Vercel runs the FastAPI application as request-driven Python Functions.
- Supabase provides PostgreSQL persistence through its REST/Data API.
- OpenRouter provides model inference.
- No long-running polling process or dedicated VPS is required.

## Required environment variables

| Variable | Description |
|---|---|
| `OPENROUTER_API_KEY` | OpenRouter API key |
| `OPENROUTER_MODEL` | Model identifier; `openrouter/free` selects an available free text model |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | Server-only Supabase credential; never expose to clients |
| `RUBIKA_TOKEN` | Rubika bot credential |
| `WEBHOOK_SECRET` | Long random secret embedded in the webhook URL path |
| `RUBIKA_SETUP_SECRET` | Temporary one-time secret for webhook registration; remove after successful setup |

## Optional settings

| Variable | Default | Description |
|---|---:|---|
| `APP_ENV` | `development` | Runtime environment |
| `LOG_LEVEL` | `INFO` | Logging verbosity |
| `OPENROUTER_BASE_URL` | `https://openrouter.ai/api/v1` | OpenRouter API base URL |
| `OPENROUTER_TIMEOUT` | `45` | Request timeout in seconds |
| `MAX_HISTORY_MESSAGES` | `12` | Maximum recent messages per user and chat |
| `MAX_OUTPUT_TOKENS` | `800` | Response token ceiling |
| `MEMORY_RETENTION_DAYS` | `30` | Planned raw-message retention setting |

## Database setup

The initial schema is in `supabase/migrations/202612250001_init_nano_ai.sql`. It enables RLS on every application table, revokes table access from `anon` and `authenticated`, and grants access to the server-side `service_role`.

The application uses a server-side Supabase REST client. Never place the service-role credential in client-side code.

## Rubika webhook

The application uses the official Rubika Bot API:

- `POST /api/rubika/webhook/{secret}` receives `NewMessage` updates.
- `GET /api/rubika/register/{setup_secret}` registers `ReceiveUpdate` and `ReceiveInlineMessage` endpoints through `updateBotEndpoints`.
- The webhook origin comes from `BASE_URL`; if unset, the app falls back to Vercel's `VERCEL_URL` system variable.
- The registration route is protected by a temporary one-time secret. Remove `RUBIKA_SETUP_SECRET` from Vercel after successful registration.
- The permanent webhook secret is embedded in the URL path because the official webhook documentation does not specify a signed request header.
- Only text messages from human users are processed. Other update types are acknowledged and ignored.

## Group behavior and consent

Private chats are enabled by default. Group smart mode is disabled by default per chat. It must only be enabled after an authorized group administrator has opted in and members have been informed that eligible messages may be processed by Nano AI and OpenRouter.

Rubika documents that group bots normally receive only messages directed to them or command messages. Receiving all group messages requires enabling the relevant setting in BotFather. Do not enable that setting for groups without administrator approval and member notice.

## Local development

Install dependencies with `pip install -r requirements.txt` and run:

```bash
uvicorn main:app --reload
```

- `GET /api/health` reports whether provider settings exist.
- `GET /api/health/ready` checks required configuration presence.
- `POST /api/rubika/webhook/{secret}` is the protected event receiver.

## Secret handling

- Never commit a populated `.env` file.
- Never print tokens or authorization headers in logs.
- Rotate credentials if they are accidentally exposed.
- Set production secrets in Vercel Project Settings, not in source files.
- Keep the Supabase service-role key server-side only; it bypasses RLS.
- Do not place API keys in prompts or chat messages.
