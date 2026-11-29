# Style: Clean Light Studio Minimal (`clean_light_studio`)

> **Best for:** Pure-audio / faceless explainers, AI workflows, listicles, productivity breakdowns.

## Visual Direction
- **Canvas:** Airy ice-white / soft sky diagonal studio gradient (`#FAFCFF → #EEF4FC → #E0ECFA`) with subtle slow-drifting radial light orbs. Zero dark clutter, zero random floating particles.
- **Negative Space:** Keep **65–85%** of the frame open. Never wrap hero objects in unnecessary UI cards or pill boxes.
- **Color Hierarchy:**
  - Ink / Headlines: `#0F172A`
  - Secondary / Muted: `#64748B`
  - Primary Blue: `#1E6FB8`
  - Brand Accent (adapt per video subject, e.g. Claude Terracotta `#D97757`)
  - Positive / Free / Success: `#10B981`
  - Negative / Limit / Warning: `#E0343B`

## Typography
- **Latin:** `Inter` (`600`, `700`, `800`)
- **Bangla:** `Hind Siliguri` (`600`, `700`, subsets `['bengali', 'latin']`)
- **Text restraint:** 0–2 punchy words on screen per beat (`0` words when the pure graphic tells the story). Never display the full spoken sentence, and **NEVER repeat a top header banner + tag pill + 2-line sentence across scenes**. Always `whiteSpace: 'nowrap'` on any short label/chip.
- **Anti-SaaS-Card Law (9:16 & 16:9):** Never stack white rounded-rectangle UI card boxes or badge/pill spam on every scene. Float large hero objects (`50–75%` of frame width), naked official logos (`tile={false}`), open-canvas graphs, and 3D device frames directly on the studio canvas, varying the composition on every single beat.
- **No bottom captions or top progress bars by default:** Do NOT add bottom subtitle/caption bars or top-edge progress bars unless the user explicitly asks for them.
- **Vector SVG Icons Only (Zero OS Emojis):** Never use raw Unicode/OS emojis (`📸`, `🔋`, `🔔`, `👍`, etc.) in Remotion UI or cards. Always use crisp custom SF-Symbols / Lucide-style vector SVGs inside clean squircle icon tiles.

## Motion Grammar
- **Physics:** Critically damped smooth cubic/spring motion — zero rubbery overshoot.
- **Scene Transitions:** Clean 5-frame sweep out to `0.0` opacity before the next scene enters (7-frame glide in) — zero ghosting.
- **Continuous Flows:** Group related UI beats into continuous chains so identical pages never blink/remount.
- **Spacing Law:** Minimum `90–120 px` clear margin between large icons/emblems and titles.
- **Audio:** Supports untouched clean raw voiceover (`48 kHz` stereo PCM WAV) OR subtle `-18 dB` UI SFX (`>= 0.45 s` spacing).
