# BMO Autonomous AI Agency Builder — Architecture and Delivery Plan

Status: architecture baseline prepared after inspecting the existing BMO Android project. This is a design/plan document, not a live agency pipeline or proof of working integrations.

## Product objective

Extend BMO into an AI-assisted digital agency command center that can discover and research suitable businesses, qualify opportunities, generate individualized website concept demos, test and publish approved previews, prepare personalized outreach drafts, and track prospect/client workflow state.

The system must be transparent about sources, confidence, generated content, action status, and operating costs. Start with a safe, reviewable pipeline; automate repetitive preparation, not unsupervised public contact or commitments.

## Existing project inspection

Repository: `zolou24k/stean-android`
Branch inspected: `bmo-command-center-foundation`

Current verified architecture:
- Android app is a native Java shell containing a WebView.
- Main UI and most behavior live in `app/src/main/assets/offline.html`.
- `MainActivity.java` configures the WebView and app lifecycle.
- `SteanBridge.java` exposes selected native functions to JavaScript (local task queue persistence, speech recognition, server-start hook, and file saving).
- Local task records use Android SharedPreferences through the bridge, with browser localStorage fallback.
- The dashboard's Caesar, Vegapunk, MUSE SPARK, and SENTINEL panels are currently informational UI, not autonomous connected agents.
- Creator Lab is a local planning/draft workspace; actual AI provider, video engine, YouTube publishing, and scheduler integrations are not present.
- A Termux server-start intent exists, but this inspection does not establish that a backend is installed, running, or connected on the user's device.
- No relational database, worker queue, public preview-hosting service, business discovery provider, or email provider integration is currently established.

Preserve the existing Android experience. Add agency capabilities as a separate modular service and connect the app through documented APIs; do not replace the current UI wholesale.

## Proposed architecture

### Client
- Existing Android/WebView command center remains the primary mobile interface.
- Add an Agency workspace with pipeline dashboard, prospect search/filter, profile and source evidence, generated demo preview, test report, outreach draft, approval queue, activity feed, settings, and export.
- Clearly distinguish local/sample data, provider-connected results, queued jobs, successful external actions, and failures.

### Backend
- Separate service directory: `agency-backend/` (initial implementation target).
- REST API with versioned routes, request validation, authentication, per-user authorization, rate limits, and audit events.
- PostgreSQL as the durable relational store.
- Background worker/queue for discovery, verification, generation, testing, deployment, and provider sync; retry transient errors with bounded exponential backoff and idempotency keys.
- Provider adapters behind interfaces so search, LLM, hosting, browser testing, and email services can be replaced without rewriting business logic.
- Secrets stay in server-side environment/secrets storage. Never embed API keys, OAuth refresh tokens, mail credentials, or database passwords in APK, HTML, logs, or generated demos.
- Start with local development and mock adapters. Live hosting/provider setup and billing require explicit user configuration and review.

### Suggested modules and interfaces
1. **Discovery** — query approved search/business data sources; normalize records; deduplicate by domain, normalized business name, and location; retain source URL, retrieval time, and allowed-use notes.
2. **Verification** — compare independent public sources when available; record evidence and conflicts; separate verified facts from AI inference; confidence score must explain its inputs and never imply certainty.
3. **Qualification** — configurable fit criteria, website status/quality notes, service opportunity, and a reasoned score; user can inspect and override.
4. **Website Builder** — produce an isolated, responsive concept site from a business-specific brief; verified business facts only; mark unverified placeholders; avoid falsely implying client endorsement or an existing relationship.
5. **Demo Test Runner** — isolated browser tests for page load, navigation, links, mobile viewport, accessibility basics, image failures, form validation without sending messages, and performance; store test evidence and repair history.
6. **Preview Publisher** — publish only approved demos to a controlled hosting target; unique opaque URLs, no admin surface in public previews, no secrets or prospect data in page source, unpublish/expiry controls, and clear “independent concept demo—not commissioned or affiliated” disclosure.
7. **Outreach Drafts** — create one relevant draft per qualified prospect, based on sourced facts and actual demo; maintain draft/version history; no automatic bulk sending. Respect provider terms, applicable anti-spam/privacy rules, contact preferences, and opt-outs.
8. **Approval & Send** — human approval bound to exact draft, recipient, and demo URL; send through authorized provider only after approval; verify provider result before marking sent; log delivery state and errors.
9. **CRM & Analytics** — prospect/client stages, responses, follow-ups, duplicate prevention, source lineage, demo/test status, outreach state, cost usage, and exportable reports.
10. **Command Center** — pipeline counts, live job state, activity feed, error/retry view, approval queue, pause/stop switch, schedules, and provider status.

## Core data model (initial)

- `prospects`: id, normalized_name, business_name, industry, location, website_url, public_contact, stage, qualification_score, confidence, created_at, updated_at, duplicate_key.
- `sources`: id, prospect_id, source_url, source_type, retrieved_at, extracted_claims, verification_status, notes.
- `opportunities`: id, prospect_id, opportunity_summary, evidence, fit_score, review_state.
- `demo_sites`: id, prospect_id, project_version, generated_files_ref, preview_url, disclosure_state, publish_state, created_at.
- `test_runs`: id, demo_site_id, test_suite_version, result, findings, repairs, timestamp.
- `outreach_drafts`: id, prospect_id, demo_site_id, recipient, subject, body, version, approval_state, send_state, provider_message_id.
- `jobs`: id, job_type, entity_id, state, attempts, idempotency_key, error_summary, timestamps.
- `audit_events`: id, actor, action, target, permission/approval reference, result, timestamp.
- `provider_connections`: provider type, status, scopes, secret reference (never secret value), last checked.

