# BMO Hub UI Rebuild — v1

## Intent
Replace the layered/overlapping command-hub presentation with a calm, responsive, phone-first interface. Preserve the existing local-first tools and backend entry points rather than deleting functionality.

## UI changes
- Single narrow content column with consistent spacing, panels, buttons, and typography.
- Remove duplicate old mascot from the hero so the true 3D companion is the single character focus.
- Make the WebGL BMO stage centered, with compact summon/greet/follow/stay/dismiss controls.
- Keep calendar/weather/season chips readable and compact.
- Use four compact portal shortcuts for World & Time, AI Systems, Commands, and Creator Lab.
- Keep chat dock pinned to the bottom with Android safe-area padding; give content bottom padding so it won't sit underneath the dock.
- Replace the old saturated, stacked neon CSS rules with a unified dark teal/blue visual system and responsive grid.
- Add a custom BMO-inspired Android launcher vector icon (turquoise handheld console, screen face, colorful buttons).

## Companion personality direction
Aim for an original, BMO-like friendly game-console companion spirit: upbeat, curious, playful, imaginative, loyal, gently silly, encouraging, and sometimes proudly dramatic about tiny tasks. Keep the dialogue original; do not copy exact show scripts, catchphrases, or voice performance. Give the character moods and animation cues (curious/listening/thinking/happy/idle), occasional puzzle-cube fidgeting, and warm short reactions. Never pretend to be a connected AI when offline.

## Current honest scope
This commit is a visual foundation and launcher-icon update, not a full production UI acceptance test. Existing local panels and controls remain in the page. Actual Android screen validation is still required. The offline chat now rotates through original playful status replies, but it is still not an AI conversation until a real backend is connected. The 3D companion remains the existing procedural WebGL model, not a finished rigged GLB character.
