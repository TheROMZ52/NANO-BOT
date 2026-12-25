# Planned Project Structure

This is the target structure for the first maintainable implementation. Empty modules should be created as milestones are implemented; this document does not claim that runtime code already exists.

```text
NANO-BOT/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── logging.py
│   │   └── lifecycle.py
│   ├── adapters/
│   │   └── rubika/
│   │       ├── __init__.py
│   │       ├── client.py
│   │       ├── webhook.py
│   │       ├── mapper.py
│   │       └── sender.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── health.py
│   │   └── routes.py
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
│   │   ├── conversation_manager.py
│   │   └── response_sender.py
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── repositories.py
│   │   └── migrations/
│   └── schemas/
│       ├── __init__.py
│       ├── messages.py
│       └── ai.py
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
├── docs/
│   ├── ARCHITECTURE.md
│   ├── PROJECT_STRUCTURE.md
│   ├── ROADMAP.md
│   ├── CONFIGURATION.md
│   └── PRIVACY.md
├── system_prompt.txt
├── .env.example
├── .gitignore
├── requirements.txt
├── Dockerfile
├── compose.yaml
└── README.md
```

## Module responsibilities

| Module | Responsibility |
|---|---|
| `core/config.py` | Load and validate environment configuration |
| `core/lifecycle.py` | Start and close HTTP/database/cache clients |
| `adapters/rubika/` | Rubika-specific receive/send integration |
| `api/` | Webhook and health routes |
| `ai/openrouter.py` | OpenRouter API client |
| `ai/prompts.py` | Load and compose personality prompts |
| `ai/context_builder.py` | Build safe model context |
| `services/response_filter.py` | Decide whether a group message needs a reply |
| `services/memory_manager.py` | Read, write, summarize, and reset user memory |
| `services/conversation_manager.py` | Maintain isolated chat sessions |
| `storage/` | PostgreSQL models and repositories |
| `schemas/` | Internal validated data structures |
| `tests/` | Unit and integration tests |

## Dependency direction

Keep dependencies flowing inward:

- Rubika adapter may call application services.
- Application services may call AI and storage interfaces.
- AI and storage modules must not import Rubika-specific code.
- Configuration is shared through injected settings, not scattered environment reads.
- No module should create a new HTTP session for every message; reuse managed async clients.
