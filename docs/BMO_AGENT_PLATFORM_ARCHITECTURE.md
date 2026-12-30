# BMO Agent Platform — Architecture and Delivery Plan

## Product definition

BMO is a phone-first AI agent operating environment, not a claim that one app can reproduce proprietary model weights or bypass provider limits. It composes available hosted APIs and compatible open-weight models through a provider adapter, then creates many independently configured agent instances from reusable templates. Agent count is software-configurable; actual concurrency is bounded by device/cloud compute, provider quotas, rate limits, and cost.

## Carry-forward decisions

- Android-first control surface; cloud backend does heavy work, with an offline-capable local shell and honest online/offline states.
- Linux-preferred backend architecture, Android 16 client, and future Windows access through the same API.
- Preserve Caesar as the central coordinator and Vegapunk as an independent review/research role; do not collapse their identities.
- Keep YouTube research read-only initially: daily collection, deduplication, summaries to Caesar, and success/failure alerts. Add Instagram/TikTok only through separate connectors later.
- Creator workflow covers strategy, public research, trend mapping, hooks, fact checking, scripts, storyboards, assets, video generation, frame quality checks, voiceover, captions/covers, scheduling proposals, comments/replies drafts, analytics, lessons, and iteration.
- Public publishing, replies, business outreach, financial actions, account changes, and source-code edits require explicit owner approval. No autonomous public posting.
- User credentials belong in a server-side encrypted secret vault or provider OAuth flow. Never place API keys in APKs, source control, logs, or chat. The app should retain only non-secret connection metadata and masked status.
- Prefer legitimate free tiers and open-source models when available; show license, hardware requirements, quota, and likely costs before activation. Never claim a free service is unlimited.
- No auto-download or auto-install of arbitrary model binaries or dependencies. Provision from reviewed, pinned manifests in isolated environments with integrity checks and resource limits.
- No financial trading or age-restricted monetization agents in the default catalog. For users under 18, external platform, payment, business, and creator account eligibility and guardian rules must be followed.

## Agent categories

1. Creator & UGC production (disclosed synthetic media; rights-cleared assets; no impersonation).
2. Creator research and audience insights (public sources, provenance, fact-checking).
3. Editing, design, thumbnails, captions, and accessibility.
4. Ecommerce/product research (no deceptive claims; no restricted goods).
5. Digital products and educational materials.
6. App, website, and software development.
7. Workflow and personal productivity automation.
8. Customer support knowledge assistant (draft-first; human review).
9. Market and competitor research (public data, no private scraping).
10. Small-business operations planning and analytics.

Each category template defines goals, allowed tools, a dependency manifest, connection requirements, approval policy, and resource profile. "Pre-installed" means a reproducible, pinned environment can be provisioned after review and consent; it does not mean arbitrary software is silently installed on the phone.

## Model interoperability

A provider adapter normalizes chat, structured output, image, audio, and video capabilities. The model router selects only models that actually advertise the required capability and license. BMO can imitate workflows and interface patterns, not copy proprietary model weights, private APIs, or protected services. Each model card must expose provider, model identifier, modality, license/terms, region, rate limits, cost/free quota, context limits, and data handling.

## Core services

- Identity and encrypted connection vault
- Caesar planner/coordinator and agent registry
- Model/provider router and capability catalog
- Sandboxed tool runner with per-agent allowlists
- Durable task queue, scheduler, retries, idempotency
- Shared searchable memory with per-agent and per-workspace isolation
- Audit log, approvals, policy engine, budget/quota controls
- UGC pipeline: research → brief → script → storyboard → rights check → media generation → voice/captions → render → frame/audio QA → owner review → approved export/publish action → analytics → lessons
- Observability: task state, errors, provider usage, latency, estimated cost, and health.

## Autonomy levels

- L0 Draft: propose plans and artifacts only.
- L1 Assisted: run approved read-only research and local processing.
- L2 Scoped automation: execute allowlisted reversible tasks within limits.
- L3 External action: disabled by default; each publish, send, spend, account change, or outreach action needs a distinct owner approval.
- Source-code self-modification always requires a prominent owner approval gate, tests, review, and rollback.

## Delivery stages

1. Agent registry, categories, manifests, and blueprint API (current foundation).
2. Secure profile/connection vault and model capability router.
3. Task queue, scheduler, per-agent memory, and sandboxed tool runtime.
4. UGC production orchestration with pluggable image/video/audio providers.
5. Mobile agent factory UI, monitoring, approvals, and installable Android package.
6. Multi-platform connectors, Windows client, and production hardening.

## Honest implementation status

The first foundation endpoint stores agent blueprints and returns provisioning manifests. It does not yet run agents, install dependencies, generate media, or connect accounts. Those require later worker, vault, provider, and UI stages.
