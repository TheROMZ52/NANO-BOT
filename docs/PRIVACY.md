# Privacy and Group Response Policy

Nano AI processes message content to generate responses. Group processing must be transparent, limited, and controlled by the group administrator and platform permissions.

## Group activation and consent

- The per-chat `smart_mode_enabled` database flag defaults to false.
- Ordinary group messages are ignored while this flag is false.
- Explicit commands, the Nano prefix, and replies to a stored Nano AI message have separate activation paths.
- A complete administrator-authorized toggle workflow is not yet implemented.
- Do not enable delivery of ordinary group messages without authorized administrator approval and notice to group members.
- Never bypass Rubika's delivery settings or collect messages through hidden methods.

## Data minimization

- Process only fields needed to determine relevance and generate the requested response.
- Keep conversation history scoped to the sender and chat.
- Avoid storing every group message indefinitely.
- Long-term memory should contain only useful facts that the user explicitly asks to remember or that pass the narrow memory policy.
- Never store passwords, access tokens, API keys, or authentication secrets.
- The `MEMORY_RETENTION_DAYS` setting exists, but automatic deletion/retention enforcement is not currently implemented.

## Isolation

- Conversation history is scoped by platform, chat ID, and sender ID.
- Account memory is scoped by platform and sender account ID across that account's chats.
- Memory visibility has two levels: `private` and `shared`.
- Private memories and private-chat history are not loaded into group prompts.
- Group prompts query only shared memories belonging to the current sender.
- The shared-memory classifier uses narrow text rules; it is not a complete sensitive-data detector. Unclassified facts should default to private.
- Display names and usernames are unverified platform metadata and must not be treated as proof of real-world identity.
- Database queries and unique constraints enforce the intended record boundaries; integration tests for all isolation cases remain outstanding.

## User controls

Current private-chat commands:

- `/memory` — show a concise list of stored memories and their visibility.
- `/forget` — delete the user's long-term memories for the Rubika account.
- `/reset` — delete the user's long-term memories and their message history in the current chat.
- `/remember text` — explicitly store a memory; the application classifies it as shared or private.
- Natural-language remember requests beginning with supported phrases such as «یادت باشه ...» are also recognized in private chats.

These commands are blocked in group chats and should be used privately.

## Idempotency and delivery

Every eligible incoming message is atomically claimed using the unique `platform + chat_id + message_id` constraint before command handling, natural-language memory processing, or model calls. Duplicate deliveries are ignored. Command claims use a system-role placeholder and are not exposed as conversation history. This is at-most-once processing: if execution fails after claiming but before completing the operation, the webhook retry will be ignored. A durable outbox/recovery mechanism is still needed to close that failure window. This is a known reliability gap.

## Logging

Operational logs should record status and error categories without exposing message content, tokens, or authorization headers. Review all new log statements for secret and personal-data leakage.

## External processing

When OpenRouter is used, message content included in a model request is transmitted to that external provider. The deployment owner should review the provider's current privacy and data-handling terms and disclose this processing to users.
