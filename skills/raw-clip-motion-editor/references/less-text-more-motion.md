# Less text, more motion (this file wins over every other layout or text rule)

A motion-graphic beat is a **picture that moves**, not a subtitle with a small card beside it. The viewer already hears the sentence; showing it again is noise. This file comes from a test render that failed and from a reference video that works.

## What went wrong in the failed render

1. **Every beat showed the whole spoken sentence** (8-14 words, 2-3 lines). That is a caption track, not motion graphics.
2. **The illustration was tiny** (about 20% of the frame width) and full of micro-text nobody can read at video size.
3. **Same layout every beat**: text left, small card right, again and again.
4. **The same card stayed for 3-4 beats** while only the sentence changed. Nothing in the picture moved with the voice.
5. Cards were static UI sketches; the "motion" was text fading in word by word.

## What the working reference does

Almost no sentences. Text appears only as: a **big number** ("18M VIEWS", "983K"), a **1-3 word label or tag** ("FREE", "STEP 2", "AI VOICE", "READY"), or a **logo**. Everything else is picture:

- One **large hero object** fills 40-70% of the frame (a phone, laptop, monitor, device frame, logo tile, waveform, timeline).
- The **camera moves** all the time: slow push-in, parallax between near and far objects, a gentle rotation or tilt, objects sliding in from the sides.
- **Objects transform instead of being replaced**: one phone becomes a row of phones each with its own number; a laptop timeline pulls back to show three monitors; four input chips fly along lines into one logo hub and out to a finished phone.
- **Real things on screen**: device frames around the creator's real screen recording, big title over raw footage ("Ai Voice"), tick marks, a red X over a mic, a waveform that moves with the voice, a counter that runs.
- A new picture or a big change **every 1.5-3 s**, each cued by a spoken word.

These are ideas, not parts to copy. Draw each from the creator's own words.

## Rules

1. **Never show the spoken sentence.** `words` in the EDL is what is *said* (for timing only). What is *shown* is `on_screen`: 0-3 words (label, number, tag, key word), max 4. `text-only` is the one exception: max 6 words, and only for a true punchline; no more than 1 beat in 4 and never twice in a row.
2. **Hero visual first.** Each beat has one large hero visual, at least **45% of the frame width** (50-70% is normal), usually centred or placed freely; do not lock the layout to "text left, card right". A label sits on or beside the object, not in a separate column.
3. **Text inside a visual**: at most 3 short labels, each at least 36 px at 1080p. No paragraphs, no tiny UI rows. If the real app has a lot of text, show a blurred or bar-shaped stand-in.
4. **Every sync event is a big, visible change in the picture**: an object enters, moves, multiplies, flips, fills, ticks, gets crossed out, or the camera pushes onto a new part. A text change alone is not an event.
5. **Do not repeat a visual on the next beat.** Two beats in a row with the same mockup are rejected by the validator, unless the beat is marked `"continues": true`, meaning the same scene keeps evolving (the camera moves on, items are added, a count rises), and its events show it.
6. **Vary composition**: centre hero, two objects with a line between them, row of items, hub with spokes, full-bleed device frame, big number alone. Do not use the same arrangement three beats running.
7. **Camera and ambient motion on every beat**: slow push-in (1.00 to 1.06), parallax on background shapes, idle motion on the hero (float, tilt, pulse). A beat with no camera or idle motion is idle.
8. **Choose text vs picture by meaning**: a number, price, name or tag -> a big number or tag; an action -> show the action happening; a list -> items that appear and tick; a comparison -> two objects; a feeling or conclusion -> one simple object or a short punchline.

## Example: rewriting beats from the failed render

| Voice | Failed render showed | Do instead (`on_screen`) |
|---|---|---|
| "YouTube, Facebook, TikTok, Instagram সব জায়গায় শুধু এখন GTA 6 এর ক্লিপ" | the full sentence + small list card | three platform tiles fly in and orbit one big game-clip thumbnail that pulses; `on_screen`: "GTA 6" |
| "অনেকে এই ক্লিপ দিয়ে চ্যানেল গ্রো করেছে" | sentence + small chart card | a big subscriber number runs up while a bar chart fills behind it; `on_screen`: the number only |
| "আপনাকে কোনো এডিটর খুলতে হবে না" | sentence + small editor card | a large editor window slides in, a red X draws across it, the window drops away; `on_screen`: none |
| "জুম, ক্যাপশন A টু Z সবকিছু AI করে দিবে" | sentence + checklist card | a clip travels along a line through a zoom lens, then a caption bar appears under it, then a tick; `on_screen`: "AI" |
| "মুসে AI সরাসরি পাওয়া যায় না" | sentence + small warning card | the tool logo tile large, a lock closes over it, a map pin marks the country; `on_screen`: "BD" |
| "তাহলে চিন্তার কোনো কারণ নেই" | text card | `text-only` punchline, 5 words, centred, one coloured word, a calm tick drawing behind |

## Self-check for every beat (fail any one -> redesign)

- If I mute the voice, can I tell what this beat is about from the picture alone?
- Is the hero visual at least 45% of the frame width, and are all its labels readable at 1080p?
- Is `on_screen` at most 3 words (6 for a punchline), and not a copy of the spoken sentence?
- Does something big in the picture change at every spoken key word?
- Is this beat's composition and hero different from the previous beat?
