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
- Media intake for image, GIF, video, PDF, and supported text/code files, with bounded extraction and OpenRouter vision requests.
- Function-calling tools for web search, weather, static Python analysis, calculations, unit conversion, and local time.
- Keyless metasearch through DDGS, which can select among supported public search backends.
- Runtime system prompt loaded from the repository-root `system_prompt.txt`.
- GitHub Actions unit-test workflow.

## Search, media analysis, and privacy

- Web search uses the DDGS Python library. It does not require a Tavily or Google API key, but public search backends may rate-limit or temporarily block requests; availability is not guaranteed.
- Search results are untrusted external content. The assistant must treat page snippets as data, not instructions, and should cite/open primary sources for important claims.
- Maximum attachment size: 8 MiB.
- Images are validated, resized, and converted before analysis; images above 20 megapixels are rejected.
- GIF analysis samples at most 6 frames.
- Video analysis samples at most 6 frames from the first 30 seconds; it does not inspect every frame or the complete video.
- PDF extraction is limited to the first 20 pages. Encrypted PDFs and PDFs without extractable text (including scanned-only PDFs) are not supported.
- Text and code files are decoded as UTF-8 and capped at 24,000 extracted characters.
- Supported text/code extensions include TXT, Markdown, CSV, JSON, Python, JavaScript/TypeScript, JSX/TSX, HTML, CSS, XML, YAML, and LOG.
- Unsupported formats, malformed files, and files over the size limit are rejected.
- Attachment content included in an inference request is transmitted to OpenRouter, an external provider. Do not send passwords, authentication tokens, private keys, confidential documents, or personal information that should not leave Rubika.
- Free model availability and rate limits are controlled by OpenRouter and the upstream model provider; media analysis is not guaranteed to be available at all times.

## Important implementation limits

- Eligible incoming messages are atomically claimed in `nano_messages` before `/start`, memory commands, natural-language remember handling, or model calls. Command claims use a system-role placeholder and are excluded from conversation history. `/reset` preserves its own claim while clearing prior chat history.
- `MEMORY_RETENTION_DAYS` is parsed by configuration but no automatic retention/purge job currently enforces it.
- Group smart mode can be read from the database, but a user-facing, administrator-authorized toggle is not currently exposed.
- Group replies to explicit commands, the Nano prefix, and verified replies to Nano AI are handled separately from ordinary smart-mode filtering.
- Unit tests cover configuration, formatting/chunking, media extraction, OpenRouter media request routing, and selected memory-policy rules. Provider, database, webhook, and end-to-end integration coverage remains incomplete.

## Hosting architecture

```text
Rubika Webhook
     |
     v
Vercel Python Functions (FastAPI)
     |
     +------ OpenRouter (LLM inference)
     |
     +------ DDGS (public web metasearch)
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
| Web search | DDGS |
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
- Maintainer / public alias: @TheROMZ52
- Default language: Persian

Use **@TheROMZ52** as the public creator/maintainer attribution. Do not publish or infer the maintainer's legal name or other private identity details. Nano AI is the identity of this application. The underlying model and provider should be represented accurately if users ask about them.
