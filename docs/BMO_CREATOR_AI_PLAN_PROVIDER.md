# BMO Creator AI Plan Provider — Development Setup

This milestone adds an actual server-side AI script and storyboard draft generation endpoint. It is not a full video producer yet.

## Backend provider configuration

Set these variables only in the backend host's secret/environment configuration:

- `BMO_CREATOR_API_KEY` — required secret for an OpenAI-compatible Chat Completions API
- `BMO_CREATOR_API_BASE` — optional API base URL; defaults to `https://api.openai.com/v1`
- `BMO_CREATOR_MODEL` — optional model name; defaults to `gpt-4.1-mini`

Never put provider keys in Android app assets, APK, GitHub commits, logs, or ChatGPT messages. The API is bearer-token protected using the existing `BMO_AGENCY_API_TOKEN`. Use TLS and proper backend hosting before exposing it outside a private test environment.

## New workflow

1. `POST /api/v1/creator/jobs` creates an idea job (existing behavior).
2. `POST /api/v1/creator/jobs/{id}/generate-plan` calls the configured AI provider to generate an original script and scene/storyboard plan, then stores the draft in the job.
3. `GET /api/v1/creator/jobs` retrieves the plan. The script is in `script_text`; structured plan/scenes and caveats are in `provider_result`.

The prompt asks the model to identify facts that need external verification and explicitly state that it did not perform web research. This step is AI ideation/writing, not source-backed browsing. Do not treat generated source notes as citations.

## What this milestone still does not do

- No live web/topic/audience research or YouTube analytics connection
- No image, animation, gameplay, voice, music, or SFX generation
- No timeline editing, MP4 rendering, captions burn-in, or QC of a rendered file
- No managed cloud worker, persistent job retry/cancel system, storage bucket, or cost budget enforcement
- No YouTube OAuth, upload, processing-status polling, scheduling, or analytics feedback loop
- No Android app connection to this API or setup wizard yet

AI plan generation is a useful first execution step. Full video production needs separately configured media/render providers and a secure hosted worker. YouTube credentials must use Google's OAuth flow, never password collection.
