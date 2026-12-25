# Nano AI

**Nano AI** is a Persian-first conversational AI bot for Rubika, powered by models available through OpenRouter.

The project is designed around a platform-independent AI core, per-user memory, configurable personality, and a privacy-aware smart group response system.

> Current status: documentation and project blueprint. Runtime implementation has not started yet.

## Planned capabilities

- Connect to OpenRouter using its OpenAI-compatible Chat Completions API.
- Support configurable model IDs without changing application code.
- Receive and send messages through a dedicated Rubika adapter.
- Maintain separate conversation sessions for each user and chat.
- Keep optional long-term user memories separate from raw chat history.
- Use a configurable Persian-first personality prompt.
- Decide whether a group message deserves a response instead of replying to every message.
- Provide health checks, structured logs, error handling, and deployment documentation.

## Architecture at a glance

```text
Rubika
  |
  v
Rubika Adapter
  |
  v
Message Processor
  |
  v
Smart Response Filter
  |
  +------ Memory Manager (PostgreSQL / optional Redis)
  |
  +------ Personality and Context Builder
  |
  v
OpenRouter AI Engine
  |
  v
Response Handler
  |
  v
Rubika
```

## Planned technology

| Area | Planned choice |
|---|---|
| Language | Python |
| Async HTTP and webhook server | aiohttp |
| Rubika integration | Isolated adapter using the supported Rubika Bot API |
| LLM provider | OpenRouter |
| Main database | PostgreSQL |
| Optional cache | Redis |
| HTTP client | aiohttp |
| Deployment | Docker |
| Tests | pytest and async test utilities |

The exact Rubika API methods and payloads must be verified against current official documentation before implementing the adapter.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Project structure](docs/PROJECT_STRUCTURE.md)
- [Roadmap](docs/ROADMAP.md)
- [Configuration reference](docs/CONFIGURATION.md)
- [Privacy and group behavior](docs/PRIVACY.md)

## Initial setup

The repository currently contains the project blueprint only. Installation and run commands will be added when the first executable version is implemented.

1. Read the architecture and privacy documents.
2. Create environment variables from `.env.example`.
3. Configure Rubika credentials and an OpenRouter API key privately.
4. Implement and test each milestone in the roadmap.

## Configuration safety

Never commit real API keys, bot tokens, database passwords, webhook secrets, or private user data. Use environment variables and keep local `.env` files out of Git.

## Project identity

- Name: Nano AI
- Maintainer / public alias: TheROMZ52
- Default language: Persian

Use **TheROMZ52** as the public creator/maintainer attribution. Do not publish or infer the maintainer's legal name or other private identity details. Nano AI is the identity of this application. The underlying model and provider should be represented accurately if users ask about them.
