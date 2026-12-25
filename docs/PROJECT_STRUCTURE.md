# Project Structure

This is the target structure for the first maintainable implementation. Files marked as implemented are committed; other modules remain planned.

```text
NANO-BOT/
├── main.py
├── app/
│   ├── core/
│   │   └── config.py
│   └── storage/
│       ├── supabase.py
│       └── repositories.py
├── supabase/
│   └── migrations/
│       └── 202612250001_init_nano_ai.sql
├── tests/
│   └── unit/
│       └── test_config.py
├── docs/
│   ├── ARCHITECTURE.md
│   ├── PROJECT_STRUCTURE.md
│   ├── ROADMAP.md
│   ├── CONFIGURATION.md
│   └── PRIVACY.md
├── system_prompt.txt
├── requirements.txt
├── .python-version
├── .env.example
└── .gitignore
```

## Implemented modules

| Module | Responsibility |
|---|---|
| `main.py` | FastAPI entrypoint (`main.py`) and health/readiness endpoints for Vercel |
| `app/core/config.py` | Read environment configuration without exposing secrets |
| `app/storage/supabase.py` | Async PostgREST client using server-only credentials |
| `app/storage/repositories.py` | Message-history and long-term-memory repository methods |
| `supabase/migrations/` | Initial PostgreSQL schema and access controls |
| `tests/unit/test_config.py` | Configuration tests |

## Planned modules

- `app/adapters/rubika/`: webhook verification, event mapping, and outbound message client.
- `app/ai/openrouter.py`: OpenRouter Chat Completions client.
- `app/ai/prompts.py`: personality prompt loader.
- `app/ai/context_builder.py`: safe context assembly.
- `app/services/response_filter.py`: smart group response decision.
- `app/services/memory_manager.py`: memory lifecycle and retention.
- `app/services/conversation_manager.py`: session isolation and history windows.
- `tests/integration/`: provider, database, and adapter integration tests.

## Dependency direction

- Rubika adapter may call application services.
- Application services may call AI and storage interfaces.
- AI and storage modules must not import Rubika-specific code.
- Configuration is shared through injected settings, not scattered environment reads.
- Never depend on in-memory state for durable sessions, memory, or webhook deduplication.
