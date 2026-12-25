# Nano AI — Development Roadmap

The repository begins as a documented blueprint. Complete milestones in order and keep the default branch runnable after executable code is introduced.

## Phase 0 — Project foundation

- [ ] Confirm the current Rubika bot API and delivery mechanism from official documentation.
- [ ] Confirm repository default branch and Python runtime target.
- [ ] Add package metadata, dependencies, configuration loader, and logging.
- [ ] Add test and lint configuration.
- [ ] Add Docker development environment.

**Exit criteria:** application starts, configuration validation works, and health check responds.

## Phase 1 — OpenRouter integration

- [ ] Implement reusable async HTTP client.
- [ ] Read API key and model ID from environment.
- [ ] Implement Chat Completions request and response parsing.
- [ ] Add timeouts, bounded retries, and error mapping.
- [ ] Add mocked unit tests.
- [ ] Add token/usage and cost guardrails where provider metadata allows.

**Exit criteria:** a test command can send a prompt to the configured model without exposing credentials.

## Phase 2 — Rubika adapter

- [ ] Implement event receiver using verified Rubika API behavior.
- [ ] Normalize incoming private and group events.
- [ ] Implement outbound text messages.
- [ ] Validate webhook authenticity if supported by the platform.
- [ ] Add duplicate-event protection.
- [ ] Add adapter integration tests with mocked platform responses.

**Exit criteria:** private test message can be received and answered reliably.

## Phase 3 — Conversation memory

- [ ] Add PostgreSQL schema and migrations.
- [ ] Add user, chat, conversation, and message repositories.
- [ ] Use session key `platform + chat_id + user_id`.
- [ ] Add configurable history window.
- [ ] Add long-term memory records and explicit reset operation.
- [ ] Add isolation tests for multiple users and groups.

**Exit criteria:** two users never receive each other's conversation context.

## Phase 4 — Personality and context

- [ ] Add `system_prompt.txt` loader.
- [ ] Define Persian-first assistant identity and response style.
- [ ] Add context builder with token/history limits.
- [ ] Include only relevant memory and conversation context.
- [ ] Add prompt and context tests.

**Exit criteria:** personality remains consistent and context stays within configured limits.

## Phase 5 — Smart group responses

- [ ] Add per-group opt-in setting.
- [ ] Add direct mention and reply-to-bot detection when platform metadata supports it.
- [ ] Add deterministic relevance rules.
- [ ] Add lightweight semantic relevance classification.
- [ ] Add cooldown, rate limits, and duplicate reply protection.
- [ ] Add transparent group notice and admin disable control.
- [ ] Test false-positive and false-negative cases.

**Exit criteria:** the bot answers useful messages selectively and does not respond to every ordinary group message.

## Phase 6 — Operations and release

- [ ] Add structured logs and secret redaction.
- [ ] Add health and readiness checks.
- [ ] Add Docker image and Compose deployment.
- [ ] Document backup and restore.
- [ ] Document data retention and user memory reset.
- [ ] Run security, integration, and load tests.
- [ ] Publish a versioned release.

**Exit criteria:** reproducible deployment with documented configuration and rollback steps.

## Later ideas — Not part of the first release

- Additional messaging platform adapters.
- Admin dashboard.
- Per-group personality overrides.
- Model fallback chains.
- Semantic memory search.
- Background memory summarization.
- Usage analytics with privacy-preserving aggregation.

Do not implement later ideas before the first release is stable.
