# Nano AI — System Architecture

## 1. Goals

Nano AI is a Rubika-based conversational assistant with a reusable provider/storage boundary. The current release targets Rubika only.

Primary requirements:

1. Receive supported private and group messages from Rubika.
2. Generate responses through OpenRouter.
3. Keep conversation history scoped by platform, chat, and sender.
4. Maintain account-level memories with explicit visibility.
5. Apply a maintained Persian-first system prompt.
6. Filter ordinary group messages and support explicit reply activation.
7. Deploy without a dedicated VPS using Vercel Functions and Supabase.

## 2. Hosting topology

```text
                    RUBIKA
                       |
                       v
              Rubika HTTPS Webhook
                       |
                       v
              Vercel Python Runtime
                 FastAPI / ASGI
                       |
             +---------+----------+
             |                    |
             v                    v
       OpenRouter API       Supabase PostgreSQL
       model inference      history / memory / settings
             |                    |
             +---------+----------+
                       |
                       v
               Rubika Bot API
                 outbound reply
```

Vercel Functions are request-driven, not a permanently running polling process. Webhook deliveries may be retried. The application must keep work bounded by the function duration and must not rely on process memory for durable state.

## 3. Current application components

- **FastAPI entrypoint (`main.py`):** routes, update orchestration, command handling, prompt construction, and persistence coordination.
- **Runtime prompt (`system_prompt.txt`):** maintained Persian-first behavior, tone, identity, privacy, and group-response instructions; loaded by `main.py` at request processing time.
- **Rubika adapter (`app/platforms/rubika.py`):** API calls, chat lookup, message sending, endpoint registration, chunk splitting, and metadata rebasing.
- **Formatting adapter (`app/platforms/formatting.py`):** supported Markdown conversion into plain text and Rubika metadata.
- **OpenRouter provider (`app/providers/openrouter.py`):** Chat Completions requests, model fallback, retry handling, and response normalization.
- **Storage client (`app/storage/supabase.py`):** async PostgREST requests.
- **Repositories (`app/storage/repositories.py`):** users, chats, messages, and memories.
- **Memory policy (`app/storage/memory_policy.py`):** explicit remember-request extraction and shared-profile classification.

A separate context builder, response-filter service, and memory lifecycle service are not yet extracted.

## 4. Rubika adapter and message flow

The adapter uses the Rubika Bot API client and normalizes the incoming update fields consumed by `main.py`: chat ID, sender ID/type, message ID, text, and optional reply-to message ID.

The application:

1. Rejects malformed, non-user, or empty incoming messages.
2. Resolves chat type and sender identity.
3. Checks group smart-mode state and explicit activation paths.
4. Atomically claims each eligible incoming message using the unique `platform + chat_id + message_id` constraint before any command or model side effect.
5. Uses a system-role placeholder for the claim, keeping command text out of conversation history.
6. Handles `/start`, private memory commands, and natural-language remember requests only after the claim succeeds.
7. Promotes ordinary messages from the placeholder to user history, then loads scoped history and permitted memory.
8. Builds the system instruction from `system_prompt.txt`, then appends verified owner status, display metadata, permitted memory, and group-specific context as applicable.
9. Calls OpenRouter and sends the response through Rubika.
10. Stores the assistant message ID when the send response provides one.

This is an at-most-once processing guard: duplicate deliveries are ignored after a successful claim. If a function crashes after claiming but before completing the side effect, an automatic retry will not repeat the operation; a durable outbox/recovery mechanism is a future reliability improvement.

## 5. Group response behavior

The `nano_chats.smart_mode_enabled` field defaults to false. When it is false, ordinary group messages are ignored. Explicit commands, the Nano prefix, and a reply to a stored Nano AI message can still activate processing.

The application uses a model response of `NO_REPLY` to suppress an unnecessary group answer. This is a post-model decision, not a cheap pre-filter: the main LLM may already have been called.

A complete administrator-authorized smart-mode toggle and group consent workflow is not currently implemented. Do not enable group-wide message delivery without administrator approval and member notice.

## 6. History and memory

### Conversation history

The intended session key is:

`platform + chat_id + user_id`

This keeps each sender's history separate inside a group and keeps different chats isolated. The message table also has a uniqueness constraint on `platform + chat_id + message_id`.

### Long-term account memory

Memories are keyed by platform and sender account ID, independent of chat. The current implementation supports:

- `private`: available to the user's private prompt only.
- `shared`: eligible for that sender's group prompt, subject to the application's classification policy.

Group prompt construction queries only shared memories for the current sender. It does not load that sender's private memory or private-chat history into the group prompt.

The classifier is rule-based and intentionally narrow; it is not a general-purpose privacy classifier. Sensitive or unclassified facts should remain private. User commands `/memory`, `/forget`, and `/reset` provide memory controls, with `/reset` also clearing the current chat's history.

## 7. Personality and context

The active runtime system prompt is loaded from the repository-root `system_prompt.txt` using a path relative to `main.py`. The prompt file is therefore part of the runtime artifact and must be included in deployments. The application appends verified owner identity, unverified display metadata, permitted memory, and group-specific instructions separately; these runtime additions are not substitutes for the maintained base prompt.

## 8. OpenRouter engine

The client calls:

`https://openrouter.ai/api/v1/chat/completions`

The primary model is configured by `OPENROUTER_MODEL`. Ordered fallback candidates are listed in [Configuration](CONFIGURATION.md). The client applies request timeouts, bounded retries for eligible 429 responses, response validation, and sanitized operational logging.

Provider availability, free-tier quotas, and routing can change independently of the application.

## 9. Reliability and operational limits

- Eligible incoming events are atomically claimed using the database uniqueness constraint before commands, natural-language memory handling, or model calls.
- A system-role placeholder is promoted to a user-history record only for ordinary conversational messages; command payloads are not added to conversation history.
- This is at-most-once processing, not guaranteed completion: a failure after claim can leave an event unprocessed until a future durable outbox/recovery mechanism is added.
- HTTP calls have configured timeouts.
- OpenRouter fallback and retry loops are bounded.
- The application does not use a durable background queue.
- `MEMORY_RETENTION_DAYS` is parsed but automatic retention cleanup is not implemented.
- Integration and load-test coverage remains incomplete.

For work that exceeds the Vercel function execution window, introduce a durable queue rather than an in-process background worker.

## 10. Security principles

- Keep Supabase service-role and provider credentials in server-side environment variables.
- Do not log message contents, tokens, or authorization headers.
- Keep private history and private memory out of group prompts.
- Treat display names as unverified metadata, not proof of identity.
- Require transparent administrator approval and member notice for group-wide processing.
- Test access boundaries and deletion behavior before release.
