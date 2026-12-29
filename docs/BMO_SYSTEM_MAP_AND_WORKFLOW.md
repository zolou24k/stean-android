# BMO System Map, Role Boundaries, and Smooth Workflow

Status: repository-based inventory and design guardrail. This is not a claim that every connected agent or external integration is live.

## Existing BMO features — reuse, do not rebuild

The Android app is a Java activity hosting `app/src/main/assets/offline.html`. It already ships an offline-first command hub with:

- Bundled dashboard and UI available without network; online server is optional, not the screen's prerequisite.
- On-device task queue persistence through `SteanBridge` + Android SharedPreferences; browser localStorage fallback outside the native app.
- Task creation, done-state, factory/project brief saving, Creator Lab draft/checklist queue, local project-knowledge lookup, manual JSON export/restore, date/countdown UI, voice capture hook, mascot/island UI and reaction/fidget behavior.
- Termux server-start intent and WebView fallback are present, but they do not prove a server is installed/running or AI is connected.
- New home-screen BMO widget is a quick-launch shortcut only. It does not run chat or agents in the background.

Do not add a second offline queue, duplicate Creator Lab, duplicate date system, or another command dashboard. Extend these current modules and their existing storage interfaces.

## Current gaps — not yet real/live

- Chat responses are local placeholder/keyword behavior; no configured hosted AI conversation is established.
- Caesar, Vegapunk, MUSE SPARK, and SENTINEL are dashboard panels/placeholders, not confirmed running agent processes.
- Creator Lab produces local starter drafts/checklists; no real video rendering, channel OAuth, upload, scheduler, or analytics provider is connected.
- Agency backend M1 has FastAPI, SQLAlchemy/SQLite-compatible records, authenticated prospect/job routes, audit events, duplicate-name guard, and idempotent queue records. Jobs are persisted as `queued` only: no worker, discovery/search adapter, LLM, demo generator, browser test runner, preview hosting, email sender, or CRM sync.
- Backend API is not connected to Android dashboard; token stays server-side and must never be embedded in APK/WebView.
- No device acceptance test or real phone install has been completed in this repo workflow.

## Balanced role split — explicit boundaries

- **BMO (front desk/orchestrator):** user conversation and command center, task intake, workflow state visibility, user approvals, pause/stop, handoff coordination, result summary. BMO should not duplicate specialist work or claim jobs are complete before result evidence exists.
- **Caesar (strategy/planning):** goals, priorities, campaign/project strategy, scope, qualification rubric, sequencing, resource/cost estimates, decision recommendations. Caesar produces plans and decisions for review; it does not perform raw research scraping, write/test/publish demos, or send outreach itself.
- **Vegapunk (research/technical evidence):** permitted-source research, source capture, fact checking/conflict flags, technical inspection, solution options, engineering/build/test findings. It reports evidence and confidence; it does not independently approve public publication or contact businesses.
- **Agency Builder (production pipeline):** prospect record handling, approved discovery/verification/qualification adapters, individualized site demo generation, isolated test suite, approved preview publishing, personalized outreach draft preparation, CRM stage tracking. It consumes Caesar's approved criteria and Vegapunk's evidence; it does not replace either specialist.
- **MUSE SPARK (creative ideation):** original content concepts, hooks, scripts and variations for the Creator Lab. No publishing or claims verification; fact/rights/suitability review is handed to Vegapunk and human review.
- **SENTINEL (safety/approval gate):** policy checks, permission boundaries, secrets/PII review, approval status, test gates, audit trail, pause/rollback. It cannot self-approve BMO code changes, public demo release, live outreach, spending, contracts or consequential actions.
- **Creator Lab (separate lane):** user-owned content pipeline from idea → draft → originality/fact/rights review → production checklist/render → final human review → channel approval → publish/schedule → analytics. It is not the agency's prospect website/outreach pipeline.

## One smooth process loop, no overlapping execution

### Shared intake and orchestration
`USER REQUEST → BMO INTAKE & DE-DUPE → CAESAR PLAN / CRITERIA → VEGAPUNK EVIDENCE / RESEARCH → SENTINEL CHECK → SPECIALIST WORK QUEUED → BMO STATUS / APPROVAL → RESULT VALIDATION → NEXT STAGE OR STOP`

Every work item has one owner, one next action, one state, one idempotency key, and an audit event. Specialists can return evidence or recommendations; only the owning pipeline advances the state. Failed, stale, unverified, or duplicate work goes to `NEEDS_REVIEW` rather than being silently re-run or counted complete.

