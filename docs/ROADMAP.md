# Nano AI — Development Roadmap

This roadmap reflects the code currently present on `main`. A checked item means the corresponding implementation exists; it does not automatically mean every production scenario has passed integration testing.

## Phase 0 — Hosting foundation

- [x] Select Vercel Functions as the request-driven Python host.
- [x] Select Supabase PostgreSQL for persistent storage.
- [x] Add FastAPI entrypoint and health/readiness endpoints.
- [x] Add Python 3.12 runtime pin and GitHub Actions test workflow.
- [x] Add environment-based configuration.
- [ ] Add automated deployment smoke tests for production health endpoints.

## Phase 1 — Database foundation

- [x] Add async Supabase PostgREST client.
- [x] Add repositories for users, chats, messages, and memories.
- [x] Add initial PostgreSQL schema with RLS and server-only grants.
- [x] Add memory visibility migration (`private` / `shared`).
- [x] Add the targeted C++ profile-memory backfill migration.
- [ ] Add database integration tests for ownership, isolation, and deletion.
- [ ] Add backup/restore verification.

## Phase 2 — Rubika webhook and adapter

- [x] Add Rubika Bot API client for chat lookup, sending messages, and endpoint registration.
- [x] Add protected webhook route and event handling for supported incoming message updates.
- [x] Add atomic duplicate protection before commands, natural-memory actions, and ordinary message processing.
- [x] Add reply-to-Nano message detection using stored assistant message IDs.
- [x] Add text chunking and formatting metadata.
- [ ] Add integration tests using sanitized, verified Rubika webhook fixtures.
- [x] Add idempotency protection before command side effects as well as ordinary message processing.
- [ ] Re-verify the live Rubika API contract whenever the adapter is changed.

## Phase 3 — OpenRouter integration

- [x] Add async Chat Completions client.
- [x] Read API key, primary model, timeout, and output-token limit from environment.
- [x] Add ordered model fallback.
- [x] Add bounded retry handling for eligible 429 responses.
- [x] Add response validation and sanitized model/finish-reason logs.
- [ ] Add mocked unit tests for success, empty content, malformed responses, HTTP errors, 429 handling, and fallback order.
- [ ] Add production usage/cost monitoring where provider metadata allows.

## Phase 4 — Personality, context, and memory

- [x] Add Persian-first runtime system prompt.
- [x] Load the maintained base prompt from repository-root `system_prompt.txt` at runtime.
- [x] Add per-chat/per-user recent message history.
- [x] Add account-level memory with private/shared visibility.
- [x] Add natural-language memory capture for explicit remember requests.
- [x] Add private memory management commands.
- [x] Exclude private memories and private chat history from group prompts.
- [ ] Add automated tests for cross-user, cross-chat, and private-to-group isolation.
- [ ] Implement and test automatic retention enforcement for raw messages.
- [ ] Add a clear memory deletion confirmation and deletion audit path.

## Phase 5 — Group behavior

- [x] Add per-chat `smart_mode_enabled` database flag, defaulting to off.
- [x] Add verified reply-to-Nano activation.
- [x] Add prefix/command handling and LLM-based `NO_REPLY` suppression for group responses.
- [ ] Add an administrator-authorized command or control to enable/disable smart mode.
- [ ] Ensure all group processing paths obey the documented opt-in and member-notice policy.
- [ ] Add cooldowns and per-group rate limits.
- [ ] Add deterministic pre-filtering or a lightweight relevance classifier before main-model calls.
- [ ] Test false-positive, false-negative, and high-volume group scenarios.

## Phase 6 — Operations and release

- [x] Add health and readiness endpoints.
- [x] Add GitHub Actions unit-test workflow.
- [x] Add sanitized operational logging in the OpenRouter client.
- [ ] Add consistent structured logs and secret/message redaction across all adapters.
- [ ] Add webhook failure, latency, and provider fallback monitoring.
- [ ] Document retention enforcement, backup/restore, and incident response.
- [ ] Run security, integration, and load tests.
- [ ] Publish a versioned release with a tested rollback procedure.

## Current release assessment

The bot has a working webhook-to-model-to-Rubika response path and persistent memory/history components. The immediate engineering priorities are webhook/provider integration coverage, administrator-controlled group opt-in, and real retention enforcement. Webhook deduplication now covers eligible commands and ordinary messages; durable recovery after a claim but before completion remains a future outbox improvement.
