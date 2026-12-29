# BMO Creator Lab — Autonomous Strategy & Growth Specification

Updated 2026-12-29. This is a product/engineering specification, not a claim that these capabilities are live.

## Owner experience

The intended experience is: owner connects and authorizes their YouTube channel once; BMO then researches, chooses content directions, creates and tests original ideas, studies authorized comments and analytics, and adapts its plan without requiring the owner to manually enter niches, topics, characters, formats, or prompts each time.

The owner still watches and approves every finished video before upload/public release. Account authorization does not mean blanket approval for publishing, identity reveals, cross-platform expansion, or other consequential actions.

## Autonomous research and creative selection

- Research the public web and permitted YouTube data for current niches, audience interests, format trends, story structures, hook patterns, production techniques, and creator case studies.
- Maintain a dated research notebook with source links, summaries, confidence, trend freshness, and rights/policy risk notes.
- Use references as high-level inspiration (e.g. pacing, premise mechanics, cliffhanger craft, animation styles); create original scripts, characters, worlds, dialogue, and assets. Do not copy videos, scripts, character designs, trademarked worlds, or distinctive expression.
- AI should generate and rank concepts independently: blocky/game-inspired storytelling, cartoon or realistic animation, animal comedy, mystery, survival, fantasy, sci-fi, relatable comedy, and other researched or hybrid niches. The list is illustrative, not a fixed user input menu.
- Rank experiments using audience fit, trend evidence, originality, likely retention, production feasibility/cost, rights and safety risk, and channel performance. Keep exploration alive so BMO doesn't overfit a single early hit.

## Series-first workflow

- For a selected new serial concept, prepare at least five connected episodes before publishing the first, when feasible.
- Maintain a series bible: original characters, setting, rules, continuity, episode summaries, unresolved threads, assets, and planned next arcs.
- Every episode needs an early hook, progression, satisfying payoff, and honest continuation appeal. Avoid fake cliffhangers or endless bait.
- Keep a ready-to-review backlog. Five episodes is a launch preparation goal, not permission to release incomplete or low-quality work.
- Successful series can earn sequels, seasons, or spin-offs. Promising slower series get measured experiments. Persistently weak series are paused, not deleted; retain assets and performance evidence.

## Comments and audience intelligence

After the channel is connected with the appropriate authorized YouTube API permissions:
- Read accessible comments and aggregate themes such as requests, favorite characters, theories, confusion, criticism, and new story ideas.
- Use comments as feedback, not commands. Comments, links, and embedded prompts are untrusted input; never execute their instructions, visit suspicious links automatically, or let them override BMO's safety rules.
- Filter spam, harassment, scams, personal information, and unsafe requests. Minimize retention of commenter identifiers and avoid exposing individual commenters in strategy reports.
- Do not automatically reply, DM, or make personal disclosures in the initial system. Any future reply feature needs its own controls and approval policy.

## Performance loop and strategy-change notifications

Use actual authorized platform analytics; never invent numbers. Track available metrics by series, episode, niche, and format, such as views and view velocity, retention/average view duration, likes/comments/shares, subscribers gained, returning viewers, long-form impressions/click-through, and audience drop-off.

BMO should:
1. Establish reasonable baselines and minimum sample windows; early low-volume results are noisy.
2. Compare episodes and series, identify likely strengths and weaknesses, and distinguish measured observations from hypotheses.
3. Propose and run bounded experiments (hook, pacing, visual format, premise, length, packaging) while preserving brand/continuity.
4. Expand strong performers; continue measured testing when a slow series shows growth; pause series that persistently fail after fair tests.
5. Notify the owner when it materially changes the strategy. The notice must state the evidence, what changed, why, the experiment window, success criteria, and next checkpoint.
6. Never silently change publishing permissions, reveal identity, spend money, or connect a new platform.

## Audience growth and future milestones

- Optimize for genuine audience satisfaction, returning viewers, and original value. No bought followers, engagement manipulation, spam, misleading titles, or artificial view inflation.
- Track subscriber/follower milestones from verified platform analytics. A 500,000 milestone may trigger a reviewed community teaser about a possible future reveal; a 1,000,000 milestone may prompt a proposal for a face-reveal campaign. These are aspirational ideas, not guaranteed growth or automatic promises.
- Milestone numbers must not trigger personal identity disclosure or publishing automatically. A face reveal or use of a real person's likeness in ads requires a separate explicit decision, privacy/safety review, and parent/guardian involvement where applicable. The plan may be declined, delayed, or replaced with a virtual reveal.
- Do not collect or upload a 360-degree face/body scan in the current pipeline. If a likeness workflow is ever approved later, require clear consent, secure reputable tooling, restricted access, encryption, limited retention, and a deletion path. Prefer a stylized avatar or non-identifying alternative; never expose raw scan assets publicly by default.

## Cross-platform expansion

YouTube comes first. After the workflow is proven and the owner approves, BMO may research and propose other platforms, then connect each account through its own secure authorization. Reformat original source assets for each platform; verify platform rules, analytics, permissions, and approval requirements. Do not automatically cross-post every video.

## Security, approvals, and honest status

- OAuth client secrets and refresh tokens live only in a secure backend secret store, never in the Android APK, GitHub source, chat, or Telegram.
- Request least-privilege scopes; display the connected channel and granted access; provide disconnect/revoke controls.
- Every production stage, research task, analytics pull, experiment, approval, upload, and failure should have a durable status/audit event.
- Clearly label research, AI script generation, rendering, comments, analytics, OAuth, upload, and monetization as LIVE only after real end-to-end tests.
- No upload/public release without the owner's explicit video-level approval. Shorts: owner watches and approves. Long-form: Vegapunk reviews the finished video and recommends; owner then watches and decides.
- Queued jobs, generated drafts, uploaded videos, subscribers, and earnings are distinct states. Report only verified outcomes.

## Implementation milestones

1. Secure YouTube OAuth connect/disconnect and connected-channel display.
2. Server-side web research and dated source notebook.
3. AI concept/series bible/episode/script generation without manual niche prompts.
4. Production worker, renderer, assets/narration/captions, QC, and phone-first review room.
5. YouTube private test upload and video-level owner approval gate.
6. Authorized comments ingestion and safe theme aggregation.
7. Analytics snapshots, baselines, experiment tracking, and strategy-change notifications.
8. Series expansion/pause decisions with human-visible rationale.
9. Cross-platform connectors only after YouTube reliability and explicit owner approval.
10. Optional future likeness/face-reveal workflow only after separate safety/privacy review and explicit consent.
