# BMO Provider Hub — Free-First / Low-Setup Plan

## Goal
Make the first BMO AI session as close to one-tap as possible without pretending hosted providers are keyless, free forever, or already connected.

## Provider modes

### 1. Built-in offline fallback (no provider key)
Use a deterministic local fallback for app onboarding, task templates, checklists, and safe command handling when no model is connected. This is not a generative LLM and must be labeled offline helper, never AI model.

### 2. Self-hosted open-weight model (no third-party API key)
A backend operator may run a reviewed model server such as Ollama or another compatible local inference server and connect it through the custom OpenAI-compatible adapter. BMO can then use the model without a paid hosted API key. The backend still needs compute, storage, model download, and secure deployment; a phone-only installation may be too resource-constrained for larger models.

Before activation, display model name/source/license, RAM/VRAM/disk needs, download size/integrity, endpoint trust/data handling, context window, supported tasks, latency, limits, and operating cost.

Do not silently download or execute arbitrary model files. Require a reviewed/pinned model manifest, integrity check, resource limits, and owner consent before model download or server-side install.

### 3. Hosted free tiers (account/key may be required)
Provider profiles may include official hosted services with free quotas, but terms, limits, region availability, and account eligibility change. Never label a provider ready based only on its profile or a saved key. Mark it CONFIGURED until a harmless live test succeeds, then CONNECTED / TESTED. Show quota/cost warnings and never auto-upgrade or incur charges.

## Secret handling
- Never scrape, guess, reuse, or solicit someone else's API keys.
- Never put provider secrets in Android assets, source control, logs, screenshots, or chat.
- Keep secrets in the authenticated HTTPS backend vault or a provider's supported OAuth/credential flow.
- Provider metadata APIs must never return the raw secret.
- Clear credential entry fields after save and avoid storing raw keys in app preferences.

## Capability truthfulness
Chat-completions support does not mean native image, video, audio, embeddings, browser, tools, or file upload are supported. A model/provider is eligible for a task only when its tested capability manifest matches the task. Show DESIGNED, CONFIGURED, CONNECTED, EXECUTING, TESTED, and VERIFIED as distinct states.

## First-run UX target
1. App shows local/offline helper immediately.
2. A provider chooser presents self-hosted open model, eligible hosted free tier, and paid provider only as an explicitly labeled optional route.
3. Backend preflight checks HTTPS, auth, vault encryption, durable DB, model endpoint, model ID, and capability without printing secrets.
4. One harmless test prompt validates the actual provider.
5. Usage caps and billing warnings are visible before invoking hosted models.
6. External publishing, messages, purchases, account changes, deployment, and source edits remain separately approval-gated.

## Current status
This document describes the implementation target and safe operating rules. It is not evidence that a local model server, hosted account, provider key, production backend, or live model is connected.