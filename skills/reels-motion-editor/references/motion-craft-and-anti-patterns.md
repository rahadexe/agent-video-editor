# 9:16 Reels Motion Craft, Layout & Anti-Pattern Manual

Every rule here comes from real studio reviews and polish iterations on vertical `1080×1920` Reels. Apply these craft laws universally across **all** visual styles.

---

## 1. Ruthless Text Restraint (Almost Zero Text)

- **Default to 0 words** whenever pure motion graphics communicate the idea instantly (3D clips fanning behind a tool logo, multi-platform social feed cascade, collapsing cost meter, live editing layer stream into a phone).
- **Hard cap: 1–2 punchy words** only when the word itself carries critical meaning visuals alone cannot express (a brand name, a real verified price like `$20` or `$0`, a single-word rapid beat hit like `Cut` / `Color` / `কাট` / `কালার`, or the exact comment CTA keyword the viewer should type).
- **FORBIDDEN text clutter:**
  - Repeating top header banners (tag pill + 2-line sentence headline) across scenes.
  - Displaying the spoken sentence as on-screen text.
  - Giant promo headlines (e.g., *"100% Free Forever"*, *"Extra Subscription Fee"*) when a sleek cost-drop animation or metallic billing card + rising bar graph already communicates it cleanly.
  - Micro-labels, redundant status pills (`AUTO EDIT`, `VIRAL ↑`, `100% AUTO`, `ZERO MANUAL EDIT`, `STEP BY STEP`, `UP NEXT`, `STAY CONNECTED`), em-dashes (`—`), or inline text checkmarks (`✓`).
  - **Truthful numbers only:** Never invent unstated figures, and avoid ambiguous strings like `$$$` at small sizes where they can misread as numbers (use exact verified figures like `$20` when applicable).

---

## 2. Clean Frame & Hero Scale Proportions (`1080×1920`)

- **65–85% Open Studio Canvas:** Float large hero visuals (`50–80%` of frame width) directly on the studio backdrop. **NEVER stack white rounded-rectangle SaaS dashboard card boxes on every scene.**
- **Commanding Hero Presence (Avoid Undersized Hollow Layouts):**
  - Solo Hero Brand Emblem: `420–520 px`
  - Precision Studio Aperture Dial: `540–620 px` diameter
  - 3D Device Frames (Smartphone / Metallic Card / Cinema Player): `540–900 px` wide
  - Open-Canvas Graphs: `800–880 px` wide (`x = 100..980`), enriched with subtle rising architectural columns or gradient area fills so lower halves feel full, grounded, and balanced with upper dials/cards.
- **Reels Platform Safe Zone:** Keep vital focal objects comfortably inside `y = 220..1640` and `x = 70..1010` so Instagram Reels / Facebook Reels / YouTube Shorts bottom captions and right-side buttons never cover them.
- **Zero Unasked Chrome:** Do **NOT** add a top-edge progress bar or bottom subtitle bar unless the user explicitly asks for them.
- **Clear Breathing Room:** Maintain `>= 100–130 px` clear vertical margin between outer bounding edges of stacked focal elements (measured from outer rims/bezels, never from centers).

---

## 3. Silky GPU Motion Physics (Zero Stutter, Zero Cheap Slides)

- **Always Use Subpixel `translate3d(...)`:** NEVER animate CSS layout `left` or `top` on sliding or fanning elements (browsers round layout coordinates to integer pixels, causing stepped/choppy movement). Anchor elements at a fixed `left`/`top` and animate exclusively with `transform: translate3d(calc(-50% + ${dx}px), calc(-50% + ${dy}px), 0)`.
- **Silky Fan-Outs & Progressive Stagger:**
  - Never pop 4 flanking cards outward simultaneously after a sudden pause using harsh initial velocity (`Easing.out(Easing.cubic)`).
  - Stagger inner pairs (`±1`) smoothly ahead of outer pairs (`±2`), use smooth `Easing.inOut(Easing.cubic)` or `Easing.bezier(0.25, 0.9, 0.3, 1)`, fade opacity gently in sync with spread, and keep a subtle continuous breathing drift so motion never halts abruptly.
