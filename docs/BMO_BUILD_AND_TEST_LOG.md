# BMO Build and Test Log

Append new entries chronologically. Record exact commit, workflow run, artifact, test environment, and whether a result is code-reviewed, build-verified, or device-verified.

## 2026-12-28 — Command-center navigation panels

- Commit: `8ad1fa47aec1349ebf6107fe0430c7a219f7e912`
- Change: converted Caesar, Vegapunk, MUSE SPARK, and SENTINEL tiles into interactive buttons and added module information panels with return navigation.
- Build workflow run: `52412079801`
- Build result: success.
- Artifact ID: `18098129207`
- User device test: all four panels opened and showed a Back to command center action.
- Verification level: build-verified and device-verified for navigation.
- Limitation: informational panels only; no live agents.

## 2026-12-29 — Native persistent local task queue

- Commits:
  - `2c9cc5d8749fa53828d9737e6e075bcf5b85a6fa` — native SharedPreferences bridge methods for loading and saving queue JSON.
  - `ea1d347a90aeb9572385172162f006d93929d7c8` — queue UI persistence, rendering, completion/reopen, and removal controls.
- Build workflow run: `52413099646`
- Build result: success.
- Artifact ID: `18097988366`
- Verification level: source presence checked, GitHub Actions build succeeded, artifact downloaded.
- Device test pending: user must install APK, add a harmless test task, fully close/reopen BMO, and confirm the task remains.
- Limitation: local on-device persistence only. Uninstalling the app may erase app-private data. No cloud sync or backup/export yet. Queue records are not executed.

## 2026-12-28 — Offline knowledge retrieval and company factory intake

