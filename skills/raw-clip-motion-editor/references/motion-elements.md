# Motion elements (force real motion graphics, ban the "slop card")

## The banned look ("AI slop box")

A white rounded rectangle with a small dark pill label above it, a header row, a row of equal icon tiles with tiny captions, and a green "AUTO RUN ✓" / "4 ACCOUNTS LINKED ✓" pill. Variants: "TESTED & READY" banner, "SECURE VAULT" bar, "07:00 AM / DAILY SCHEDULED CLIPS" strip. It looks like a UI screenshot, it is mostly small text, and it just sits there. Shown for 5-10 s it is a slideshow.

Forbidden as the hero of a beat:
- any single card, box, panel, banner, bar or pill containing labels, icons and a status button;
- a pill label above a card ("ALL SOCIALS", "LIVE TESTED", "SET TIME");
- rows of equal icon tiles with captions, unless the tiles are **flying, multiplying or being picked** (the motion is the point, not the grid);
- green tick pills, "100% WORKING" style claims, checklists of text;
- an emoji or tiny logo as the only illustration.

A card may appear only as a **moving prop inside a bigger scene** (a clip card dragged along a timeline, a post card duplicating into three), never as the whole beat.

## Ready-made components (use these, do not guess)

Start from `assets/motion-primitives.tsx` (battle-tested v5 primitives with critically-damped zero-bounce glides, arrow-safe `<Line>`, smoothly absorbing `<Travel>`, Ken Burns `<Phone>`, distinct `9:16` `<Grid>`, `round`/`tile={false}` `<Logo>`, high-contrast `<Vault>`, type-safe `<Count>`), `assets/transitions-and-arrows.tsx` (`TransitionWrapper`, `CurvedRedArrow`, `groupBeatChains`), and `assets/motion-kit.tsx` (`CameraRig`, `Cursor`, `ProgressRing`, `DeviceFrame`, `Pin`, `Bubbles`). Copy them into `edit/src/` (inside the full pipeline they already live in `engine/src/shared/`; `motion-primitives.tsx` is the same file as `Motion.tsx`, and `<Logo src="x.svg">` loads `public/assets/logos/x.svg`) and compose every beat cleanly over an uncluttered airy studio backdrop (see `references/polish-and-craft.md` — do NOT clutter clean scenes with random floating square `Particles` or random `<Ring>` overlays). Never fall back to a static card.

## What to build instead

Each beat is a small **scene made of layered objects** (SVG/CSS, drawn flat with soft depth: shadow, overlap, parallax), with a camera. Pick the elements from the words, then animate them. Catalogue of building blocks (combine 2-4 per beat):

| Element | Moves like |
|---|---|
| device (phone, laptop, monitor, tablet frame) | slides in, tilts 4-8 degrees, screen content scrolls or plays |
| logo tile / app icon | drops in with a spring, orbits, snaps onto a hub, dims when not chosen |
| hub and spokes | lines draw themselves outward (stroke-dashoffset), a dot travels each line, items land on the hub |
| conveyor / path | items travel along a curved path through a lens, scissors, or gate |
| big number | counts up with ease-out, unit and label attach to it |
| progress ring / bar | fills in step with the spoken duration |
| waveform / equaliser | bars move with the voice, a cursor sweeps |
| clip strip / timeline | clips snap in, playhead sweeps, a cut line slices, a zoom lens grows |
| cursor | glides on a curve, clicks (ring + press scale), the target reacts |
| lock / key / shield | closes with a snap, a glow pulses once |
| clock / calendar | hand sweeps, pages flip, slots fill |
| map pin / globe | pin drops and bounces, a ring pulses, a red X or tick stamps |
| stack / queue | cards pile up with parallax, counter rises |
| speech bubble / chat | bubbles pop in one after another, typing dots, a word types |
| red X / green tick stroke | drawn on with a stroke animation, never a static glyph |
| particles | few small dots/plus signs drift with parallax |

Camera on every beat: slow push-in or pull-back (1.00 to 1.06 or reverse), slight pan, or parallax between near and far layers. Idle motion on the hero: float, tilt, pulse.

## Per-beat spec (EDL fields, checked by `make_beats.py --strict`)

```json
"on_screen": "GTA 6",
"camera": "slow push-in 1.00 to 1.06, parallax on the platform tiles",
"elements": [
  {"el": "game clip thumbnail (hero)", "anim": "scales in with spring, then pulses on the word 'GTA'"},
  {"el": "YouTube / Facebook / TikTok tiles", "anim": "fly in from three sides and orbit the thumbnail"},
  {"el": "dashed orbit line", "anim": "draws itself round the thumbnail"}
]
```

Rules: at least 2 elements (1 for a text-only punchline), each with an `anim`; the first element is the hero and must not be a card/box/panel/banner/pill; `camera` is never empty.

## Scene length: no slideshow

- A hero visual lives **at most 3 s** on its own. A scene that carries on (`"continues": true`) may chain at most **6 s in total**, and each beat in the chain must change something big at its events (new object enters, count rises, camera moves to a new part).
- Nothing on screen is unchanged for more than 1.5 s while the voice speaks. After rendering, `check_idle.py` watches the centre of the frame (where the hero lives) and fails stills of 1.5 s or more.
- If a voice stretch is long and has one idea, **add beats and new objects**, do not hold the picture: e.g. 8 s about "auto posting" = tile flies in (2 s) -> post duplicates to three platforms (2 s) -> clock hand sweeps to the schedule time (2 s) -> counter of posts rising (2 s).

## Self-check

- Could this frame be mistaken for a UI screenshot or slide? Then redesign it.
- Is there an object that travels, grows, draws itself or counts?
- Would the picture still make sense with the sound off?
