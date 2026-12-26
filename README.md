# Nano AI

**Nano AI** is a Persian-first conversational assistant for Rubika, powered by models available through OpenRouter.

The current implementation uses a request-driven FastAPI webhook on Vercel, Supabase PostgreSQL for persistence, and a Rubika Bot API adapter. The project keeps platform and provider integrations in separate modules.

## Current implementation

- FastAPI application with root, health, readiness, OpenRouter verification, Rubika webhook registration, and protected webhook routes.
- Async Rubika Bot API client for chat lookup, message sending, and endpoint registration.
- OpenRouter Chat Completions client with ordered model fallback, bounded per-model retries, timeouts, and sanitized operational logs.
- Supabase PostgREST persistence for users, chats, messages, and long-term memories.
- Per-chat/per-user conversation history and account-level memory.
- Memory visibility levels: `private` and `shared`; group prompts request only shared memories for the current sender.
- Natural-language memory capture for explicit phrases such as «یادت باشه من ...».
- Private commands: `/myid`, `/remember`, `/memory`, `/forget`, and `/reset`.
- Group reply activation when the replied-to message is confirmed as a Nano AI message.
- Optional group smart-mode flag stored per chat. Its administrator-facing enable/disable workflow is not yet implemented.
- Rubika message formatting metadata for supported styles and links, plus message chunking.
- GitHub Actions unit-test workflow.

## Important implementation limits

- `system_prompt.txt` currently exists as a reference prompt file, but the active runtime prompt is assembled in `main.py`; the file is not loaded by the current application.
- `MEMORY_RETENTION_DAYS` is parsed by configuration but no automatic retention/purge job currently enforces it.
- Duplicate-message protection is applied to ordinary messages before model processing. Memory and other command handlers run before that idempotency insert, so duplicate webhook deliveries may repeat command side effects.
- Group smart mode can be read from the database, but a user-facing, administrator-authorized toggle is not currently exposed.
- Group replies to explicit commands, the Nano prefix, and verified replies to Nano AI are handled separately from ordinary smart-mode filtering.
- Unit tests currently cover configuration, formatting/chunking, and a small set of memory-policy rules. Provider, database, webhook, and end-to-end integration coverage remains incomplete.

## Hosting architecture

```text
Rubika Webhook
     |
     v
Vercel Python Functions (FastAPI)
     |
     +------ OpenRouter (LLM inference)
     |
     +------ Supabase PostgreSQL (history and memory)
     |
     v
Rubika Bot API (outbound reply)
```

Vercel handles request-driven webhook/API execution. Supabase provides persistent PostgreSQL storage. OpenRouter provides model inference. No dedicated VPS or always-on polling worker is used.

## Technology

| Area | Choice |
|---|---|
| Language | Python 3.12 |
| Web application | FastAPI |
| Async HTTP | aiohttp |
| Hosting | Vercel Functions |
| LLM provider | OpenRouter |
| Model selection | `OPENROUTER_MODEL` environment variable |
| Database | Supabase PostgreSQL |
| Repository and CI | GitHub |
| Tests | pytest |

The sample `.env.example` uses `openrouter/free` as an example model value. Production uses the model configured in Vercel's `OPENROUTER_MODEL` variable; fallback candidates are documented in [Configuration](docs/CONFIGURATION.md).

## Local development

1. Create a Python 3.12 virtual environment.
2. Install dependencies with `pip install -r requirements.txt`.
3. Run with `uvicorn main:app --reload`.
4. Check `/api/health` and `/api/health/ready`.

## Deployment

1. Import the GitHub repository into Vercel.
2. Set required environment variables in Vercel Project Settings.
3. Apply the reviewed SQL migrations to the dedicated Nano AI Supabase project.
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
