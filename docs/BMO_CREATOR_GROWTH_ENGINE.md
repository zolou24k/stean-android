# BMO Creator Growth & Story Universe Engine

## Purpose
Turn channel performance and audience feedback into a repeatable, evidence-led improvement loop. This is a product requirement and implementation blueprint; it does not claim analytics ingestion or automatic video regeneration is already implemented.

## 1. Per-video performance ledger
For every published video, retain:
- YouTube video ID, title, format (Short/long-form), publication time, topic, series/franchise, episode number, and creative brief version.
- Views and view velocity over comparable windows (for example 24 hours, 7 days, 28 days).
- Impressions and click-through rate where YouTube exposes them.
- Average view duration, average percentage viewed, and audience-retention curve/key drop-off points where available.
- Likes, comments, shares, subscribers gained/lost where available.
- Traffic sources and returning/new viewers where available.
- Snapshot timestamps, source, and missing-data markers. Never invent unavailable metrics.

Compare videos fairly: normalize by format, age since publication, duration, and channel baseline. Avoid judging a new upload against a year-old video or comparing Shorts directly with long-form.

## 2. Diagnose underperformers
Flag a video for diagnosis when it underperforms its own format/topic cohort or channel baseline after a sufficient observation window. Diagnose the likely bottleneck:
- Low impressions: distribution/topic demand; test topic framing and publishing cadence.
- Impressions but weak CTR: title/thumbnail/hook promise mismatch; propose alternate packaging.
- Strong clicks but early retention drop: opening is slow/confusing or doesn't deliver the promise; revise first seconds/minute.
- Good opening but later drop-offs: pacing, repetition, unclear story, or weak payoff; identify the timestamp and propose edits.
- Strong retention but low reach: preserve the creative; test discoverability and packaging before rewriting.

Generate a post-mortem with evidence, confidence, likely causes, and one or two testable changes. Do not claim causation from correlation.

## 3. Improve, don't blindly duplicate
Create a revision brief linked to the original video. Preserve useful parts and change the diagnosed weak points. Possible outputs:
- revised hook, script, pacing, edit map, title, thumbnail concept, description, or shorter cut;
- a genuinely new version or follow-up that addresses audience feedback;
- a test plan that changes one major variable at a time where practical.

Never automatically delete, unlist, overwrite, or re-upload a video. Never publish a remake without the owner's explicit approval. Track original and revised versions separately so performance can be compared.

## 4. Winners become series
When a video performs strongly against comparable channel baselines and has healthy audience response, BMO may recommend:
- the next episode and a multi-episode arc (target at least five connected episodes per series);
- spin-offs, character-focused episodes, origin stories, side quests, and alternate viewpoints;
- callbacks, unresolved mysteries, recurring locations, and season finales;
- Shorts that introduce characters, recap episodes, or point viewers to the longer story.

Do not make a sequel solely because views are high: check retention, comments, audience sentiment, production feasibility, and whether the premise can sustain more stories.

## 5. Shared open-world story bible
Maintain a persistent franchise bible with:
- world rules, timeline, map/regions, locations, factions, characters, relationships, motivations, visual references, and canon events;
- episode outlines, continuity facts, unresolved plot threads, and planned reveals;
- crossovers and guest appearances with clear continuity notes;
- a canon/version history and contradiction checks.

Stories may move between distinct regions and series. Crossovers must make sense to viewers and not require watching every series to understand the main plot. Keep fictional events clearly distinguished from nonfiction claims.

## 6. Cross-platform adaptations
Plan platform-specific edits from a shared source project:
- YouTube long-form: complete episode/story.
- YouTube Shorts and other short-video formats: standalone hooks, highlights, teasers, or side stories.
- Other platforms: adapt aspect ratio, duration, captions, metadata, and calls to action to each platform's current rules.

Respect each platform's API, age/account restrictions, music and media licenses, disclosure requirements, and upload policies. No cross-posting until the owner connects and authorizes each destination. Maintain a per-platform publishing approval and status ledger.

## 7. Research and community feedback
Combine channel comments/replies, creator trend research, public UGC/video formats, and independent factual research. Treat external work as inspiration and evidence, not source material to copy. Store source URLs, dates, key observations, and factual citations. Create original scripts, dialogue, footage, characters, and visual identity. Filter spam, personal data, unsafe suggestions, and unverified claims.

## 8. Approval and safety gates
- Research and draft analysis may run on a configured schedule with transparent controls.
- BMO can recommend and prepare revisions, episodes, and platform adaptations.
- The owner approves final videos and every upload; initial uploads default to private.
- Personal likeness/3D avatar material requires separate explicit approval before use.
- Keep credentials in backend secret storage, never in the APK, repository, or chat.

## 9. Delivery milestones
1. YouTube OAuth and channel connection.
2. Read channel video metadata/comments and authorized analytics.
3. Persist metric snapshots and calculate format-aware baselines.
4. Generate evidence-based performance reports and post-mortems.
5. Add revision briefs and owner-approved remake workflow.
6. Add franchise bible, episode graph, continuity checks, and sequel recommendations.
7. Add per-platform adaptation/publishing connectors and approval controls.
8. End-to-end test using the user's channel, with private test uploads first.

## Current status
The repository has Creator Lab foundations and a provider failover layer. The complete YouTube OAuth/upload, comments/analytics ingestion, automated performance diagnosis, video regeneration/rendering, franchise continuity engine, and cross-platform publishing are not yet verified as implemented.