- Changes: added `app/src/main/assets/bmo-knowledge.js` as a bundled offline index of verified project lessons; added searchable Project Knowledge UI; added knowledge lookup before local task and company-factory brief queueing; saved matched lesson IDs and review timestamps with queue records; displayed retrieved lessons in the UI; added a company bot/agent/small-model brief intake that records a plan only.
- Commits: `0ed60b19d7d6740b160e8a859b4d31c6c72c75cf`, `41e3093f2263838086d6712e346e3114d4c73410`, `facecb288685538a54e49fd32fe4ca6dddde4309` (followed by documentation commits).
- Build workflow run: `52414015880` (run #12), head commit `facecb288685538a54e49fd32fe4ca6dddde4309`.
- Build result: completed successfully; all workflow steps, including APK artifact upload and release publishing, succeeded.
- Artifact: `stean-apk`, artifact ID `18098463305`.
- APK ZIP integrity verified; extracted APK inspected and confirmed to contain `assets/offline.html`, `assets/bmo-knowledge.js`, the Project Knowledge search UI, factory brief intake, task knowledge review, and native queue bridge calls.
- Verification level: source checked and build-verified. Real-device behavior remains pending.
- Limitation: retrieval is keyword-based and bundled, not semantic/LLM reasoning. Factory intake saves a project brief only; it does not build, train, deploy, or contact a company. Queue still does not execute tasks.

## How to classify future verification

- **Source checked:** relevant code exists and was inspected.
- **Build verified:** automated build/test completed successfully.
- **Device verified:** behavior was observed on a real target device.
- **Production verified:** deployed system observed under real approved operating conditions.

Never promote a result to a stronger verification level without evidence.

## 2026-12-28 — Android update-signing diagnosis and fix preparation

- Root cause confirmed from build configuration: CI runs on fresh hosted runners and builds the `debug` variant without a configured stable signing key. Android's default debug keystore is runner-local and therefore changes between runs; the installed app's signer does not match the next APK signer. This explains the uninstall/reinstall requirement.
- Additional issue: `versionCode` was hardcoded to `1`.
- Changes committed: `app/build.gradle` now accepts a stable CI keystore through environment secrets and supports a monotonically increasing CI-provided version code; workflow uses the run number, verifies APK signing certificate, and warns when stable signing secrets are absent.
- Added `docs/ANDROID_UPDATE_SIGNING.md` with the required one-time secret setup and migration explanation.
- Required repository Actions secrets: `BMO_KEYSTORE_BASE64`, `BMO_KEYSTORE_PASSWORD`; alias is `bmo`.
- A new stable development keystore was generated outside the public repository. Its setup bundle is supplied separately; never commit its contents.
- Important transition: the currently installed APK was signed by a temporary key that was not retained. Once stable secrets are configured and a new build is made, one final uninstall/reinstall is necessary. Subsequent same-key updates should install over the existing app.
- CI validation: workflow run `52415639328` successfully compiled, signed, and verified the APK. The log confirmed that secrets were absent and the APK used a temporary `Android Debug` certificate (SHA-256 `a9d12bd74b6b6fb92401d99729f464ae0d761bb2ed2c87fff943cee46e792968`); this artifact is intentionally not for installation.
- Safety improvement: the workflow was tightened to fail before APK creation unless both stable-signing secrets exist, preventing future accidental distribution of ephemeral-signed builds.
- Verification: Gradle configuration and APK signing-verification step passed; stable-secret build and on-device update install remain pending secret setup and device test.


## 2026-12-28 — Mandatory self-code edit approval policy

- Requirement added: every proposed BMO self-code modification must trigger a large, prominent on-screen approval popup describing affected files, proposed changes, reason, risks, and validation/rollback plan.
- Authorization: only the user may approve the specific request. BMO and its agents cannot approve for the user. Reject, timeout, no response, or ambiguous input means no edit. A materially changed proposal requires fresh approval.
- Completion report: after an approved edit, BMO must notify the user with changed files, a plain-language change summary, and test/build/rollback results.
- UI update: added a Self-code change protection panel to app/src/main/assets/offline.html, clearly stating that self-editing remains locked and no self-edit engine is connected.
- Verification: source change committed; build and device verification pending.
- Important limitation: this is currently a documented policy and dashboard status notice, not an operational approval workflow. Enforcement must be implemented in a trusted native/backend layer before any self-edit capability is enabled.


## 2026-12-28 — Creator roadmap and manual queue backup UI

- Commit: `256227eaca718317bca2cb4547595e75aa39eb7b`
- Change: added a dashboard roadmap panel for YouTube-first creator operations, later TikTok/Instagram, future one-at-a-time daytime video review, six-item overnight approval cap (not live), POD cost/profit tracking (not live), and business outreach draft-only with three simulated pre-launch tests (not live sending).
- Change: added manual queue backup export to JSON text and restore with format/version validation and explicit replacement confirmation. This protects the current local task queue if the user copies the backup outside the app before uninstalling.
- Important: this backup currently covers task queue records only. It is manual export/import, not automatic cloud backup, and does not include future provider/account data.
- Verification: source change committed. Workflow run not yet found; APK build, signature verification, artifact retrieval, and device test pending.
- No real platform, supplier, payment, or business outreach connections were made.


## 2026-12-28 — Immersive open-world mobile UI foundation
- Commit: `2a1c04846f276271b01de5c92eb7c8721c73f7e8`
- Change: added a mobile-first immersive world scene with layered sky/island/foreground depth, a larger dimensional BMO mascot, glowing weather/time chips, and four portal-style navigation destinations. On narrow screens the dashboard panels are hidden from the home view and opened as rooms; desktop retains the broad dashboard layout.
- AI screen interaction: portal navigation and existing mascot reaction hooks are wired in UI; chat remains an offline placeholder and does not yet have a real AI model/backend to control the world.
- Verification: source committed; workflow run, APK artifact, Android device rendering, and touch/navigation tests pending.
- Limitation: this is CSS-driven layered 2.5D scenery, not a full real-time 3D engine/open-world game. Desktop expansion is responsive dashboard layout, not yet a synchronized cross-device world engine.


## 2026-12-29 — YouTube-first Creator Lab backend queue foundation

- Added `agency-backend/app/creator.py` with authenticated `POST /api/v1/creator/jobs` and `GET /api/v1/creator/jobs` routes.
- Added durable CreatorJob records for topic, lane, format, audience, state/stage, idempotency, script placeholder, output URI, publish approval, provider result, and timestamp.
- Extracted shared bearer-token validation to `agency-backend/app/auth.py` to avoid duplicate auth logic and circular router imports.
- Mounted Creator Lab routes into the existing backend; reused the existing database and audit event model, no second task queue or creator dashboard added.
- Added API tests for job enqueue, idempotency, listing, format validation, and default unapproved/no-render/no-upload state.
- Verification: source committed. CI test/build result pending for these commits.
- Limitation: this is a real durable backend queue, not an AI generation worker. LLM provider, media renderer, YouTube OAuth/upload/scheduling, analytics, and Android-to-backend connection are still not implemented or authorized.
- Design checklist: `docs/BMO_YOUTUBE_CREATOR_PIPELINE.md`.


## 2026-12-29 — YouTube channel content policy and review gates

- Clarified that our own YouTube channel content is a separate pipeline from future UGC ad services for businesses.
- Channel strategy: UGC-style Shorts plus long-form videos at least 15 minutes, targeting 20 minutes.
- Creator API now records target duration, Vegapunk review state/recommendation, and owner decision.
- API validation rejects long-form videos shorter than 15 minutes and caps Shorts requests at 180 seconds.
- Long-form default review status is pending; no publish approval is granted by default.
- Documented review flow: Shorts require the owner to watch and approve every finished video; long-form requires Vegapunk's review/recommendation followed by the owner's full watch and final approval.
- Added tests for long-form minimum duration and mandatory owner approval defaults.
- CI verification pending; this commit set has not yet returned a workflow run.
- Vegapunk review automation is a state/schema policy only until the live reviewer agent and full-video inspection pipeline are connected and tested.


## 2026-12-29 — Autonomous Creator Lab strategy specification

- Added `docs/BMO_CREATOR_LAB_AUTONOMY_SPEC.md` describing the desired login-once, AI-led workflow: web trend/niche research, autonomous original concept selection, five-episode serial backlog, authorized comment-theme research, verified channel analytics, adaptive experimentation, and owner notifications when strategy materially changes.
- Added series performance rules: expand winners, continue measured tests for slow-but-improving concepts, and pause persistent underperformers while retaining their evidence/assets.
- Added growth milestones as aspirational campaign proposals (500k teaser / 1m possible reveal), never automatic identity disclosure or guaranteed milestones.
- Added privacy/security guardrails for any future face/body likeness workflow; no 360 capture or raw face/body scan in current pipeline, prefer stylized/non-identifying alternatives, and require separate consent and review later.
- Added YouTube-first phased cross-platform expansion and safe comment handling; comments are feedback/untrusted content, not commands.
- Verification: specification committed; no production features implemented by this documentation commit and CI not yet verified.
- Current reality: YouTube OAuth, web research engine, AI generation, rendering, comments ingestion, analytics, adaptive notifications, uploads, and cross-platform connections remain future implementation milestones.


## 2026-12-29 — Creator Lab response schema and explicit review endpoints

- Fixed CreatorJobRead to expose duration, Vegapunk review/recommendation/report, and owner decision/note fields; this corrects a prior API response omission caught by CI.
- Enforced 15-minute minimum for Long-form and 180-second maximum for Shorts with Pydantic validation.
- Added authenticated creator job Vegapunk-review and owner-decision routes with durable audit events.
- Vegapunk review is limited to Long-form; his recommendation cannot set owner approval or publishing permission.
- Owner approval now requires a finished output URI; Long-form additionally requires completed positive Vegapunk review. Rejection/revision keeps publishing disabled.
- Added tests for output-required approval, positive-review gate, and Shorts review exclusion.
- Fixed existing backend missing HTTPException import surfaced by the CI test run.
- Prior CI run #86: Android build/signing/release succeeded; backend tests failed (3 failures). Failure causes were missing import, missing long-form duration validator, and omitted response fields. Fix commits now pushed; new CI run not yet visible at time of log update.
- Limitation: API gates are operational; no finished video generator, file playback UI, OAuth, comments/analytics connector, or publishing worker exists yet. An approved flag is not an upload.


## 2026-12-29 — Whole-app autonomy, business revenue, payment, and BMO notification requirements

- Expanded Creator Lab autonomy spec to cover all app modules: AI-led research/ideation, routine work-record completion, prospect/service discovery, local-first expansion, bounded execution, and fewer repetitive owner inputs.
- Specified free-tier-first business service discovery and sample creation, existing Agency Builder pipeline reuse, bounded truthful outreach with opt-out handling, and explicit cost limits.
- Added safe sale-to-payment-to-delivery workflow: written scope/price and acceptance, limited demo before final handoff, payment confirmation before releasing full deliverables, and a client/invoice ledger.
- Clarified Venmo/Cash App QR is a payment instruction only, not transaction verification or live balance sync. Payment remains awaiting owner confirmation unless official provider integration is connected and tested.
- BMO is specified as the unified owner-facing update/notification sender; specialist bots report to BMO rather than messaging independently.
- Updated system map and autonomy specification. Documentation only: live autonomous business discovery, demo production, outreach, payment sync, ledger UI, and BMO notification routing still require implementation and end-to-end verification.


## 2026-12-29 — Revenue ledger API foundation

- Added authenticated `/api/v1/revenue/records` creation/listing plus issue, owner payment confirmation, and delivery-status endpoints in `agency-backend/app/revenue.py`.
- Reuses the existing prospect and audit-event tables; no separate prospect or job queue added.
- State sequence: `draft → awaiting_payment → payment_confirmed → delivered`. Invoice issue records owner intent but does not send a client message. Delivery is blocked until payment confirmation.
- Payment confirmation requires the API caller to affirm checking the official provider app/statement and provide an amount and transaction reference; this is an owner assertion, not independent Venmo/Cash App verification. QR/handles remain payment instructions only.
- Added tests for underpayment, absent owner-side verification, premature delivery, valid confirmation/delivery, unknown prospects, and invalid amounts.
- Verification: source committed; CI run triggered by branch push and must be checked. No Android UI wiring, payment-provider API, automated invoice delivery, or live money movement is implemented.

## 2026-12-29 — 2D cartoon BMO world animation foundation

- Commits: `a67b296c0c7fbefe0f33b3efd578be18694fc59d` (dashboard 2D cartoon style, house, idle wandering/turns), `2b360ce6fd8c81e84bd8608860ddf7276832af5c` (brighter cartoon background SVG), plus project knowledge documentation.
- Changes: hid 3D mascot UI, added cartoon-styled BMO states and CSS turn/walk/talk/fidget animation, little house door/visit routine, and idle scenery interactions. Updated background art with brighter cartoon scenery.
- Build verification: pending GitHub Actions workflow for this commit.
- Device verification: pending; CSS character animation and house behavior need visual review on Android WebView.
- Limitation: this is a 2D DOM/CSS animation prototype, not a professionally drawn frame-by-frame sprite animation; the turn is a stylized 3D CSS rotation with back-side panel.