- **In-Place 3D Morphs Over Awkward Side-Slides:**
  - Never desaturate a brand logo to muddy gray and slide it off into a top corner while the next logo slides in sideways.
  - Use an **in-place 3D Coin-Flip Morph (`perspective(1400px) rotateY(0° → 90°)` → `rotateY(-90° → 0°)`)** with clean volumetric lighting (avoid muddy yellow-green halos on bright light-studio canvases).
- **Zero Bounce / Zero Aimless Wobble:** Critically damped cubic/bezier glides only; never rubbery overshoot springs or aimless jitter.
- **Zero Ghosting Between Scenes:** Sweep the outgoing scene cleanly to exact `0.0` opacity over its final `5` frames before the incoming scene glides in over `7` frames.
- **Zero Static Stalls:** Keep subtle continuous `<Cam>` zoom (`1.00 → 1.045` alternating push-in / pull-back) plus active internal motion so no stretch ever sits frozen for `> 1.0 s`.

---

## 4. Technical Pixel-Perfection Checklist

| Failure Mode (NEVER DO THIS) | Studio Standard (DO THIS INSTEAD) |
|---|---|
| Basic padlock circle stuck on a brand logo corner | Realistic **3D Metallic Subscription Card** (embossed gold EMV chip, contactless waves, diagonal gloss sweep, real price + brand logo) |
| Generic flat circle icons (`Film` + `Star`) connected by straight sticks | Authentic motion workflow (**3D Prompt-to-Edit Engine** executing live Cut → Motion → Color rows into a clean Export Play Ring) |
| Flat concentric radar circles + tiny speech bubbles for "everyone is talking" | **3D Multi-Platform Social Feed Cascade** (official vector logos like YouTube, Facebook, Instagram, TikTok + live buzz waveforms + rising trend arc) |
| Copy-pasting the same opening hook layout from a previous video | Invent a **fresh opening structure** per video (e.g., 5-Clip 3D Vertical Cover-Flow Fan vs. 3D Device Showcase vs. Split Contrast) |
| Connector lines poking OVER a phone bezel into blank screen space | Seat SVG connector beams **strictly behind** the phone (`zIndex: 12 < Phone zIndex: 25`), horizontal & level, terminating flush at the outer bezel edge |
| Straight vertical/horizontal SVG gradient disappearing (`width=0` bbox) | Always add `gradientUnits="userSpaceOnUse"` with explicit `x1, y1, x2, y2` on linear gradients for straight lines |
| Curve tip dot floating behind or ahead of the SVG stroke tip | Match `strokeDasharray`/`strokeDashoffset` to the exact Bézier arc length and compute tip `(x, y)` from the exact quadratic Bézier formula `B(u)` |
| Colored logo losing contrast inside a colored preview frame | Seat the logo inside a crisp white circular badge (`round bg="#FFFFFF"`) whenever placed over a saturated colored interior |
| Cursor clicking off-target below/beside a Subscribe or Send button | Compute exact button center `(x, y)` and verify cursor + `TapRipple` alignment visually on a rendered still |
| Stretching a blurry mobile channel screenshot on the outro | Tight-crop only the circular avatar & featured thumbnail, and render channel name, `@handle`, stats, and Subscribe button in sharp vector typography |
| Raw OS / Unicode emojis (`🔥`, `✂️`, `🔔`, `👍`) | 100% custom crisp Lucide / SF-Symbols-grade vector SVGs + official brand logos |
| Guessing rapid list word timings (`Cut, Caption, Color`) | Measure the actual 50 ms RMS audio waveform envelope and lock every visual hit to the exact syllable onset |
| Leaving retakes from weak CPU transcription inside the final voice | Audit the clean cut directly by ear and verify `0 ms` duration diff with zero false starts or repeated lines |
