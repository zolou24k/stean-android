# BMO Project Knowledge Base

This file is the durable project memory for BMO. Keep it in version control and update it whenever a meaningful implementation, test, failure, fix, architecture decision, or operational lesson occurs.

## How every future BMO instance must use this file

Before modifying BMO or generating a bot/agent/model:
1. Read this knowledge base and the relevant build, test, and architecture notes.
2. Search the issue/decision history for similar work and known failures.
3. Reuse verified patterns; do not repeat a known failed approach without explaining why.
4. Add a dated entry for each meaningful success, failure, fix, and test.
5. Distinguish verified behavior from assumptions and untested code.
6. Preserve the record in the repository so an authorized duplicate can carry it forward.

Do not treat this file as a substitute for source control, automated tests, secure backups, or human review.

## Project purpose

BMO is an Android-first command center intended to become a modular assistant platform. The Android app is the interface and coordinator; specialized roles provide strategy, research, reasoning, and safety/approval review. Future targets include Windows and Linux.

## Current architecture and module responsibilities

- **BMO:** central interface, voice entry point, task routing, status, reporting, and user interaction.
- **Caesar:** strategy, priorities, task breakdown, and coordination.
- **Vegapunk:** public research, discovery, comparisons, marketing and website audits, and creative proposals.
- **MUSE SPARK:** shared reasoning, planning, and option evaluation.
- **SENTINEL:** permission checks, risk review, and approval gates for consequential actions.

These four names currently open informational UI panels. They are not yet connected autonomous agents.

## Verified successes

### Android dashboard foundation
- The app launches a bundled dashboard from Android WebView, so the initial UI does not depend on a backend being online.
- The dashboard and command console were installed and opened successfully on the user's Android phone.
- The local command/note queue UI accepted an entry and displayed a clear message that no external action was performed.
- All four core system tiles were changed from non-interactive display elements into buttons that open module information panels.
- On-device user testing confirmed Caesar, Vegapunk, MUSE SPARK, and SENTINEL panels all open and provide a Back to command center action.
- GitHub Actions successfully built the debug APK after the navigation fix and after the persistent-queue changes.

### Persistent task queue implementation
- The WebView interface now loads and saves queue records through the Android JavaScript bridge.
- Android private SharedPreferences storage is used through the native bridge, with a browser localStorage fallback for non-native preview.
- Queue entries include task text, completion state, and creation timestamp.
- The interface supports marking a task Done, reopening it, and removing it.
- The interface explicitly states that queued tasks are saved but not executed.

### Bundled knowledge retrieval in the Android dashboard
- The dashboard now loads a local index from `app/src/main/assets/bmo-knowledge.js`, so core lessons can be searched without a network connection.
- The index covers navigation controls, artifact/commit identity, uninstall data loss, persistent queue behavior, honest agent status, WebView bridge boundaries, customer data isolation, solution selection, evaluation, and approval gates.
- Before a normal queue item or company factory brief is saved, BMO performs a keyword-based lookup and stores the matched lesson IDs and review timestamp with the record.
- The UI displays the retrieved lessons so the user can inspect what was considered.
- This is a deterministic local keyword retrieval prototype, not semantic/vector search, not an LLM, and not autonomous reasoning. The full Markdown documents remain the authoritative source and must be kept aligned with the bundled index.

## Known failures, corrections, and lessons

1. **Core tiles originally did nothing.**
   - Cause: they were plain div elements, not interactive controls.
   - Correction: use semantic button elements with explicit click handlers to open a module panel.
   - Lesson: verify every visible control has a real, accessible action and test it on-device.

2. **The first navigation APK did not contain the panel fix.**
   - Cause: the earlier build predated the source correction.
   - Correction: commit the change to the active feature branch, wait for the matching workflow run, and install the artifact from that exact commit.
   - Lesson: always tie an APK to its branch, commit SHA, and successful workflow run. Do not assume the latest-looking artifact is the correct build.

3. **Uninstalling/reinstalling removes app-private local data.**
   - Observed: the user expected previously queued session data might not survive uninstall/reinstall.
   - Lesson: app-private storage persists across ordinary app restarts and app updates, but uninstalling the app can erase it. Do not promise data survives uninstall without an export/sync/backup feature. Explain this before asking the user to uninstall.

4. **The original queue was session-only.**
   - Correction: add native persistent storage using Android SharedPreferences and load the queue when the dashboard initializes.
   - Lesson: label storage scope honestly. Session-only, on-device persistent, synced, and backed-up data are different guarantees.

5. **Backend and agent functionality must not be implied by UI placeholders.**
   - Current panels are informational screens. The command queue does not run tasks. The Termux/backend integration has not been confirmed working on the user's phone.
   - Lesson: distinguish interface behavior, local persistence, backend connectivity, agent reasoning, and external action execution. Never report an external action as complete without a confirmed result.

6. **Android WebView JavaScript bridge is a trust boundary.**
   - Expose only narrowly scoped methods. Validate and bound input. Never expose arbitrary shell execution, filesystem access, or unrestricted code execution to page JavaScript. Keep external navigation constrained.

## Current verified build milestone

