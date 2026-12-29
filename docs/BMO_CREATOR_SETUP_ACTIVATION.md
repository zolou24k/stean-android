# BMO Creator v1 — Setup, Test, and Activation

This guide defines the intended first-launch process for the YouTube-only creator edition. It is a readiness plan, not a claim that the production services are already connected.

## Target behavior

After one-time configuration, BMO should be able to plan, produce, quality-check, and upload YouTube videos using connected services and a scheduled/cloud worker. The app is the phone-first control panel; long video generation/rendering should run on a managed cloud worker, not rely on the Android app staying open.

## One-time setup the owner should complete inside the app

1. **Connect YouTube** using Google's OAuth consent flow. The app must never ask for or store a Google account password. Request the narrow upload scope needed for the feature. Show the selected channel and let the owner disconnect/revoke access.
2. **Configure AI/media providers** through a secure setup page. Provider API keys must be stored in a protected backend secret store, never in the Android APK, HTML assets, Git repository, logs, or chat. Provider choices, cost estimates, and usage caps must be visible before activation.
3. **Connect cloud production** to a private worker/storage account. Worker status, job logs, file retention, and cancel/retry controls should be exposed in BMO.
4. **Set channel rules**: format (long / Shorts / both), voice and style, topic exclusions, cadence, max daily spend, max video duration, and disclosure/rights checks.
5. **Run a test** using a generated short sample and an unlisted/private YouTube upload. Verify the correct channel, metadata, video processing, and link before allowing the normal release schedule.
6. **Choose activation mode**: test-only; generate and queue; or automatic upload/scheduling. Default should be test-only and the owner must deliberately enable a mode.
7. **Start Creator**. BMO should show the connected services, last successful test, spend cap, next scheduled run, and a visible pause/stop control.

## Automated production workflow

- Topic discovery/research using configured sources and permitted tools; record source notes and freshness.
- Idea scoring and BMO charter review. Decline or revise unsafe, misleading, low-originality, rights-risk, or low-value ideas.
- Original script, scene/shot list, storyboard, asset generation, narration, music/sound selection with licensing provenance.
- Render video and captions; create thumbnail/title/description/tags.
- Automated checks: file integrity, audio/video sync, black frames, caption alignment, claim/source checks, originality/rights checklist, and policy disclosures.
- Upload with resumable YouTube Data API upload; store upload ID/video ID, retries, and status. Poll processing status and alert on failure.
- Analytics loop uses channel metrics and audience retention to improve future concepts; never copy another creator's protected work or use fake engagement.

## Safety and operational gates

- No public upload until the owner has explicitly enabled automatic publishing after a successful test.
- Start with unlisted/private test output and a small spending cap.
- Keep a human override and pause/kill switch for queued jobs.
- Never upload synthetic/altered content without applying the platform's disclosure rules where required.
- Keep secrets out of client code and repo. OAuth tokens should be protected at rest and revocable.
- Never ask the owner to paste login credentials, QR codes, passwords, or OAuth tokens into chat.
- If the account or platform has age-based restrictions, honor them; do not bypass eligibility, verification, or guardian controls.

## Reality check for current repository build

Current implemented foundation: BMO Studio UI, format/style selectors, local production-brief generation and a non-executing queue, charter checklist, and architecture documentation.

Not yet implemented or verified: connected AI providers, cloud worker, media asset generation, video render pipeline, production QC services, YouTube OAuth, upload/status polling, analytics ingestion, billing/usage caps, or unattended automation. The app cannot be activated for real production until these are implemented, configured, and end-to-end tested.

## YouTube integration references

- OAuth authorization: https://developers.google.com/youtube/data/guides/authentication
- Upload method: https://developers.google.com/youtube/v3/docs/videos/insert
- Official resumable upload guide: https://developers.google.com/youtube/v3/guides/uploading_a_video
- Processing status: https://developers.google.com/youtube/v3/docs/videos
