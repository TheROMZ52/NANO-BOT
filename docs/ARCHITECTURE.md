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
7. Deploy without a dedicated VPS using Vercel Functions and Supabase.

## 2. Hosting topology

```text
                    RUBIKA
                       |
                       v
              Rubika Webhook (HTTPS)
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

Vercel Functions are request-driven. They are not a permanently running polling process. The application must acknowledge webhook deliveries promptly, be safe under retries, and avoid relying on in-memory state between invocations. Durable work must be stored in PostgreSQL or an explicitly configured queue.

## 3. Application components

- **FastAPI entrypoint:** exposes health and Rubika webhook routes.
- **Rubika adapter:** verifies and normalizes platform events, and sends replies.
- **Message processor:** coordinates filtering, context, model calls, and persistence.
- **Smart response filter:** decides whether a group message merits a reply.
- **Memory manager:** manages user memory and conversation history.
- **Context builder:** assembles permitted history and personality context.
- **OpenRouter client:** calls the configured model.
- **Supabase repository:** persists data in PostgreSQL.

Keep platform and provider integrations behind interfaces so they can be replaced independently.

## 4. Rubika adapter

Responsibilities:

- Receive updates using a currently supported Rubika webhook mechanism.
- Validate webhook authenticity using the official mechanism, if provided.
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

## 5. Smart response filter

The filter decides whether a group message should be passed to the LLM.

Suggested decision sequence:

1. Ignore messages authored by the bot itself.
2. Ignore duplicate event IDs.
3. Check whether smart replies are enabled for the group.
4. Always consider direct messages and explicit bot mentions.
5. Detect replies to a previous Nano AI message when reply metadata is available.
6. For ordinary group messages, use lightweight relevance rules and recent permitted group context.
7. If confidence is low, stay silent.
8. Apply cooldowns and per-group rate limits.

The first implementation should use deterministic rules plus a lightweight relevance classifier. Calling the main LLM for every group message is not the default because it increases cost and can make the bot noisy.

The filter must not attempt to secretly collect messages. Group administrators should explicitly enable the feature, and group members should be informed that messages may be processed by an external AI provider.

## 6. Memory architecture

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

- **Supabase PostgreSQL:** authoritative storage for users, chats, messages, memories, and settings.
- **Vercel runtime memory:** temporary request-local data only; never the source of truth.
- **Redis:** not required for the initial release. Add a managed cache only if measured load requires it.

Use a server-side Supabase credential only in Vercel environment variables. Never expose a service-role key to client-side code or commit it to Git.

## 7. Personality and context builder

The system prompt lives in `system_prompt.txt` and is loaded by the personality service.

The context builder assembles:

1. System prompt.
2. Relevant long-term memory, if any.
3. Recent conversation history.
4. Current message.
5. Relevant group context, only when needed and permitted.

Apply a configurable context window and token budget. Never send unrelated users' private conversations as context.

## 8. OpenRouter engine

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

## 9. Serverless reliability

- Treat every webhook delivery as potentially duplicated.
- Persist an event/idempotency key before processing.
- Keep request-scoped state local to the request.
- Do not rely on background tasks that continue after a function response.
- Use bounded timeouts and retries; retry only operations safe to repeat.
- Keep processing within the configured Vercel function duration.
- For longer jobs, introduce a durable queue rather than an in-process worker.
- Redact credentials and message contents from logs by default.
- Expose a health endpoint that does not leak secrets or internal connection details.

## 10. Deployment

Initial hosting target:

- Vercel Hobby for the FastAPI Python application, subject to current plan eligibility, usage limits, and function-duration limits.
- Supabase Free for PostgreSQL, subject to database size, inactivity, and service limits.
- OpenRouter for model access; model pricing and free-tier availability are separate from hosting costs.

There is no dedicated VPS and no always-on polling worker in this design. Configure the Rubika webhook only after its official delivery and verification requirements have been confirmed.

## 11. Design principles

- Platform adapter is separate from AI logic.
- Provider integration is replaceable.
- Configuration is externalized.
- Privacy and data isolation are enforced by design.
- All group participation behavior is transparent and administrator-controlled.
- Tests verify behavior before deployment.
