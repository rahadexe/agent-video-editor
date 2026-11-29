# Motion Graphics Craft, Spacing & Anti-Pattern Manual

This manual defines what makes a tutorial motion-graphics video look **studio-grade**—and, just as importantly, **what makes it look amateur or sloppy so you never do it**. Apply every rule here universally to any topic, language, or brand.

---

## 1. Core Philosophy: True Motion Graphics (Not Fake Movement)

Real motion graphics means **visual ideas transforming in step with the voice**. Every `2–4 s` beat must either advance to a **new scene** or **meaningfully evolve** the current one.

### The 5 Forbidden Fake-Motion Traps (NEVER DO THESE)
1. **Scene Recycling / Flash-Back & UI Page Blink-Out:** Never let a scene or app UI finish, fade out/vanish, and then pop the exact same page right back in on the next beat!
   - *Rule:* Dispatch distinct ideas by unique `beat.mockup` keys. Whenever a multi-beat sequence operates inside the **same app/UI stage** (e.g., focusing a prompt box → typing words → clicking Send → output file appearing; or stacking chat messages → sending a new prompt → scanning history; or holding an End-Screen video slot while the left headline updates), **mount that entire multi-beat UI workflow inside ONE continuous unbroken `<Sequence>`** (`groupBeatChains` / continuous stage container) so the UI page NEVER unmounts, blinks out, or re-enters!
   - *Transition hygiene (ZERO double-exposure ghosting):* Never overlap two unrelated transparent scenes for 8–12 frames on top of each other, which causes faint double-exposure ghosting of the previous graphic behind the new scene. Instead, sweep the outgoing scene cleanly to **EXACT `0.0` opacity** over its final `5` frames (`[baseDur - 5, baseDur]`, subtle `scale: 1 → 0.97` & `translateY: 0 → -16px`) right BEFORE the incoming scene glides in cleanly over `7` frames over the persistent studio backdrop!
2. **Aimless Wiggle / Bouncy Shake:** Never fake "motion" by making static objects bounce, overshoot, or shake aimlessly.
   - *Rule:* Motion must carry meaning (a line draws, an object travels and absorbs, a ring fills, a counter rolls, a 3D gallery fans out, a switch flips state). Use **critically-damped cubic ease-out (`Easing.out(Easing.cubic)`)** for entrances—never bouncy overshoot springs (`damping: 10–12`) on slides.
3. **Cluttered UI-Card Deck / Scattered Pill Spam ("হিজিবিজি" / Slideshow):** Never pack 6–12 tiny widgets, pills, traffic lights, or scatter 5+ repetitive pills across the canvas when 1–2 pure hero elements floating cleanly on generous `70–85%` open negative space communicate the idea cleanly in 2 seconds.
   - *Floating UI over boxed screenshots:* When recreating an app UI (like Claude) from a reference screenshot, prefer **clean floating editorial UI components** (the prompt composer, chat thread, or zoomed `+ New Chat` action) over the crisp Clean Light Studio canvas (`#FAFCFF → #E0ECFA`) rather than shrinking a noisy full-window desktop screenshot inside a hard rectangle or using muddy beige tints that clash with emerald/red/blue status colors.
