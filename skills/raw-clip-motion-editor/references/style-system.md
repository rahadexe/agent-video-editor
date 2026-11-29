# Motion-graphic style system

This is the **style DNA** taken from a reference video the creator liked (16 s explainer, light-blue theme, voice plus tiny UI sounds, no music). It tells you how the screens should *feel*: how much empty space, which type, how things move. It does **not** supply artwork. The reference's own elements (the Claude badge, price tag, wallet, Gemini card, orbiting icons) must not reappear unless the new script is about the same thing. Design each beat's visual from its own words: see `visual-translation.md` and `mockup-kit.md`.

Hex values were estimated by eye from frames, so treat them as a starting point.

## Measured proportions of the reference (use for colour and spacing only; text amount and object size follow `less-text-more-motion.md`, which wins)

- Roughly **86% of every frame is empty background**; text, cards and illustrations together cover about 14%. This generous emptiness is what makes it look premium. Resist filling space.
- Everything sits inside a **vertical band from about 19% to 74% of the frame height**, centred. The top and bottom fifth stay empty.
- Text starts about **5-7% from the left edge**, left-aligned, 1-3 short lines.
- The illustration or mockup is a **single card of about 35-40% of the frame width and 40% of its height**, placed in the right 40% of the frame and vertically centred.
- Body text height is about 5-6% of frame height (around 60-65 px at 1080p), bold. Emphasis words are the same size, heavier and coloured, not bigger by much. Hierarchy comes from weight and colour, not from size jumps.
- One focal point at a time: either the text or the card moves, rarely both at full intensity.


## Contents
- Layout
- Palettes
- Text animation
- Colour coding of words
- Illustration and cards
- Pacing and transitions
- Sound effects
- Hype accents (optional)

## Layout

- Compose each beat around one large hero visual (45%+ of frame width) with a short label on or beside it. Vary the arrangement beat to beat (centre, two objects, row, hub, full-bleed); consistency comes from fonts, colours and easing, not from a fixed split.
- Text is a label, number or tag of 1-3 words (a punchline card may have up to 6). Never the spoken sentence.
- One centred "emphasis card" layout (white rounded card, soft shadow, optional big tick or cross behind) for the single most important sentence of a section, such as the relief or the warning.
- Safe margins: 6% on every side. Nothing important in the bottom 12% (platform UI).

## Palettes

| Token | A. Clean Light | B. Dark Pro | C. Hype |
|---|---|---|---|
| bg-from / bg-to | #EAF2FB / #CFE0F5 | #0B1220 / #131C31 | #000000 / #B80F0F |
| blob / shapes | #8DB6E8 | #1B2A4A | #FF2A2A |
| text | #0F172A | #F8FAFC | #FFFFFF |
| accent (good, tools) | #1E6FB8 | #22D3EE | #E8FF2B |
| negative (price, pain) | #E0343B | #FB7185 | #FFFFFF |
| positive (free, done) | #1FB56B | #4ADE80 | #E8FF2B |
| warm card | #F0A070 | #F59E0B | #FFB020 |

Background: a diagonal gradient with 2-3 large soft wave shapes. One big rounded blob sits at the bottom-right and shifts position slightly on every scene change, which gives continuity without a hard cut.

## Text animation

- Animate **by word**, in step with the voice: a word appears at its Whisper `start` time. Never animate by character (it breaks Bangla conjuncts, see `bangla.md`).
- Entrance: fade in from blur (8 px to 0) with a 12 px upward slide, about 8 frames at 30 fps, spring or ease-out.
- Some content words (the last word of a phrase, a number) may arrive 3-4 frames later and blurred, then sharpen: it makes the phrase feel like it lands.
- Exit: whole text block fades and slides 16 px down over 6 frames when the beat ends, 2-3 frames before the next block enters.
- Weight: Bold for body words, ExtraBold for emphasised words. Size: 64-76 px at 1080p for body, 88 px for emphasis.

## Colour coding of words

This is what makes the style readable at a glance. Apply it automatically from the transcript:

- **Accent colour**: tool names, features, benefits (Gemini, unlimited, premium).
- **Negative colour**: prices, costs, problems, "no/not" words, warnings. A thin underline in the same colour under the key problem word is allowed once per scene.
- **Positive colour**: free, done, success, results.
- Everything else: text colour. At most 2 coloured words per line.

## Illustration and visual actors (the *look*, not the subjects)

Keep the look clean, modern, flat-with-soft-depth, and uncluttered—always choose subjects directly from the creator's words (see `polish-and-craft.md` for spacing and anti-patterns):

- Crisp vector SVG icons and official brand SVG logos (never blurry raster crops). Natural non-square emblems float with `tile={false}` and soft drop shadow; icons over circular gears use a circular `round` badge.
- Sleek `9:16` smartphone frames with smooth Ken Burns zoom or muted video (never choppy rapid screenshot swaps).
- Counters: bold tabular numbers (`fontVariantNumeric: 'tabular-nums'`) rolling smoothly with `Easing.out(Easing.cubic)` directly on the canvas—no bloated UI boxes around them.
- Pricing / value: slashed muted `$$$` → curved green arrow → clean elevated `LOW COST ↓` badge (never cartoonish floating coins or invented dollar figures).
- Flows / multi-step actions: crisp 3-column icon steps (`1 → 2 → 3`) lighting up green with checkmarks on the exact spoken words, or authentic minimal app/browser UIs when explaining a bot or login flow.

## Pacing and transitions

- New text phrase about every 1.5-2.5 s. New illustration about every 2.5-3.5 s.
- No hard cuts inside a motion-graphic section. Elements scale from 0.9 to 1 with fade as they enter, and fade/shrink out.
- Switching from raw footage to a motion-graphic scene: 8-frame cross-dissolve, or the screen recording shrinks into a rounded card and the scene grows around it. Return the same way.
- Section titles ("ধাপ ২"): a chapter card of about 1.2 s, big number plus short title, never longer.

## Sound effects

Small, quiet, tied to a visual event. Roughly -18 dB relative to the voice.

| Event | Sound |
|---|---|
| Illustration or card enters | soft pop |
| Number counting | quick ticks, stop with a tiny ding |
| Zoom in on raw footage | very light whoosh |
| Click highlight | tiny click or tick |
| Success / "free" moment | short rising two-note ding |
| Chapter card | slightly bigger whoosh |

Rule: no sound on every text word. If two SFX would land within 0.4 s, keep only one.

## Hype accents (optional, palette C)

Use only for a 3-6 second hook or a "money/secret" moment, never for tutorial steps.

- Yellow brush-stroke highlight behind a key figure, with the number typing or counting up inside it.
- Desaturated subject cut-out on a saturated gradient background (selective colour).
- A dashed orbit/arrow line that a small icon (brain, coin) flies along.
- Fast cuts every 0.8-1.5 s and a quiet rising music bed.
- Four-panel split screens are possible but make the screen too busy for a tutorial. Prefer a single focus.
