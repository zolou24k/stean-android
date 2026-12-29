# BMO Living 3D Companion — Foundation Implementation

## Implemented in the Android WebView dashboard
- New offline-local `bmo-3d-companion.js` WebGL renderer, loaded from the app's bundled assets (no remote CDN dependency).
- Procedurally generated dimensional meshes for BMO's turquoise console body, screen, eyes, mouth, yellow buttons, arms, and legs; transform hierarchy supports character pose/motion.
- The 2D fantasy environment and ordinary dashboard remain 2D. The 3D canvas is embedded as the companion stage.
- Touch actions: Summon, Greet, Follow, Stay, Dismiss. Tap BMO to greet; drag on canvas to direct a short roam movement.
- Animation/state labels: idle, materializing/summon, greeting, walking, listening, thinking, speaking, happy, error, goodbye/dismiss. Speaking includes mouth movement. Chat input currently drives a demonstration listening/thinking/speaking sequence.
- Idle roaming is occasional and pauses while summoned or interacting; Follow brings BMO toward the stage center. Stay disables roaming/follow; summon restores character interaction.
- Reduced-motion preference suppresses autonomous roaming and reduces animation motion. Canvas rendering pauses when app page is hidden.
- WebGL failure reveals the existing classic mascot fallback.

## Honest boundaries / next engineering stage
- This is a working procedural WebGL character foundation, not a supplied high-detail GLB sculpt or professional skeletal animation package. Model proportions/materials and motion are basic and need visual polish and device QA.
- Current assistant chat remains offline placeholder text. Character states are locally demo-driven; there is no connected live AI/audio streaming or real speech lip-sync yet.
- Follow currently moves toward the in-app stage anchor, not a physical user/avatar tracked in a 3D world. There is no OS-wide overlay or background roaming.
- Verify actual appearance, touch responsiveness, GPU load, WebView compatibility, and long-session memory behavior on the user's Android device before calling this production-ready.

## Files
- `app/src/main/assets/bmo-3d-companion.js`
- `app/src/main/assets/offline.html`

## Build verification
GitHub Actions should build the Android APK for this branch. A successful Gradle build verifies packaging only; it does not replace real-device visual/runtime testing.