4. **Held / Frozen Screens & Boring Static Cards:** Never hold one unchanged visual for more than `1.5 s` while speaking, never hold a single static boxed card for `3–5 s` (split into 2 lively open-canvas motion phases instead), and never leave `12–25 s` static talking stretches untouched inside raw screen footage (`RAW` → split cleanly into `RAW → MG → RAW`).
5. **Element Collisions / Squished Spacing ("চিপকা"):** Never let adjacent elements kiss or overlap (e.g., an emblem touching the left edge of a progress bar or text). Enforce **≥ 80–120 px clear gap** measured between outer bounding edges on every horizontal and vertical pairing.
6. **Zero AI-Slop Punctuation, Inline Ticks & Emojis:** NEVER use em-dashes (`—`), en-dashes (`–`), unnecessary hyphens (`-`), inline text checkmarks (`FREE ✓`, `DONE ✓`, `LIMIT RESET ✓`), or generic emoji icons (`💡`, `📝`, `↺`) anywhere in on-screen video text or UI labels. Use pure SVG icons and keep English pills refined (`fontWeight: 700` Bold with clean tracking — never chunky `900` Black inside small pills).
7. **Ruthless Visual Minimalism & Symmetrical Centering:**
   - **Never repeat in text what the visual already says:** If a gauge or ring already displays `0%`, drop redundant `LIMIT 0%` below it. If a folder icon already displays `ZIP`, drop filename pills (`backup_70.zip`) everywhere except inside actual chat attachment chips. Strip redundant pills like `FREE`, `LIMIT RESET`, `ONLY CLAUDE`, `NO EDITING SOFTWARE`, `Claude Free plan`, `SAVED ON YOUR PC`, or sub-captions inside `01/02/03` circles.
   - **Re-center after every removal:** Whenever you remove a bottom/side label, recalculate `(x, y)` so remaining elements sit symmetrically centered around `(0, 0)` with equal left/right and top/bottom canvas margins.
   - **Hero presence on 1080p/4K:** Avoid undersized elements floating in vast empty space; scale smaller centered scenes up by ~`1.10–1.15×` while staying cleanly inside safe margins.
   - **Zero layout jump on dynamic UI:** When attaching files or revealing rows inside a prompt box, smoothly animate container `maxHeight` and `marginBottom` from `0` instead of abrupt conditional DOM mounting.
   - **Optical alignment & dead-center strikes:** When an icon rides a curved Bézier line (`curve={c}`), track `y = 2·u·(1-u)·c` minus the icon's optical body offset. When crossing out multiple cards, lock an individual `<Cross />` dead-center on EACH card's exact `(x, y)`.
   - **High-contrast thumbnail overlays & truthful platform badges:** Smoothly apply a deep dark scrim (`rgba(8,12,24,0.64)`) + dimmed brightness over a video thumbnail before popping an alert badge (no stray corner platform icon). On end-screens, show only platforms where the video actually publishes (e.g., YouTube + Facebook), keeping Telegram strictly on its dedicated channel CTA beat.
   - **No clipped legacy widgets:** Never reuse a legacy editor component with clipped bottom tracks or leftover project thumbnails — render clean unclipped custom vector windows.

---

## 2. Spacing, Proportion & Visual Hierarchy Laws (1920×1080)

Good spacing is what separates clean studio design from cramped AI output:

- **Generous negative space:** Keep `65–85%` of the frame airy and uncluttered. Every beat should have **1 primary focal point** (or 2 balanced opposing/connected elements)—never a crowded collage.
- **Minimum clearance between graphics and titles (`90–120 px`):**
  - Always measure clearance from the **outermost edge** of a graphic (gear teeth, phone bottom bezel, orbit bottom, vault rim)—NEVER from its center coordinate!
  - If a `410 px` rotating gear is centered at `y = -55`, its bottom teeth reach `y = +150`; place the title below at `y = +260..275` (`>= 110 px` breathing room).
- **Safe margins:** Keep all important text and icons inside a `6%` horizontal / `10%` vertical safe zone.
- **No wrapping inside chips/pills:** Always apply `whiteSpace: 'nowrap'` and generous horizontal padding on short badges/chips (`+38% ↑`, `LOW COST ↓`, `UPLOADED ✓`) so arrows or icons never drop onto a second line.
- **Protect vertical clip captions:** Never stamp a floating badge on top of a vertical video clip's upper text area. Keep the clip completely unobstructed (place progress rings or status badges outside the frame edge or cleanly on a bottom corner).
- **Clean Outro Hierarchy:** Never orbit or scatter logos over a centered sign-off headline (`THANK YOU`). Use a crisp vertical stack:
  1. Single clean hero emblem above (`y = -185`)
  2. Unobstructed centered headline (`y = +10`)
  3. Thin animated gradient accent bar (`y = +102`)
  4. Small symmetric emblem row neatly below (`y = +235`, `>= 120 px` clear of the headline)

---

## 3. Shape Harmony, Surface & Color Contrast

