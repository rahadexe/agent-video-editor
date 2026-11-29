# Opening Hook & High-Impact Visuals

Use this guide for the **opening hook** (the first 5–15 seconds before the tutorial screen begins) and for high-energy promise/result beats. Keep tutorial explanations in the calm light studio style (`style-system.md`).

> **Surface rule:** Default to a **clean, bright airy studio backdrop** (`#FAFCFF → #EEF4FC → #E0ECFA`) with subtle soft color auras matched to the topic—NEVER default to muddy dark-red or near-black backgrounds unless the creator explicitly requests dark mode (`polish-and-craft.md`).

## How to make the opening 10 seconds magnetic (out-of-the-box craft)

1. **Break out of generic flat templates:** Never open with a plain dashed-ellipse orbit or a static text slide. Use **true 3D perspective depth (`perspective: 1400px`)**:
   - Example: **3D Cover-Flow Viral Gallery** — real vertical clips fanned symmetrically left and right (`rotateY(±17°)` inner, `rotateY(±28°)` outer) flanking a centered 3D-tilted hero emblem, with a subtle parallax editorial watermark (`rgba(15,23,42,0.038)`) drifting behind and a soft topic-matched ambient glow.
2. **Real living media inside sleek device frames:** Show real muted clips (or smooth Ken Burns zoom + gentle `0.8 s` crossfade) inside `9:16` smartphones with platform emblems cleanly above—one phone per named platform, gliding in with critically-damped cubic ease-out (`outC`, zero bouncy shake).
3. **Pure minimal impact beats (2 hero elements max):**
   - For growth: clean rising bars + exact quadratic Bézier green trend curve with the platform logo mathematically locked to the curve tip + rolling counter.
   - For earnings/results: sleek clip with sweeping circular upload ring (`↑ → ✓`) → single curved arrow → giant free-floating rolling `$` counter directly on the studio canvas + rising emerald curve underneath (zero white UI boxes, zero cartoon coins, zero clutter).
4. **Tight pacing (`2–3.5 s` per beat):** Every spoken phrase triggers a clear visual state change (`0.1 s` early, never late), and transitions into the tutorial screen with a silky 12-frame rounded-card reveal (`TransitionWrapper`).

## Optional Dark Hype Mode (only if the creator explicitly asks for dark/aggressive style)

Only when requested by the creator:
- Deep charcoal/navy field (`#0B1220 → #131C31`) with high-contrast accent yellow (`#E8FF2B`) or electric cyan (`#22D3EE`).
- Keep the exact same anti-clutter rules: 1–2 focused hero elements per beat, zero muddy red/brown gradients, zero messy 4-box collages, and crisp high-contrast badges for all logos.
