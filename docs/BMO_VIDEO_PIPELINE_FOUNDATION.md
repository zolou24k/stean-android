# BMO Studio — End-to-End AI Video Pipeline Foundation

This design is the planned creator system behind BMO's Android Studio. It favors distinctive viewer value and an original channel identity over copying trends or mass-producing interchangeable videos.

## Pipeline at a glance

Audience signals → Idea candidates → BMO's editorial/creator charter gate → Source-backed research or fictional story bible → Script and retention beats → Storyboard and shot list → Original/licensed asset generation → Edit and render → Automated technical/policy/rights checks → Full watch-through review → Owner approval → Publish package → Performance analysis → New idea experiments.

## 1. Audience research (planned, not automatic in current foundation)

Inputs:
- YouTube Studio analytics when the owner connects an authorized channel
- Public search/topic interest and creator trend signals
- Audience questions, comment themes, and requests, with privacy-sensitive data excluded
- Competitor format analysis at a high level: audience promise, pacing, format gaps, not downloading/copying their videos, scripts, characters, or voice
- Evergreen topics, current topics, repeatable series concepts, and channel production capacity

For each candidate log:
- Research date, source links and what the source actually supports
- Target viewer / likely viewer question
- Clear promise and unique angle
- Originality and visual storytelling potential
- Evidence of interest vs. mere speculation
- Audience fit, seasonality, saturation, production effort, safety, rights uncertainty
- Confidence level and missing information

No fake research claims. The foundation UI does not browse or fetch audience data automatically; it only lets the owner specify a research signal and builds a plan.

## 2. Idea scoring / BMO editorial decision

Proposed 100-point idea score:
- Audience relevance and clear promise: 20
- Hook, curiosity and story payoff: 15
- Originality / distinctive BMO voice: 20
- Visual or gameplay potential: 15
- Sustainable series / follow-up potential: 10
- Feasibility for quality and budget: 10
- Evidence confidence / evergreen or timely fit: 5
- Rights, privacy, safety and charter compliance: 5

This numeric score is only a sorting aid, not an automatic approval. Rights/safety/deception concerns are hard-stop review flags. BMO can decline an idea and explain why; a high score never overrides the charter.

## 3. Content lanes

- UGC / creator-style: original commentary, reactions to owned/licensed footage, challenges that are safe, storytelling, and comedic creator voice.
- Roblox-inspired: original gameplay story, funny roleplay, mystery, challenge or adventure using permitted game footage/assets. Don't copy another creator's script or persona.
- 2D animation: original character comedy, relatable scenarios, mini-mysteries, emotional/funny plot twists.
- 3D animation: original adventures, cinematic skits, fantasy/sci-fi scenarios, recurring characters and settings.
- Hybrid: narration with animated explanation, gameplay, diagrams, custom visuals or behind-the-scenes.
Each upload should have a materially distinct premise, story, commentary or learning value—not merely swap names in a repeated template.

## 4. Script and pacing

Long-form target: 15–20 minutes only if the premise supports it. A suggested flexible structure:
- 0:00–0:20: honest hook + clear promise
- 0:20–1:30: setup, rules, stakes, viewer orientation
- 1:30–4:00: first meaningful action / discovery
- 4:00–7:00: escalation, new complication or change
- 7:00–10:00: payoff beat, reveal, challenge or reversal
- 10:00–14:00: deeper twist, second arc or consequence
- 14:00–18:00: climax and resolution
- 18:00–20:00: satisfying ending, concise wrap-up, optional next-story tease
The exact timing must adapt to the story. No filler, fake cliffhangers, repeated summaries, or artificial padding.

Shorts target: usually 20–60 seconds in this creator plan, with a clear setup, action, payoff and captioned mobile-first framing. A long episode may yield 3–5 possible Shorts: standalone funny beat, strong visual moment, mystery/reveal, character reaction, or alternate mini-story. Each Short needs context and payoff; don't simply chop mid-sentence or misrepresent the episode.

## 5. Storyboard and production asset schema

Each scene/shot should record:
- Episode ID, scene ID, shot number, intended start/end and duration
- Script line / dialogue / narration
- Visual action and emotional intention
- Character ID, appearance, wardrobe, expression, movement and continuity lock
- Environment, camera framing, angle, movement and lighting/style
- Image/video/animation/gameplay/voice/music/SFX asset request
- Source / license / provenance / synthetic-media status
- Caption/subtitle text, sound cues and transition
- Safety / factual / rights flags and review status

Create a style bible and character sheet before generating many shots. Review storyboard and continuity before rendering expensive scenes.

## 6. Generation and editing

Planned modular service adapters:
- Research/source collector
- Script and story agent
- Storyboard/shot planner
- Image/animation/gameplay asset creator
- Voice and dialogue service (use licensed synthetic voices or original performers; no deceptive impersonation)
- Music/SFX library with clear rights
- Timeline editor/render engine
- Captions/transcript and thumbnail/metadata builder
Each module receives a structured input and returns a versioned artifact, not an opaque blob. Keep source prompt, model/provider, timestamp, asset IDs and rights status in a production manifest.

## 7. Automated QC and release gate

Check:
- All planned scenes/assets exist and resolve
- Correct target aspect ratio, resolution, duration and codec
- Audio clipping, excessive silence, intelligibility and music/dialogue balance
- Black/frozen frames, abrupt cuts, caption timing and readability
- Character/style continuity and storyboard mismatch
- Factual claims with source support; uncertain claims flagged
- Originality, rights/provenance and privacy concerns
- Misleading title/thumbnail, unsafe content, policy/disclosure requirements
- BMO charter review result and reasons
Critical uncertainty = HOLD, not silent pass.

## 8. Review and approval

- Show one final video at a time in a review player
- Provide script, source packet, asset/rights manifest, QC summary and proposed metadata
- Actions: Approve this exact version / Request revision / Reject
- Approval binds to a content hash/version; any change to final render or package returns it to review
- Owner's explicit publishing approval remains separate from BMO's editorial assessment
- Audit log records who/what approved, which version, when, and any warnings
- Stop switch halts generation and all external actions

## 9. Publishing and platform compliance

YouTube is first platform, later integrations individually approved. Prepare upload package and disclose realistic synthetic/altered media where required by current YouTube rules. Don't auto-post or claim upload success unless the provider confirms it.

YouTube policy warns against mass-produced/repetitive low-value AI content and requires original viewer value for monetization; therefore optimize for distinctive stories, strong original commentary, and satisfying videos—not volume alone. See official sources in the project references.

## 10. Analytics learning loop

When the owner connects channel analytics:
- Compare videos by series, format, audience, topic, and production effort
- Track impressions/click-through, opening retention, average view duration, relative retention, completion/rewatch for Shorts, returning viewers, comments, and viewer satisfaction indicators available to the account
- Locate drop-offs, rewatch spikes, strong beats, and packaging mismatches
- Recommend controlled experiments: new hook, story type, visual rhythm, thumbnail clarity, episode length
- Don't overfit one viral outlier or promise results; compare like with like and learn over a meaningful window

## Current implementation boundary

The Android UI currently contains a local structured brief builder and local queue action. It does not yet call a research agent, audience analytics, generative AI, video rendering, QC models, review-player workflow, YouTube OAuth, or upload/scheduling. These are the next build phases. A queued plan is not an executing production job.
