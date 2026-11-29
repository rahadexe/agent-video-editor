# Designing motion-graphic scenes

The creator's main complaint about weak motion graphics: one scene stays for 15-20 s with only the voice talking over a static background. Everything below exists to prevent that, and to keep each screen clean.

## Contents
- Core rules
- Word-level sync (follow every phrase)
- Beat rhythm
- Scene templates
- Transitions
- Ambient motion
- Minimal screens and spacing
- Long videos (8-10 minutes)

## Core rules

1. **Something new every 1.5 seconds or less.** Beats last 1.5-4.5 s, and inside each beat a word-synced event changes the visual at least every 1.5 s (see below). A beat above 4.5 s, or a gap above 1.5 s without a change, is a defect. `scripts/make_beats.py --validate` enforces this.
2. **A long motion-graphic section is a sequence, not one scene.** 20 s of voice = 6-9 beats, each with its own template, joined by smooth transitions.
3. **Never the same template twice in a row**, and avoid reusing a template within 3 beats.
4. **Nothing on screen without a reason.** If an element does not help the viewer understand the sentence being spoken, remove it.
5. **Everything arrives and leaves smoothly.** No element pops in or out without easing.
6. **Picture over text.** Follow `less-text-more-motion.md`: a big hero visual per beat, at most a 1-3 word label, never the spoken sentence. Where this file or `style-system.md` seems to ask for more text or a small card, that file wins.

## Word-level sync (follow every phrase)

The picture follows the voice **word by word**, not just beat by beat. A beat is a stage; what happens on it is cued by the words.

- Every beat carries `sync_events`: moments tied to a spoken word, each with an `action` describing what changes on screen at that exact word. `make_beats.py` proposes the words (the first word of the beat, numbers, tool names, turns such as "কিন্তু", "এখন", "তারপর", and any word that would otherwise leave a gap longer than 1.5 s). You write the `action` for each.
- The change starts **0.1-0.2 s before the word is spoken**, so the eye arrives as the ear does, and settles by the end of the word.
- Good actions are changes *inside* the visual: a new bubble types out in the chat, a toggle flips, a file chip lands in the prompt box, a number counts up, a tick appears on the next list row, the cursor clicks Allow, an arrow moves to the next node. Bad actions: "background shifts", "glow". They change nothing the viewer can read.
- **Maximum 1.5 s between two events in a beat** (counting from the beat start and to the beat end). If a stretch is longer, add an event on a word inside it. (`--validate` allows 0.3 s of slack on top, because word times from `align_words.py` are only accurate to about ±0.3 s.) This is what stops a scene from feeling stuck.
- One event per word at most, and at least 0.6 s apart, otherwise the screen is jittery. Quiet filler words get no event.
- Example, voice: "প্রথমে Telegram-এ বটে জয়েন করতে হবে" (3.4 s). Events: "প্রথমে" the messenger window slides in; "Telegram-এ" the header shows the channel name; "বটে" a bot bubble types out; "জয়েন" the Join button pulses and a tick lands.
- `t` in the EDL is the time of the **spoken word**. The lead is applied in code, not stored: `const LEAD = 0.15;` and an event fires at frame `Math.round((t - LEAD - beat.start) * fps)` (never below 0). Text that shows a spoken word appears at that same frame, never later than the word.
- If the transcript came from `align_words.py` (estimated times), lean on the lead and on phrase starts rather than single short words, and re-check a few events against the audio.
- Implementation: in Remotion, convert each event time to frames relative to the beat start (as above), and drive each component's state from them: `const step = events.filter(e => frame >= e.f).length`. Components render different states for `step` 0, 1, 2, ... so adding an event is adding a state, not rewriting the scene.

The check is mechanical: `make_beats.py --validate --strict` rejects beats with a gap above the limit or an event without an action, and after rendering `check_idle.py` finds any stretch where nothing on screen changes (see SKILL.md).

## Beat rhythm

- Beat length 1.5-3.5 s. Short beats for punchy statements, longer ones (up to 4.5 s) when a diagram needs time to build.
- Inside a beat: the text starts with the voice, the visual starts 0.1-0.2 s earlier or at the same time, and both settle before the beat ends. The last 0.3 s is for the exit.
- Overlap beats by 6-8 frames: the next beat starts entering while the last one leaves, which is what makes it feel continuous.

## Scene templates

Names match the `template` field in the EDL. A template is a **layout and motion pattern**, not finished artwork: the pictures inside it come from the beat's `visual_brief` and the mockup kit (`visual-translation.md`, `mockup-kit.md`). `price-tag` means "a cost is being shown, with a pendulum-style tag and a stamp"; it does not mean "draw the reference video's Claude badge". Use each template for its meaning, not at random.

