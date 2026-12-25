# Nano AI — Development Roadmap

The repository starts with a hosting scaffold and project blueprint. Complete milestones in order and keep the default branch deployable as features are added.

## Phase 0 — Hosting foundation

- [x] Select Vercel as the serverless Python host.
- [x] Select Supabase PostgreSQL for persistent storage.
- [x] Add a FastAPI entrypoint and health endpoint.
- [ ] Link the GitHub repository to the Vercel project.
- [ ] Configure environment variables in Vercel and Supabase.
- [ ] Add automated tests and verify a production build.

**Exit criteria:** Vercel serves the health endpoint successfully without exposing secrets.

## Phase 1 — Rubika webhook

- [ ] Confirm the current official Rubika Bot API and webhook delivery contract.
- [ ] Implement webhook authenticity validation if officially supported.
- [ ] Normalize incoming private and group events.
- [ ] Implement outbound text messages.
- [ ] Add duplicate-event protection in PostgreSQL.
- [ ] Add adapter tests using verified example payloads.

**Exit criteria:** a private test message can be received and answered reliably.

## Phase 2 — OpenRouter integration

- [ ] Implement reusable async HTTP client.
- [ ] Read API key and model ID from environment.
- [ ] Implement Chat Completions request and response parsing.
- [ ] Add timeouts, bounded retries, and error mapping.
- [ ] Add mocked unit tests.
- [ ] Add usage and cost guardrails where provider metadata allows.

**Exit criteria:** a test command can send a prompt to the configured model without exposing credentials.

## Phase 3 — Supabase persistence and memory

- [ ] Design PostgreSQL schema and migrations.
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
