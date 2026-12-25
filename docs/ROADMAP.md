# Nano AI — Development Roadmap

Complete milestones in order and keep the default branch deployable as features are added.

## Phase 0 — Hosting foundation

- [x] Select Vercel as the serverless Python host.
- [x] Select Supabase PostgreSQL for persistent storage.
- [x] Add a FastAPI entrypoint and health/readiness endpoints.
- [x] Link the GitHub repository to the Vercel project.
- [x] Add a Python 3.12 runtime pin.
- [ ] Configure production environment variables.
- [ ] Verify production health endpoints after configuration.

**Exit criteria:** Vercel serves the health endpoint successfully without exposing secrets.

## Phase 1 — Database foundation

- [x] Add async Supabase PostgREST client.
- [x] Add initial message and memory repository methods.
- [x] Add initial SQL schema with RLS and server-only grants.
- [ ] Select or create a dedicated Nano AI Supabase project.
- [ ] Apply the migration and verify tables and access controls.
- [ ] Add database integration tests.

**Exit criteria:** a production database connection can safely persist and retrieve test records.

## Phase 2 — Rubika webhook

- [ ] Confirm the current official Rubika Bot API and webhook delivery contract.
- [ ] Implement webhook authenticity validation if officially supported.
- [ ] Normalize incoming private and group events.
- [ ] Implement outbound text messages.
- [ ] Add duplicate-event protection in PostgreSQL.
- [ ] Add adapter tests using verified example payloads.

**Exit criteria:** a private test message can be received and answered reliably.

## Phase 3 — OpenRouter integration

- [ ] Implement reusable async HTTP client.
- [ ] Read API key and model ID from environment.
- [ ] Implement Chat Completions request and response parsing.
- [ ] Add timeouts, bounded retries, and error mapping.
- [ ] Add mocked unit tests.
- [ ] Add usage and cost guardrails where provider metadata allows.

**Exit criteria:** a test command can send a prompt to the configured model without exposing credentials.

## Phase 4 — Personality, context, and memory

- [ ] Add `system_prompt.txt` loader.
- [ ] Define Persian-first assistant identity and response style.
- [ ] Add context builder with token/history limits.
- [ ] Include only relevant memory and conversation context.
- [ ] Add explicit memory reset and retention operations.
- [ ] Add isolation tests for multiple users and groups.

**Exit criteria:** personality remains consistent and context stays within limits without mixing users.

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
