# Nano AI

**Nano AI** is a Persian-first conversational AI bot for Rubika, powered by models available through OpenRouter.

The project is designed around a platform-independent AI core, account-level memory with private/shared visibility, configurable personality, and privacy-aware group replies.

> Current status: FastAPI webhook receiver, Rubika Bot API client, OpenRouter chat-completions client, Supabase persistence, per-chat history, account-level shared profile memory, reply-based group activation, and formatted outgoing messages are implemented. Production webhook registration is a separate one-time setup step.

## Implemented

- FastAPI application entrypoint for Vercel Python Functions.
- Configuration-aware health and readiness endpoints.
- Async Supabase PostgREST client using server-side credentials.
- Per-user and per-chat message history.
- Idempotent handling for duplicate incoming message IDs.
- OpenRouter Chat Completions integration.
- Official Rubika Bot API client for chat lookup, message sending, and webhook registration.
- Protected webhook URL using a long random path secret.
- Private chat responses and opt-in group smart mode.
- `/start`, `/remember`, `/memory`, `/forget`, and `/reset` commands for user-controlled account memory.
- Natural-language memory capture for explicit requests such as «یادت باشه من ...».
- Separate `shared` profile facts and `private` memories; only low-sensitivity profile facts enter group prompts.
- Group replies when a user replies to a message previously sent by Nano AI, without requiring a name prefix.
- Rubika message metadata for supported bold, italic, code, quote, spoiler, strike, underline, and link formatting.
- RLS-enabled PostgreSQL schema with public roles revoked.
- Python runtime pinned to 3.12.

## Group privacy

Group smart mode is off by default for each chat. Enable it only after an authorized group administrator has opted in and group members have been informed about AI processing. Rubika's bot configuration must permit receiving ordinary group messages before smart mode can process them. Without that platform permission, the bot can only process messages Rubika delivers to it, such as directed messages and commands.

## Hosting architecture

```text
Rubika Webhook
     |
     v
Vercel Python Functions (FastAPI)
     |
     +------ OpenRouter (LLM)
     |
     +------ Supabase PostgreSQL (history and memory)
     |
     v
Rubika Bot API (outbound reply)
```

Vercel handles request-driven webhook/API execution. Supabase provides persistent PostgreSQL storage. OpenRouter provides the model API. No dedicated VPS or polling worker is used.

## Technology

| Area | Choice |
|---|---|
| Language | Python 3.12 |
| Web application | FastAPI |
| Async HTTP | aiohttp |
| Hosting | Vercel Hobby |
| LLM provider | OpenRouter |
| Default model | `openrouter/free` |
| Database | Supabase PostgreSQL |
| Repository and CI | GitHub |
| Tests | pytest |

## Local development

1. Create a virtual environment.
2. Install dependencies with `pip install -r requirements.txt`.
3. Run with `uvicorn main:app --reload`.
4. Check `/api/health` and `/api/health/ready`.

## Deployment

1. Import the GitHub repository into Vercel.
2. Set required environment variables in Vercel Project Settings.
3. Apply the reviewed SQL migration to the dedicated Nano AI Supabase project.
4. Deploy the FastAPI application.
5. Register Rubika `ReceiveUpdate` and `ReceiveInlineMessage` endpoints using the protected one-time setup route.
6. Remove `RUBIKA_SETUP_SECRET` from Vercel after successful registration.

Do not deploy real credentials in GitHub files. Never commit API keys, bot tokens, database passwords, webhook secrets, or private user data.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Project structure](docs/PROJECT_STRUCTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [Configuration reference](docs/CONFIGURATION.md)
- [Privacy and group behavior](docs/PRIVACY.md)

## Project identity

- Name: Nano AI
- Maintainer / public alias: TheROMZ52
- Default language: Persian

Use **TheROMZ52** as the public creator/maintainer attribution. Do not publish or infer the maintainer's legal name or other private identity details. Nano AI is the identity of this application. The underlying model and provider should be represented accurately if users ask about them.
