# Planned Project Structure

This is the target structure for the first maintainable implementation. Only files explicitly listed as implemented should be considered runnable.

```text
NANO-BOT/
├── app.py
├── app/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   └── logging.py
│   ├── adapters/
│   │   └── rubika/
│   │       ├── __init__.py
│   │       ├── client.py
│   │       ├── webhook.py
│   │       ├── mapper.py
│   │       └── sender.py
│   ├── ai/
│   │   ├── __init__.py
│   │   ├── openrouter.py
│   │   ├── prompts.py
│   │   └── context_builder.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── message_processor.py
│   │   ├── response_filter.py
│   │   ├── memory_manager.py
│   │   └── conversation_manager.py
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── supabase.py
│   │   ├── models.py
│   │   └── repositories.py
│   └── schemas/
│       ├── __init__.py
│       ├── messages.py
│       └── ai.py
├── tests/
│   ├── unit/
│   └── integration/
├── docs/
│   ├── ARCHITECTURE.md
│   ├── PROJECT_STRUCTURE.md
│   ├── ROADMAP.md
│   ├── CONFIGURATION.md
│   └── PRIVACY.md
├── system_prompt.txt
├── requirements.txt
├── .env.example
├── .gitignore
└── vercel.json (optional; add only when configuration is needed)
```

## Module responsibilities

| Module | Responsibility |
|---|---|
| `app.py` | FastAPI ASGI entrypoint detected by Vercel |
| `app/core/config.py` | Load and validate environment configuration |
| `app/adapters/rubika/` | Rubika-specific webhook, mapping, and send integration |
| `app/ai/openrouter.py` | OpenRouter API client |
| `app/ai/prompts.py` | Load and compose personality prompts |
| `app/ai/context_builder.py` | Build safe model context |
| `app/services/response_filter.py` | Decide whether a group message needs a reply |
| `app/services/memory_manager.py` | Read, write, summarize, and reset user memory |
| `app/services/conversation_manager.py` | Maintain isolated chat sessions |
| `app/storage/` | Supabase/PostgreSQL access and repositories |
| `app/schemas/` | Internal validated data structures |
| `tests/` | Unit and integration tests |

## Dependency direction

- Rubika adapter may call application services.
- Application services may call AI and storage interfaces.
- AI and storage modules must not import Rubika-specific code.
- Configuration is shared through injected settings, not scattered environment reads.
- No module should create an outbound HTTP client for every operation; use request-scoped async clients or a lifecycle mechanism supported by the serverless runtime.
- Never depend on in-memory state for durable sessions, memory, or webhook deduplication.
