# BMO Creator: six-milestone delivery plan

Last updated: 2026-12-29

This plan separates code that exists from integrations that still require credentials,
external services, or device testing. A passing CI build is not proof that a third-party
workflow is live.

## 1. Public research and trend discovery
- Existing: research-source provenance ledger; HTTPS/public-host validation; duplicate prevention; authenticated routes.
- Added in this milestone: bounded Google Trends US daily RSS adapter plus optional configured public YouTube channel RSS and Reddit community RSS feeds. The authenticated `/api/v1/creator/research/discover` endpoint can attach discovered URLs and metadata to a Creator job's provenance ledger, skips duplicates, and records an audit event.
- Feed setup: set `BMO_RESEARCH_FEED_URLS` to newline-separated HTTPS feed URLs. Only YouTube channel feeds (`youtube.com/feeds/videos.xml?channel_id=...`) and Reddit community feeds (`reddit.com/r/<community>/.rss`) are accepted; maximum eight feeds, bounded response sizes, timeouts, and redirects disabled.
- Added: heuristic source-quality ranking, a claim-support screening endpoint that screens for lexical overlap across distinct source hosts, and ranked research leads passed into script/storyboard generation. Every score and claim result is explicitly marked heuristic/unverified; it is not fact verification.
- Added: a GitHub Actions research workflow scheduled every six hours. It remains safely skipped until repository secrets `BMO_BACKEND_URL` and `BMO_AGENCY_API_TOKEN` are configured and the backend is deployed.
- Still required: platform-wide public video discovery, broader UGC sampling, real page retrieval and primary-source comparison, semantic contradiction detection, freshness policies, richer creator/video metadata, and provider quota/terms validation. Signals are not factual evidence.
- Not included: scraping private content, bypassing access controls, or treating popularity as truth.

## 2. Content production
- Existing: AI script/storyboard plan drafts through configured text providers.
- Still required: image/video provider adapters, TTS, licensed music/assets, render worker, ffmpeg/container runtime, durable media storage, progress tracking, previews, and failure recovery.
- Output must be a draft until reviewed; disclose synthetic media where appropriate.

## 3. Review and approval
- Existing: owner-decision gate and long-form review state; approval requires an output URI and positive long-form review.
- Still required: real Android preview UI, media integrity checks, explicit approval bound to the exact output hash/version, audit trail, rejection/revision flow, and accessibility/device tests.
- No unattended public publishing.

## 4. YouTube connection
- Existing: no live YouTube OAuth or upload adapter.
- Still required: Google OAuth consent flow, least-privilege scopes, encrypted token storage, refresh/revocation handling, channel identity confirmation, private-only upload adapter, processing verification, and owner approval before any visibility change.
- Never collect passwords or OAuth secrets in chat. Keep this integration disabled until its security and private-upload tests pass.

## 5. Audience and analytics
- Existing: no live YouTube comments or analytics ingestion.
- Still required: authorized API scopes, comment moderation and privacy controls, draft-only replies, analytics snapshots, retention/CTR/watch-time comparisons, rate-limit handling, and opt-in channel connection.
- No automatic replies, deletions, or public shout-outs.

## 6. Phone-first Android experience
- Existing: Android WebView shell and offline interface.
- Still required: connected backend screens for research, jobs, media preview, approval, OAuth status, analytics, notifications, and safe offline/online sync; Android background work and permission/battery testing.
- Cloud CI builds APKs; local signing and release distribution still need a user-controlled setup.

## Release gates
1. Unit and API tests pass.
2. Android build passes.
3. Provider readiness reports actual configured state, not assumed capability.
4. No public upload is enabled until OAuth, private test upload, processing verification, and per-video owner approval are verified.
5. Deliver APK, source archive, setup guide, and test report only after the corresponding artifacts exist.
