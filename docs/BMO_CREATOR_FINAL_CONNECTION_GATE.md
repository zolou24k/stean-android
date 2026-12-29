# BMO Creator pipeline: implementation status and final connection gate

This is the authoritative handoff checklist for getting from the current Creator Lab foundation to the first owner-approved YouTube upload.

## Implemented in the repository
- Creator job queue and persistent draft records.
- Text script/storyboard plan generation through configured OpenAI-compatible providers.
- Provider priority/failover for text planning.
- Explicit owner approval gate in the Creator job state machine; long-form review requires a rendered output and a positive review.
- Authenticated, secret-safe readiness preflight at `GET /api/v1/creator/readiness`.
- GitHub Actions backend tests and Android APK build workflow.

## Not implemented / not verified yet
1. Research adapters: scheduled public trend/UGC discovery, source URL/date capture, factual claim verification, and originality safeguards.
2. Media generation: image/video provider adapters, narration/TTS, licensed music/SFX handling, and a renderer that assembles and exports an actual playable MP4.
3. Durable media storage and secure preview delivery.
4. YouTube OAuth web flow, callback/state/PKCE protections, encrypted refresh-token storage, and channel identity confirmation.
5. YouTube upload integration, resumable uploads, private-by-default visibility, upload processing checks, and final URL capture.
6. Comments/replies ingestion and safe audience suggestion extraction.
7. Analytics snapshots, format-aware performance diagnosis, remake briefs, and sequel/franchise tracking.
8. Android Creator UI for preview, metadata, approval, upload status, and failure recovery.
9. End-to-end integration tests and a real private test upload.

## Connection policy
Do not ask the channel owner to authorize YouTube until items 1-5 are implemented and deployed, the OAuth redirect URI is known, and the preview/approval flow has passed tests. The user's channel connection is the final account-specific step, not a substitute for building the integration.

## Secrets
Never commit provider keys, OAuth client secrets, refresh tokens, or storage credentials. Keep them in the deployed backend's secret manager. Never place them in the APK, browser storage, GitHub source, or chat.

## First-upload acceptance test
- Generate an original script and source notes.
- Produce a playable MP4 and thumbnail with rights-cleared assets.
- Run technical checks (duration, dimensions, audio presence, decode/playback).
- Show the exact title, description, thumbnail, and video preview to the owner.
- Obtain explicit approval for this exact video.
- Upload as private, wait for YouTube processing, verify the video URL and visibility.
- Confirm no comments or analytics are read without the granted scopes.
