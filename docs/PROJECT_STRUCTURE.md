# Project Structure

This document describes the files currently present on the `main` branch. It is an implementation map, not a list of planned modules.

```text
NANO-BOT/
├── main.py
├── app/
│   ├── core/
│   │   └── config.py
│   ├── platforms/
│   │   ├── formatting.py
│   │   └── rubika.py
│   ├── providers/
│   │   └── openrouter.py
│   └── storage/
│       ├── memory_policy.py
│       ├── repositories.py
│       └── supabase.py
├── supabase/
│   └── migrations/
│       ├── 202612250001_init_nano_ai.sql
│       ├── 202612250002_memory_visibility.sql
│       └── 202612250003_backfill_persian_cpp_memory.sql
├── tests/
│   └── unit/
│       ├── test_config.py
│       ├── test_message_idempotency.py
│       ├── test_openrouter.py
│       └── test_webhook_flow.py
│       └── test_rubika_formatting.py
├── docs/
│   ├── ARCHITECTURE.md
│   ├── PROJECT_STRUCTURE.md
│   ├── ROADMAP.md
│   ├── CONFIGURATION.md
│   └── PRIVACY.md
├── .github/
│   └── workflows/
│       └── tests.yml
├── system_prompt.txt
├── requirements.txt
├── .python-version
├── .env.example
└── .gitignore
```

## Implemented modules

| Module | Responsibility |
|---|---|
| `main.py` | FastAPI routes, Rubika update orchestration, context assembly, runtime prompt loading, command handling |
| `system_prompt.txt` | Maintained base personality, creator attribution, privacy, and group behavior instructions loaded at runtime |
| `app/core/config.py` | Environment configuration and service readiness properties |
| `app/platforms/rubika.py` | Rubika Bot API HTTP client, message sending, chunk splitting, metadata rebasing, endpoint registration |
| `app/platforms/formatting.py` | Markdown-to-Rubika plain text and metadata conversion |
| `app/providers/openrouter.py` | OpenRouter Chat Completions, ordered model fallback, bounded retries, response parsing |
| `app/storage/supabase.py` | Async PostgREST client using server-only credentials |
| `app/storage/repositories.py` | User/chat persistence, message history, atomic incoming-event claims, command-safe idempotency, memory queries |
| `app/storage/memory_policy.py` | Natural-language remember extraction and conservative shared-memory classification |
| `supabase/migrations/` | Initial schema, memory visibility, targeted legacy-memory backfill |
| `tests/unit/` | Configuration, formatting, chunking, OpenRouter fallback, message idempotency, and selected memory-policy tests |
| `.github/workflows/tests.yml` | Runs pytest on pushes to main and pull requests |

## Known gaps

- There is no separate context-builder, memory-manager, conversation-manager, or smart-response-filter module yet.
- No integration-test suite is currently present.
- The configured message-retention value is not yet enforced by a scheduled cleanup process.
- The database has a group smart-mode flag, but no administrator-facing toggle workflow is implemented.
- Webhook processing uses an at-most-once claim. A durable outbox/recovery mechanism is not yet implemented for failures after a claim.

## Dependency direction

The current entrypoint coordinates platform, provider, and storage modules. Keep future business logic out of `main.py` by extracting focused services. Platform-specific request/response details should remain in `app/platforms/`; provider-specific details should remain in `app/providers/`; persistence policy should remain in `app/storage/`.

Never rely on process memory for durable sessions, memory, or webhook deduplication.
