# Turning what is said into what is shown

The reference video the creator liked is a source of **style**, not of artwork. Its badge, price tag, wallet and orbiting icons belong to *its* script about Claude and Gemini. A new video has a new script, so every beat gets its own visual, designed from the words being spoken.

## The rule

> Borrow the style DNA (space, fonts, colour logic, softness, motion feel). Never reuse the reference's elements or compositions unless the new script says the same thing.

A viewer who has seen the reference video must not recognise a single frame in the new one, yet should feel it is made by the same hand.

## Reference videos are ideas, not parts

Anything seen in the creator's reference videos (badge, price tag, brain, brush-stroke, counters, four panels, orbit lines) shows *what kind of thing works*, never something to copy exactly. Take the idea (a cost hangs on the tool; a figure types inside a bright stroke; a bar fills while a word is said) and redraw it for the words in front of you. If the new script is not about that subject, the element does not appear.

## Decide the treatment first: text, picture, or both

Before designing a beat, choose what it needs, by meaning (this is the `treatment` field in the EDL):

| Treatment | Use when the words... | On screen |
|---|---|---|
| `text-only` | are a statement, feeling, transition or punchline with no concrete thing to show ("তাহলে চিন্তার কোনো কারণ নেই", "এবার আসল কথায় আসি") | the key phrase large, key word coloured, words arriving with the voice; ambient motion only |
| `text+visual` | name a thing, tool, action or number that has a recognisable picture (most beats) | short key phrase on the left, one mockup or diagram on the right |
| `visual-only` | are a short cue the picture says better than words (a click, a number rising, a file moving), or the picture is the whole point | the mockup or diagram large and centred, at most a 2-3 word caption |

Rules: never put a picture on a beat just to fill space; never leave a concrete thing (a tool, a price, a step) as bare text when a simple picture would make it clearer. Vary the treatment: three beats in a row with the same treatment is a warning. `make_beats.py` proposes a treatment; you confirm or change it.

## Process for every beat

1. **Find the subject.** What is this sentence about? Name the main noun (a tool, a place, a thing) and the verb (does what to what).
2. **Pick the visual from the meaning**, in this order:
   1. *A real interface the viewer will meet*: if the sentence names an app, site or action in an app, show a simplified version of that interface (see `mockup-kit.md`). "Telegram-এ জয়েন করুন" is a messenger window with a channel header and a Join button. "মেসেজ পাঠাবেন" is a message bubble typing out inside a chat. "ChatGPT-তে ফাইল attach করে install this বলুন" is a chat prompt with a file chip and the typed words.
   2. *A diagram of the idea*: a process becomes nodes and lines, a comparison becomes two halves, a sequence becomes numbered steps.
   3. *A symbolic object*: only when there is no interface or diagram (a coin for cost, a clock for time, a lock for security). One object, not a collection.
3. **Write a `visual_brief`** in the EDL: one line, "what appears, what moves, what is emphasised". Example: `"Telegram-style chat: bot message bubble types out 'Join channel', blue Join button pulses once"`.
4. **Tie the motion to the words.** List the `sync_events` for the beat: which spoken word triggers which change inside the visual. The visual should *perform the sentence* as it is said, and no part of it should sit unchanged for more than 1.5 s while the voice continues (details in `scene-design.md`, "Word-level sync").
5. **Choose the motion**: how it arrives, what animates inside it while the voice continues (a message types, a toggle flips, a progress bar fills, a cursor clicks), how it leaves. Something inside the visual should change during the beat; a perfectly still illustration is not enough.
6. **Check it against the previous beats**: different mockup, different composition, different transition. If it looks like the previous beat, change it.

## Interface mockups: how faithful?

- Recreate the **recognisable structure** of the interface (a messenger has a header with a name and avatar, bubbles left and right, a text field at the bottom; a social post has an avatar, name, media and reaction row; a browser has a title bar, address bar and page), drawn flat and simplified.
- Use the app's **brand colour** as the accent (blue for a messenger, red for a video site) so it reads at a glance.
- Do not trace the real app pixel for pixel, and do not draw official logos from memory. If the creator supplied a logo file, use it. Otherwise show the app's name as text in a generic rounded-square badge.
- Replace real people, usernames and content with neutral placeholders or the creator's own channel name.

## Matching what is said to what is shown (examples)

| The voice says | Show |
|---|---|
| "Telegram-এ দিয়ে দিব" / "বটে জয়েন করুন" | messenger window, channel header, one message bubble, Join button |
| "স্কিলের জিপ ফাইলটা attach করে..." | file card (zip icon, name, size) sliding into a chat input |
| "পারমিশন চাইলে Allow দিন" | system-style permission popup with a highlighted Allow button and a cursor clicking it |
| "সকালে আর সন্ধ্যায় দুইবার চলে" | a day timeline or two calendar slots with clock icons, filled one after the other |
| "৫৩টা ক্লিপ কিউতে আছে" | a vertical queue list of cards, the counter reaching 53 while cards stack |
| "Facebook, Instagram, TikTok-এ পোস্ট হয়" | one post card duplicating into three platform-coloured cards |
| "পাসওয়ার্ড নিরাপদ ভল্টে থাকে" | a login form whose password dots fly into a vault with a lock closing |
| "এক-দুই ঘণ্টা সময় নেয়" | a progress bar filling with a clock hand sweeping beside it |
| "AI সব করে দেয়" | a task list ticking itself off line by line (cut, zoom, caption, post) |

These are patterns. Design the actual art fresh for the script in front of you.

## Variety between videos

Keep the DNA identical, change the surface: pick a different background wave arrangement, different accent hue within the chosen palette if the creator allows it, a different illustration density, different mockups. Do not copy compositions from earlier videos made with this skill either.