- **Clean airy studio backdrop (default):** Soft bright diagonal gradient (`#FAFCFF → #EEF4FC → #E0ECFA` for intro/hook; `#F4F8FE → #D5E6F8` for calm explanations) with 2 gentle drifting `radial-gradient(...)` light pools.
  - Keep dark backgrounds strictly opt-in (only when the creator explicitly requests dark mode).
  - Never scatter random floating square/dot `Particles` or decorative concentric `<Ring>` overlays on clean scenes.
- **Brand logo discipline:**
  - Always prefer **crisp official SVG vector logos** over zoomed raster screenshots or mascots.
  - **Natural silhouettes (`tile={false}`):** Non-square emblems and wordmarks float directly on the canvas with soft `drop-shadow`—never trap them inside mismatched rounded white squares.
  - **Circle-on-circle harmony (`round`):** Whenever a logo sits centered on a circular rotating `<Gear>` or circular ring, ALWAYS place it inside a **perfect circle (`round`) badge**—never a square tile over a round gear.
- **Container interior contrast:** Never place a vivid colored logo (e.g., bright blue) directly on a clashing dark saturated interior (e.g., dark green vault). Always seat the logo inside a crisp white rounded app-badge over a cohesive deep sapphire/slate interior (`radial-gradient(circle, #1D4ED8 0%, #0F172A 76%)`).

---

## 4. What Looks Bad — NEVER Do This (Anti-Pattern Blacklist)

Check every single beat against this table before rendering:

| What Looks Bad (FORBIDDEN) | Studio Standard (DO THIS INSTEAD) |
|---|---|
| Muddy dark/red-brown opening background | Clean bright studio gradient + optional soft topic-matched ambient aura behind the hero |
| Random floating squares (`Particles`) or expanding `<Ring>` overlays | Pure uncluttered canvas; every moving element directly illustrates the spoken idea |
| Overshoot/bouncy spring slides (`from="bottom"` shaking) | Critically-damped `Easing.out(Easing.cubic)` glide entrances (`assets/motion-primitives.tsx` `Wrap`) |
| Instant boolean position jump (`flag ? -540 : -420`) | Smooth continuous interpolation (`mix(-420, -540, seg(t, t0, t1, outC))`) |
| Choppy `0.25–0.35 s` screenshot jumps inside a phone | Muted live video OR continuous Ken Burns zoom (`1.0 → 1.14`) + smooth `0.8 s` cubic crossfade |
| Square-ish thumbnails or duplicate clips in a multi-clip grid | Proper `9:16` smartphone frames with distinct clips (`Grid`) |
| Flowing line dots poking out past the arrowhead | Dots travel only `u ∈ [0.05, 0.78]` and fade cleanly before the triangle tip (`Line`) |
| Flying clips colliding on top of destination logos | Render `<Travel>` behind logos (`z: 14`), shrinking (`scale → 0.18`) and fading (`opacity → 0`) over the final `28%` so items absorb cleanly |
| Icon drifting off the tip of a drawn growth curve | Calculate icon `(x, y)` from the exact quadratic Bézier formula `B(p) = (1-p)²P0 + 2(1-p)p·P1 + p²P2` |
| Arrow going to only 1 logo when 2+ platforms are shown | Animate symmetric curves, flying clips, and ticks to **every** shown platform; if 4 platforms are spoken, show all 4 |
| Number/visual contradiction (e.g., `10 CLIPS` over 5 phones) | Match visual count to spoken/displayed count (`5` phones expanding cleanly to a `2×5` grid of `10` phones) |
| Invented numbers never spoken by the creator | Never fabricate hours, prices, or percentages—use truthful labels (`MANUAL` vs `AUTO`, slashed `$$$` vs `LOW COST ↓`) |
| Cartoonish floating `$` coins or unrelated off-topic icons | Minimal free-floating rolling `$` figure + clean rising trend curve, or clean 3-step sequential flow (`1. STEP → 2. STEP → 3. STEP`) |
| Cluttered multi-widget white dashboard box ("হিজিবিজি") | Strip to 2 pure hero objects floating directly on the studio canvas (e.g., clip with upload ring → giant rolling number + curve) |
| Broken/clipped chat bubbles inside an empty rectangle | Authentic mini mobile/browser UI (app header, `START`/`LOGIN` button tapped by cursor → clean response + inline buttons) |
| Text kissing gear teeth or icons orbiting over `THANK YOU` | Minimum `90–120 px` vertical gap from outer graphic edges; clean vertical outro stack with zero overlap |
| Abrupt hard cut between `MG` and `RAW` screen | Smooth `12-frame` (`0.40 s`) overlapping rounded-card reveal (`MG → RAW`) and cross-dissolve (`RAW → MG`) via `TransitionWrapper` |
| Guessing RAW arrow `[x, y]` coordinates or repeating arrows | Extract the exact raw frame at the arrow timestamp, inspect where the cursor hovers, and calibrate `[x, y]` pixel-accurately |

