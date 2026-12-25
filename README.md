# Nano AI

**Nano AI** is a Persian-first conversational AI bot for Rubika, powered by models available through OpenRouter.

The project is designed around a platform-independent AI core, per-user memory, configurable personality, and a privacy-aware smart group response system.

> Current status: Vercel deployment scaffold, FastAPI health endpoints, Supabase REST client/repositories, and an initial database migration are committed. The Rubika adapter and live database connection are not enabled yet.

## Implemented foundation

- FastAPI application entrypoint for Vercel Python Functions.
- Configuration loader for OpenRouter and Supabase.
- Configuration-aware health and readiness endpoints.
- Async Supabase PostgREST client using server-side credentials.
- Initial repositories for message history and user memories.
- Initial PostgreSQL schema migration with RLS enabled and public roles revoked.
- Python runtime pinned to 3.12.

## Planned capabilities

- Connect to OpenRouter using its OpenAI-compatible Chat Completions API.
- Receive and send messages through a dedicated Rubika adapter.
- Maintain separate conversation sessions for each user and chat.
- Keep optional long-term user memories separate from raw chat history.
- Use a configurable Persian-first personality prompt.
- Decide whether a group message deserves a response instead of replying to every message.
- Provide structured logs, error handling, retention controls, and deployment documentation.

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

Vercel handles request-driven webhook/API execution. Supabase provides persistent PostgreSQL storage. OpenRouter provides the model API. No dedicated VPS is planned for the first release.

## Technology

| Area | Choice |
|---|---|
| Language | Python 3.12 |
| Web application | FastAPI (ASGI) |
| Async HTTP | aiohttp |
| Hosting | Vercel Hobby (subject to plan limits and eligibility) |
| LLM provider | OpenRouter |
| Database | Supabase PostgreSQL |
| Repository and CI | GitHub |
| Tests | pytest |

## Local development

1. Create a virtual environment.
2. Install dependencies with `pip install -r requirements.txt`.
3. Run locally with `uvicorn app:app --reload`.
4. Check `/api/health` and `/api/health/ready`.

The Rubika webhook currently returns HTTP 501 intentionally. Do not configure a production Rubika webhook until the official request format and authentication behavior have been verified and the adapter is implemented.

## Deployment outline

1. Import this GitHub repository into Vercel.
2. Set required environment variables in Vercel Project Settings.
3. Deploy the FastAPI application.
4. Apply the reviewed SQL migration to a dedicated Nano AI Supabase project.
5. Configure the Rubika webhook only after the adapter and verification logic are complete.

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
