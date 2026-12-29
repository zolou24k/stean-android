# BMO Creator: six-milestone delivery plan

Last updated: 2026-12-29

This plan separates code that exists from integrations that still require credentials,
external services, or device testing. A passing CI build is not proof that a third-party
workflow is live.

## 1. Public research and trend discovery
- Existing: research-source provenance ledger; HTTPS/public-host validation; duplicate prevention; authenticated routes.
- Added in this milestone: bounded Google Trends US daily RSS adapter. Trend entries are signals, not factual sources.
- Still required: multi-source web/video/UGC adapters, source-quality scoring, fact cross-checks, freshness windows, rate limits, creator/video metadata, and tests against provider terms and quotas.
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