---

## 5. High-Retention Opening Hook (First 5–10 Seconds)

The opening seconds earn the viewer's attention—avoid flat generic templates (like a basic dashed orbit):
- **Use true 3D depth (`perspective: 1400px`):** e.g., a symmetric **3D Cover-Flow** of real vertical clips fanning outward on both sides of the hero emblem (`rotateY(±17° / ±28°)`), backed by a giant ultra-subtle parallax editorial watermark (`rgba(15,23,42,0.038)`) and a soft topic-matched ambient glow.
- **Follow with pure visual clarity:** Exact Bézier growth curve with locked logo riding the tip → ultra-minimal 2-element upload-to-earn beat (`9:16` clip with circular upload ring `↑ → ✓` → giant free-floating rolling earnings counter + rising emerald curve).

---

## 6. Voice-Locked Sync & Static Screen Detection

- **Never split a beat mid-phrase:** Align every beat boundary to natural phrase breaks in the transcript.
- **Waveform-verify rapid lists:** Interpolated timestamps (`align_words.py`) can drift `0.5–1.5 s` during rapid 3–4 word lists (e.g., *"Download, Cut, Caption"* or *"Facebook, Instagram, TikTok, YouTube"*). Always verify exact syllable onsets on the actual audio waveform/RMS envelope before locking cue timestamps.
- **Catch mid-tutorial static talking spans:** Audit long `RAW` segments for `12–25 s` stretches where the screen sits frozen while the narrator explains a concept. Split cleanly (`RAW → MG → RAW`) with non-colliding child IDs (e.g., `5 → 5, 51, 52`).
- **Keep `MG ↔ RAW` transitions 100% lip-synced:** Extend the outgoing `<Sequence>` by `12 frames` underneath (`zIndex: idx + 1`) while mounting the incoming `RAW` `<Sequence>` at its exact `from = Math.round(seg.start * fps)` so `<OffthreadVideo startFrom={from}>` never drifts by even 1 frame.

---

## 7. Engineering & Render Performance Rules

- **Zero CSS `filter: blur(40px)`:** Always use `radial-gradient(...)` for ambient soft glows (3–5× faster CPU rendering in Remotion).
- **Mandatory pre-render gates:**
  1. `python scripts/make_beats.py --edl edl.json --validate --strict` → **0 errors, 0 warnings**
  2. `npx tsc --noEmit` → **0 errors**
- **Remotion render flags (Windows):**
  - Always pass `--browser-executable="C:\Program Files\Google\Chrome\Application\chrome.exe"` to avoid headless-shell `spawn EFTYPE`.
  - For 50% preview renders, ALWAYS use `--scale=0.5` (`960×540`, even H.264 dimensions—never fractional scales like `0.6667`).
  - **1080p Standard (fast):** `--codec=h264 --crf=18 --pixel-format=yuv420p --image-format=jpeg --jpeg-quality=95 --concurrency=<60–75% of logical cores>`
  - **1080p Master High Quality (zero gradient banding):** `--codec=h264 --crf=16 --pixel-format=yuv420p --image-format=png --audio-bitrate=320k --concurrency=5` (~17 min for 2m45s on 8-core Windows)
  - **Native 4K UHD (`3840×2160` Master):** `--scale=2 --codec=h264 --crf=16 --pixel-format=yuv420p --image-format=png --audio-bitrate=320k --concurrency=4` (~42 min for 2m45s on 8-core Windows; keep concurrency at 4 so 4K Chrome tabs never exhaust RAM)
  - Stop any live Remotion Studio server before starting a full 1080p or 4K render so all CPU cores stay free.
