# Nano AI — System Architecture

## 1. Goals

Nano AI is a Rubika-based conversational assistant with a reusable AI core. The first release targets Rubika, while keeping platform-specific code isolated so other adapters can be added later.

Primary requirements:

1. Receive private and group messages from Rubika.
2. Generate responses through OpenRouter.
3. Keep conversation context isolated by user and chat.
4. Maintain optional long-term memories for each user.
5. Apply a configurable personality prompt.
6. Use a smart group filter to avoid unnecessary replies.
7. Provide reliable error handling, observability, and privacy controls.

## 2. High-level components

```text
                    RUBIKA
                       |
                       v
              +------------------+
              | Rubika Adapter   |
              | receive / send   |
              +------------------+
                       |
                       v
              +------------------+
              | Message Processor|
              | normalize event  |
              +------------------+
                       |
                       v
              +------------------+
              | Smart Response   |
              | Filter           |
              +------------------+
                       |
             +---------+----------+
             |                    |
             v                    v
      +--------------+    +------------------+
      | Memory       |    | Context Builder  |
      | Manager      |    | + Personality    |
      +--------------+    +------------------+
             |                    |
             +---------+----------+
                       |
                       v
              +------------------+
              | OpenRouter Engine|
              | Chat Completions |
              +------------------+
                       |
                       v
              +------------------+
              | Response Handler|
              +------------------+
                       |
                       v
                    RUBIKA
```

## 3. Rubika adapter

Responsibilities:

- Receive updates using a currently supported Rubika delivery method.
- Normalize platform-specific events into an internal message format.
- Extract chat ID, sender ID, message ID, timestamp, text, reply metadata, and group/private context when available.
- Send text responses and handle platform errors and rate limits.
- Keep Rubika-specific request and response schemas out of the AI core.

The adapter must be implemented against current official Rubika documentation. Do not assume Telegram-compatible methods or payloads.

### Normalized message model

A normalized event should contain fields equivalent to:

- `platform`
- `chat_id`
- `user_id`
- `message_id`
- `text`
- `timestamp`
- `chat_type`
- `reply_to_message_id` (optional)
- `is_bot_mentioned` (optional, if supported)

Only fields actually supplied by the platform should be populated.

## 4. Smart response filter

The filter decides whether a group message should be passed to the LLM.

Suggested decision sequence:

1. Ignore messages authored by the bot itself.
2. Ignore duplicate event IDs.
3. Check whether smart replies are enabled for the group.
4. Always consider direct messages and explicit bot mentions.
5. Detect replies to a previous Nano AI message when reply metadata is available.
6. For ordinary group messages, use lightweight relevance rules and recent conversation context.
7. If confidence is low, stay silent.
8. Apply cooldowns and per-group rate limits.

The first implementation should use deterministic rules plus a lightweight relevance classifier. Calling the main LLM for every group message is not the default because it increases cost and can make the bot noisy.

The filter must not attempt to secretly collect messages. Group administrators should explicitly enable the feature, and group members should be informed that messages may be processed by an external AI provider.

## 5. Memory architecture

Memory has two distinct layers.

### Conversation history

Stores recent messages needed to maintain continuity. Session key:

`platform + chat_id + user_id`

This prevents conversations from different users or chats from being mixed.

### Long-term user memory

Stores concise, useful facts explicitly shared by a user or safely extracted from their interactions. It is separate from raw message history.

Memory requirements:

- Each user can inspect, reset, or request deletion of their stored memory.
- Do not infer sensitive personal attributes.
- Do not store secrets, passwords, API keys, or authentication tokens.
- Apply retention limits to raw message history.
- Keep group conversation context separate from private conversation context.
- Use database constraints and access checks to prevent cross-user data leakage.

### Storage roles

- PostgreSQL: authoritative storage for users, chats, messages, memories, and settings.
- Redis: optional cache, short-lived context, cooldowns, and deduplication keys.

Redis is not the source of truth.

## 6. Personality and context builder

The system prompt lives in `system_prompt.txt` and is loaded by the personality service.

The context builder assembles:

1. System prompt.
2. Relevant long-term memory, if any.
3. Recent conversation history.
4. Current message.
5. Relevant group context, only when needed and permitted.

Apply a configurable context window and token budget. Never send unrelated users' private conversations as context.

## 7. OpenRouter engine

Use the OpenRouter Chat Completions endpoint:

`https://openrouter.ai/api/v1/chat/completions`

The model ID is configuration, not a hard-coded constant.

The engine is responsible for:

- Authorization using a server-side API key.
- Sending system, history, and current user messages.
- Applying request timeouts.
- Handling HTTP errors, provider errors, rate limits, and malformed responses.
- Returning a normalized assistant response.
- Recording usage metadata when available.
- Enforcing application-level limits before sending requests.

Do not expose provider keys to Rubika users or commit them to the repository.

## 8. Reliability

- Async I/O for network and database operations.
- Request timeouts and bounded retries for transient errors.
- No infinite retry loops.
- Deduplicate incoming events using platform and message identifiers.
- Avoid sending duplicate responses after webhook retries.
- Structured logs with secrets and message contents redacted by default.
- Health endpoint for service and dependency status.
- Graceful shutdown and database connection cleanup.

## 9. Deployment

Initial target: one Dockerized service containing the aiohttp webhook server and bot worker. PostgreSQL is required for persistent data. Redis is optional.

A later scale-out design may separate webhook ingestion, message processing, and outbound delivery into workers backed by a queue. Do not introduce distributed infrastructure until usage requires it.

## 10. Design principles

- Platform adapter is separate from AI logic.
- Provider integration is replaceable.
- Configuration is externalized.
- Privacy and data isolation are enforced by design.
- All group participation behavior is transparent and administrator-controlled.
- Tests verify behavior before deployment.