- Repository: `zolou24k/stean-android`
- Active development branch: `bmo-command-center-foundation`
- Latest known persistent-queue commit: `ea1d347a90aeb9572385172162f006d93929d7c8`
- Workflow run: `52413099646`
- Workflow: Build APK
- Result: completed successfully
- Artifact: `stean-apk`
- Artifact ID: `18097988366`
- APK was downloaded from that workflow artifact.
- Verification performed: build job success and artifact retrieval. The queue behavior after a real app restart has **not yet been confirmed by the user**.

## Current knowledge retrieval milestone

- Bundled index: `app/src/main/assets/bmo-knowledge.js`.
- Dashboard search: Project Knowledge panel in `app/src/main/assets/offline.html`.
- Queue preflight: task and factory brief records include `knowledgeReviewedAt` and matched `knowledgeMatches` lesson IDs.
- Retrieval method: deterministic keyword matching against the bundled index; not semantic search or model reasoning.
- Factory intake: saves a local project brief only; no actual company bot, agent, or model is generated or deployed.
- Build verified: workflow run `52414015880`, artifact `18098463305`, source commit `facecb288685538a54e49fd32fe4ca6dddde4309`.
- Device verification: pending user installation and testing.

## Current known limitations / open work

- User still needs to install the persistent-queue APK and verify a test task survives a full app close/reopen.
- Queue is local to this installation. There is no account sync, cloud backup, export/import, or cross-device synchronization yet.
- Queue entries are not dispatched to agents or executed.
- Caesar, Vegapunk, MUSE SPARK, and SENTINEL are UI placeholders, not live AI agents.
- Voice input, backend connectivity, Telegram coordination, durable workflow orchestration, retries, handoffs, and live notifications require further implementation and testing.
- A portable Windows/Linux core is a future milestone.
- The Android dashboard now has an initial company factory brief intake and keyword-based project-knowledge lookup. It can save a brief for a workflow bot, AI agent, or small model; it does not implement, train, or deploy those systems yet.

## Safety, autonomy, and change-control rules

- BMO may inspect its own source and propose or implement changes only when the user explicitly authorizes the self-update.
- Use a controlled change process: branch, scoped change, tests, review/approval, build, and rollback path.
- Do not have BMO autonomously create a full backup copy of itself. The user intends to make a manual backup after the app is finished; establish a recovery point before major updates.
- Require explicit approval before external outreach, publishing, client delivery, proposals, purchases, destructive changes, or granting remote access/control.
- No live trading integration until the user says their trading account is ready. Research and simulation can be developed separately; never promise profits.
- Do not claim a task was executed merely because it was added to a queue.

## Entry format for future lessons

Append new entries using:
- Date:
- Area:
- Type: success / failure / fix / test / decision
- What happened:
- Root cause (if known):
- Correction or lesson:
- Verification:
- Follow-up:


## Mandatory self-code modification approval gate

BMO must never modify its own source code unless the user explicitly approves that specific proposed change. This is a hard authorization boundary, not a preference or a notification-only step.

Required flow whenever a self-edit is proposed:
1. BMO prepares a change request before touching source files.
2. The Android app displays a large, prominent approval popup that cannot be silently dismissed as approval. It must identify the affected files, explain the proposed edits and reason, describe risks/impact, and summarize the validation and rollback plan.
3. The user must explicitly choose Approve or Reject. No response, timeout, navigation away, or ambiguous input means **not approved**.
4. BMO, its agents, and its automation cannot approve, simulate, or override the user's decision. There must be no self-approval path, hidden bypass, or fallback permission.
5. Only after the user's approval for that specific request may the controlled edit process begin. A materially changed proposal requires a new approval.
6. After editing, BMO must notify the user and provide a clear change report: files changed, what changed, why, tests/build results, known issues, and rollback status.
7. Preserve review, tests, and rollback safeguards. Do not create autonomous full backup copies of BMO.

The current Android dashboard does not have a self-edit engine or a connected approval backend. Its new Self-code change protection panel communicates the locked state and required policy; it is not evidence that a live code-edit approval workflow is already operational. A future implementation must enforce the decision in a trusted native/backend layer, not only with JavaScript UI state.

## 2026-12-29 — 2D cartoon BMO and idle world direction

- User-approved direction: make the Android dashboard feel like a living 2D cartoon world, with a hand-drawn/rubber-hose-inspired animation feel while retaining BMO's recognizable design; do not keep a 3D mascot as the main UI character.
- Implemented foundation in `app/src/main/assets/offline.html`: hide the 3D companion mount, restyle BMO with bold cartoon outlines and flat colors, add front/side/back turn transitions and a back-facing design, walking/talking/fidget states, timed idle wandering, a small house with opening door and periodic enter/exit gag, plus playful scenery props.
- Updated `app/src/main/assets/bmo-open-world.svg` with brighter sky, cartoon house, vivid hill and cloud details for the standalone background art.
- Verification: source changes committed; automated APK build and on-device visual/animation QA pending.
- Limitation: current character motion is CSS/DOM animation, not a frame-by-frame Cuphead-quality hand-drawn sprite rig. Front/back is a stylized CSS turn transition; detailed custom side/back sprite art and richer world interactions remain future work.