Use migrations, foreign keys, tenant/user ownership, and retention controls. Avoid collecting personal information beyond what is needed for a legitimate business contact.

## Workflow state machine

`DISCOVERED → VERIFYING → VERIFIED / NEEDS_REVIEW → QUALIFIED / REJECTED → BUILD_QUEUED → BUILT → TESTING → TEST_PASSED / TEST_FAILED → PREVIEW_PENDING_APPROVAL → PUBLISHED → DRAFT_PENDING_APPROVAL → APPROVED_TO_SEND → SENT → REPLIED / CLOSED`

Any step can enter `FAILED`, `PAUSED`, or `NEEDS_HUMAN_REVIEW`. State changes must be explicit, logged, and idempotent. No later stage should silently treat a failed or unverified earlier stage as successful.

## Privacy, trust, and abuse safeguards

- Use only permitted public sources or authorized APIs; follow terms, robots/access controls, rate limits, and data-use restrictions. Do not bypass logins, paywalls, blocks, or anti-bot measures.
- Never invent a business, owner/contact name, email, service, address, review, claim, or verification result.
- Prefer business-published contact channels; minimize personal data and retain source/provenance.
- Generated demo is clearly labeled as a concept independently prepared by BMO; do not claim the business requested it or use deceptive endorsement.
- Do not copy protected website text, logos, photography, or design assets without permission. Use licensed assets or clearly marked placeholders.
- Contact drafts are individually relevant and reviewable. Enforce opt-out suppression, duplicate/contact frequency limits, and no indiscriminate bulk outreach.
- Human approval required before public demo publication and every first/live email send; do not auto-negotiate, sign, promise delivery, or spend money.
- Provide pause/stop, revoke integrations, delete/export data, and rollback/unpublish controls.
- Log outcomes, not secret values. Protect prospect/customer data and isolate workspaces if multiple clients are supported.

## Implementation milestones

### M0 — Architecture and safety baseline
- This document, existing-code inventory, state machine, interfaces, risk and test plan.

### M1 — Backend skeleton and durable records
- Add isolated backend package, API health/version endpoints, database schema/migrations, authentication placeholder suitable for local development, audit log, job model, and mock provider interfaces.
- Add automated unit/integration tests; use synthetic sample prospects only.
- Do not yet perform internet discovery, publish demos, or send mail.

### M2 — Command center connection
- Add Agency dashboard to existing WebView with API status, prospect list/detail, job activity, filters, and approval queue.
- Verify native app continues to launch and existing features remain intact.

### M3 — Discovery and verification providers
- Add one compliant provider at a time, source provenance, deduplication, bounded jobs, failure/retry handling, and sample-based test coverage.
- Review provider terms, privacy, and cost before enabling live queries.

### M4 — Website generation and test sandbox
- Build site-generation adapter and isolated preview/test runner.
- Test mobile layout, links, accessibility, performance, and safe forms.
- Use mock businesses until quality and security tests pass.

### M5 — Approved preview publishing
- Add controlled hosting adapter, unique public links, disclosure, access separation, expiry/unpublish, and explicit publish approval.

### M6 — Outreach drafts and authorized email
- Add draft generation, exact-content approval, email provider OAuth, opt-out/suppression, send confirmation, and response tracking.
- Begin with draft-only mode; require explicit activation before any live send.

### M7 — End-to-end validation and limited pilot
- Three complete synthetic dry runs, including duplicate, conflicting source, malformed site, broken links, provider timeout, retry, unauthorized send, and stop-switch scenarios.
- Then a small user-reviewed pilot. No “production-ready” claim until reliability, security, provider terms, privacy, and operating costs have been reviewed.

## Testing and release gates

- Unit tests for normalization, deduplication, evidence tracking, scoring, state transitions, idempotency, and approval checks.
- Integration tests with mock search, LLM, hosting, browser, and email providers.
- End-to-end tests for all workflow stages using synthetic businesses and fake recipients.
- Security tests for authentication, authorization, tenant isolation, injection, unsafe generated HTML, secret leakage, public preview isolation, and approval bypass.
- Operational tests for worker restart, retry limits, dead-letter state, pause/stop, migrations, export, and restore.
- Android UI smoke tests plus a real-device check before release.
- Report each test as passed, failed, skipped, or not run. Never present mock tests as live-provider or device tests.

## Open blockers before live use

- Choose and authorize business discovery/search data source.
- Choose AI research and website generation provider/model and define usage budget.
- Select secure backend hosting, database, and worker environment.
- Configure approved preview hosting and domain/subdomain.
- Configure authorized email provider and OAuth redirect/client settings.
- Review applicable privacy, outreach, and business requirements.
- Decide prospect retention, demo expiry, contact limits, and approval policy.
- Confirm integration scopes and costs; no live paid service until owner explicitly approves.

## Current truth

This plan is not an implementation. Existing BMO does not yet discover businesses, verify them with sources, generate hosted custom demos, test those demos, send email, or track replies. Each capability must be implemented, tested, connected, and evidenced before it is marked working.
