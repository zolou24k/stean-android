# YouTube Creator Pipeline — Implementation Plan and Connection Checklist

Updated: 2026-12-29
Priority: our own YouTube channel first. YouTube channel content and UGC ad services for businesses are separate products. Do not send channel videos to businesses or connect TikTok, Instagram, stores, or outreach until this pipeline is proven.

## Current implementation

- Android Creator Lab already generates a local idea/script-outline package and stores a production checklist in BMO's existing task queue.
- Added authenticated backend API routes:
  - `POST /api/v1/creator/jobs` creates an idempotent Creator Lab production request.
  - `GET /api/v1/creator/jobs` lists saved requests and can filter by state.
- Creator job records persist topic, content lane, format, audience, target duration, state/stage, script placeholder, output URI, Vegapunk review/recommendation, owner decision, publishing approval, provider result, and creation time.\n- Long-form requests require at least 900 seconds (15 minutes); 1,200 seconds (20 minutes) is the normal target. Shorts have a short-form duration cap.\n- Every Short requires the owner's own watch-and-approve decision before publishing.\n- Long-form videos require Vegapunk review first; even a positive recommendation does not publish until the owner watches and approves.
- Backend audit trail records when a Creator Lab request is queued.
- Automated tests cover queue creation, duplicate idempotency keys, listing, format validation, and the required no-publish/no-render initial state.
- Queue is a real backend record, but not yet a production worker. It does not call an LLM, render a video, authorize a YouTube channel, upload, schedule, or read analytics.

## Intended end-to-end pipeline

`IDEA → ORIGINAL SCRIPT → ASSETS/NARRATION → RENDER → QC → (SHORT: OWNER WATCH/APPROVAL | LONG: VEGAPUNK REVIEW → OWNER WATCH/APPROVAL) → YOUTUBE AUTH → UPLOAD/SCHEDULE → ANALYTICS`

Each stage should produce a durable artifact and an audit event. Failures should be visible and retry-safe. A queued job is never counted as generated, rendered, uploaded, or monetized.

## Next build milestones

1. Add a bounded worker with a stage/state machine, retries, idempotency, job history, and stop/cancel support.
2. Connect one approved text-generation provider through server-side secrets. Generate full original scripts, metadata, scene plans, and captions; persist provider/model/cost/usage metadata and errors.
3. Add one video renderer using licensed/original visual assets, approved narration, captions, and a vertical 9:16 export profile for Shorts. Keep source files and final render attached to each job.
4. Add automatic quality gates: script completeness, audio/video duration, caption alignment, content safety, factual review where needed, rights/source checks, and duplicate similarity checks.
5. Add a phone-first review room: Shorts must be played for the owner before approve/reject/edit; long-form videos go to Vegapunk for a documented review and recommendation, then to the owner for full playback and final approve/reject/edit. A positive Vegapunk rating alone never publishes. Keep audit history and don't advance to publishing until the owner decision is recorded.
6. Add YouTube OAuth through a server-side callback flow. Keep client secrets and refresh tokens off the Android APK/WebView; use least privilege and revoke/refresh securely. Show connected channel identity and permissions.
7. Begin with private/unlisted test upload to the user's authorized channel; verify returned YouTube video ID and status before showing upload success. Scheduling and public release remain a separate explicit approval.
8. Connect channel analytics only after OAuth and real upload test. Track actual views, watch time/retention, subscribers, click-through rate when available, publish status, and revenue only if the account/API makes it available.
9. Add limited scheduled runs, daily caps, pause/stop controls, error alerts, and duplicate detection only after end-to-end tests pass.

## User connection steps (when app build reaches account-connect stage)

- Confirm the target YouTube channel and its owner/authorized manager. Account eligibility and any required parent/guardian/business support must be handled honestly under Google's and YouTube's current rules.
- Create/select a Google Cloud project; enable YouTube Data API v3; configure OAuth consent and the permitted test users; create OAuth client credentials for the hosted backend's redirect URI.
- Store client secret and refresh token only in a secure backend secret store. Never paste them into BMO chat, commit them to GitHub, or put them in the APK.
- In BMO, open Creator Lab → Connect YouTube → sign in at Google's consent page → review channel and scopes → authorize → return to BMO.
- Verify channel name, connection status, and token refresh; upload a private test; inspect it in YouTube Studio; then approve the separate public/scheduled publishing switch.
- Keep AI generation, video rendering, OAuth/upload, and analytics provider status clearly labeled LIVE only after successful real tests.

## Content and review policy\n\n- Our own channel: original UGC-style Shorts plus long-form videos of at least 15 minutes, targeting 20 minutes.\n- Shorts: BMO presents the rendered final video to the owner; no upload until the owner explicitly approves after watching.\n- Long-form: Vegapunk reviews the full finished video and records strengths, issues, factual/rights checks, and a publish recommendation. BMO then presents the video to the owner. Owner approval remains mandatory.\n- Caesar can research and organize ideas, but is not the long-video reviewer or final publisher. The user's specified long-form reviewer is Vegapunk.\n- Rejecting a video stops publication and records the reason; revisions create a new version to review.\n- Future business UGC ad production is a separate pipeline and must not mix its deliverables into the channel's upload queue.\n\n## Monetization reality check

A generated video or an upload does not itself earn money. YouTube monetization requires eligibility, channel compliance, original/value-added content, audience thresholds and review under current YouTube Partner Program rules. Repetitive low-effort mass-generated content may fail monetization review. Treat revenue as zero until YouTube Studio confirms eligible monetization and actual earnings. Optimize for original, watchable content and audience retention, not notification count or upload volume.