### Agency lane
`DISCOVER → VERIFY → QUALIFY → BUILD DEMO → TEST → PUBLISH (approval) → PREPARE OUTREACH → APPROVE EXACT DRAFT/RECIPIENT → SEND → TRACK RESPONSE`

Caesar defines targeting and qualification rules; Vegapunk gathers and verifies sources/technical observations; Agency Builder executes bounded pipeline steps; SENTINEL enforces review gates; BMO reports and asks for approvals. Publication and each live send stay human-approved. Discovery uses allowed sources, rate limits and dedupe; no invented contact details or claims.

### Creator lane
`IDEA → RESEARCH/FACT & RIGHTS CHECK → ORIGINAL SCRIPT → PRODUCTION PLAN → BUILD/EDIT → QA → HUMAN APPROVAL → PUBLISH/SCHEDULE → ANALYTICS → NEXT IDEA`

MUSE SPARK owns ideation, Creator Lab stores drafts/checklists, Vegapunk handles fact/technical review, SENTINEL checks rights/safety/release gate, BMO coordinates and reports. Creator work cannot accidentally enter agency prospect outreach.

### Self-code lane
`BMO IDENTIFIES CHANGE → EXPLAIN FILES/IMPACT → PROMINENT USER APPROVAL → APPLY CHANGE → TEST → REPORT DIFF/RESULT → ROLLBACK OPTION`

No self-approval, approval bypass, or autonomous full self-copy/backup. User manually backs up the finished app as previously planned.

## Integration sequence to avoid stacking duplicate features

1. Keep the existing offline dashboard/task queue as the single local source of truth; validate native SharedPreferences and browser fallback before changing storage.
2. Add the widget/notification/shortcut as entry points into existing BMO, not new queues or mini-agents. Android background execution remains OS-limited.
3. Finish CI and APK validation first; then test widget installation/use on the user's phone.
4. Connect dashboard to agency API through authenticated server-side/cloud service; never put bearer token/provider secrets in app.
5. Add one worker and adapter layer that advances the shared agency state machine; don't create independent Caesar/Vegapunk/Agency task loops.
6. Build source evidence, qualification, demo generation and test report in stages; only then add approved preview hosting and draft outreach.
7. Configure creator providers separately from agency providers; account authorization, quota/cost, and publishing approval must be explicit.
8. Run dry tests and end-to-end acceptance; keep public publish/send and any spending behind approval.

## Completion rule

A screen, plan, queued record, or mock response is not an executed integration. Mark a capability `LIVE` only after provider connection, real action result, logs, and repeatable test exist. Otherwise label it `LOCAL`, `PLANNED`, `MOCK`, `QUEUED`, or `BLOCKED`.


## Expanded autonomous operations and payment workflow (specification)

- Whole-app default: BMO and specialist models autonomously research, ideate, fill routine task records, rank opportunities, and prepare deliverables; owner inputs are limited to account connections, essential unverified facts, and consequential approvals. No repeated manual niche/topic/lead entry.
- Agency Builder discovers local businesses first and expands outward based on qualified prospect supply and performance; it researches likely needs and builds bounded AI-made samples using free tools where feasible. It records evidence and cost/terms and avoids fabricated claims.
- Live outreach is truthful, targeted, bounded, opt-out-aware, and starts only after the owner approves the campaign policy and sample. Then approved low-volume routine execution may proceed within limits, with BMO reporting progress and pausing on complaints or uncertainty.
- Offer-to-payment workflow: prospect research → sample/demo → approved outreach → business interest → written scope/price → business acceptance → invoice/payment instructions → owner/provider-confirmed payment → final delivery → support/closeout. Never hand over complete editable high-value deliverables before terms/payment are settled; use limited previews.
- Venmo/Cash App QR codes are client payment methods, not payment verification. Internal ledger records expected/received amounts and status; payment remains awaiting owner confirmation until checked in the provider app or connected official integration. Never represent ledger totals as a live account balance without verified sync.
- BMO is the single owner-facing notification channel; Caesar, Vegapunk, MUSE SPARK, and Agency Builder report to BMO rather than independently flooding the owner.
- Keep costs at zero by default unless the owner authorizes a specific spend. Free-tier quotas, hosting/domain requirements, AI API costs, and ongoing maintenance must be disclosed before committing.
- These are documented target behaviors; they are not live integrations until implemented, connected, and acceptance-tested.