| Template | Use when the voice... | What is on screen |
|---|---|---|
| `hook-question` | opens with a question or a bold claim | big question text, one simple device mockup or icon that moves in |
| `tool-badge` | names a tool or product | logo card that drops in, small label |
| `price-tag` | mentions cost, price, free | price tag hanging from the badge and swinging; a red X draws over it for "too expensive", a green $0 for "free" |
| `stat-counter` | gives a number | the number counts up over ~1 s, unit and label beside it |
| `step-list` | lists steps or reasons | items appear one by one, with a tick or number; the current one is highlighted and earlier ones dim |
| `contrast-split` | compares or says "but" | screen splits into two halves (before/after, A/B), the problem side tinted with the negative colour |
| `warning-card` | warns or names a problem | card with a small alert icon, short text, a gentle shake once |
| `flow-diagram` | explains how a process or automation works | 3-4 nodes connected by lines that draw themselves; a dot travels along the line |
| `check-list` | lists what is needed | checklist rows that tick off in time with the voice |
| `keyword-focus` | makes a statement with one key word | the sentence in small text, the key word scaling up large in the accent colour |
| `icon-card` | explains a general idea | a single flat illustration card with a short caption |
| `emphasis-card` | delivers the single most important line of a section | centred white card, large tick or cross behind it; use at most once per section |

Add other templates when the content needs one (map, timeline, calculator, terminal window); name them clearly and make them follow the same style.

## Transitions

Pick one per beat boundary, and vary them. Easing is always an ease-in-out or a gentle spring, never linear.

| Transition | Look | Use for |
|---|---|---|
| `scale-fade` | old beat shrinks to 0.95 and fades while new one grows from 0.95 | default, small changes |
| `slide-push` | content slides 80 px with the new beat following | list items, next step |
| `blob-morph` | the background blob grows and reshapes to the next layout | topic change within a section |
| `wipe` | a soft-edged colour wipe across the screen | contrast, before/after |
| `card-fly` | the key card flies from its place into the next template's slot | same object carries on (a tool badge becoming part of a diagram) |
| `zoom-through` | camera pushes into a card and comes out in the next scene | bigger section change |

Raw footage to motion graphics (and back): the screen recording shrinks into a rounded card (radius 24 px, soft shadow) over 12 frames while the scene grows around it, or an 8-frame cross-dissolve. Use the same pair for the whole video.

## Ambient motion

The background must never be a still image while a scene is held.

- Wave shapes drift slowly (about 10-20 px per second) and the large blob breathes 2-3% in size.
- 3-6 very faint shapes (circles, plus signs, dots) float with parallax: foreground moves faster than background.
- The illustration idles: a tool badge floats +/-4 px, an icon tilts 1-2 degrees, a price tag swings.
- A slow camera push-in (1.00 to 1.04) across the beat.
- Keep ambient motion subtle: the viewer should feel life, not notice movement.

## Minimal screens and spacing

- **One large hero visual per beat** (45% of frame width or more) with at most a 1-3 word label. A second object only if it is part of the same idea (a badge and its price tag).
- **Words on screen** (`on_screen`): 0-3 per beat, 4 at most; a `text-only` punchline up to 6. Never the full sentence.
- **Text width** at most 45% of the frame in the split layout. Gap between text and illustration at least 8% of frame width. Margins 6% on all sides. Keep the bottom 12% clear.
- **Line spacing**: Bangla 1.4-1.5, Latin 1.25. Space between a headline and a sub-line: 0.4 line height.
- **Word spacing**: normal; never letter-space Bangla. For Latin headlines in bold, letter-spacing -0.01em.
- **Size ladder**: emphasis 88 px, body 64-76 px, caption 36-44 px at 1080p. Do not use more than three sizes in one beat.
- **Colour**: at most 2 coloured words per line and 3 colours per beat apart from the background.
- **Contrast**: text against its background at least 7:1. Put a white card behind text if the background is busy.
- No decorative borders, no drop shadows on text, no stock photos, no emoji clusters.
- Keep a consistent baseline: when the text block changes, anchor it to the same left edge and the same vertical centre.

## Long videos (8-10 minutes)

- **Variety**: a 10-minute video has 25-60 beats of motion graphics. Use at least 6 different templates and 4 different transitions, and rotate the background blob position and wave shapes so scenes do not look identical.
- **Chapter rhythm**: for each major step, a chapter card, then a short motion-graphic explainer if the voice explains, then raw footage with effects.
- **Consistency over novelty**: the same fonts, colours, easing and layout throughout, only the content changes.
- **Rendering**: preview first (see SKILL.md), then render in segments (per EDL segment) at 1080p, concurrency of about half the CPU cores, and concatenate with ffmpeg. A crash then loses one segment, not the whole video.
