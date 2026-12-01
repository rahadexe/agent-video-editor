---
name: cartesia-bangla-voice
description: "Write or fix Bangla scripts so Cartesia or any AI text-to-speech voice pronounces them correctly: English names with Bangla suffixes (Nvidia-র), hoshonto verb endings, hard words, numbers and punctuation. Use when the user mentions Cartesia, TTS, AI voice-over, \"ভয়েস দিয়ে বানাবো\", asks for a voice-ready Bangla script, or reports a mispronounced word. Not for scripts a person will read aloud."
---

# Cartesia Bangla Voice (কার্টেসিয়া প্রপার ভয়েস)

Goal: produce a Bangla script that can be pasted straight into Cartesia and spoken correctly, in a natural Bangladeshi spoken tone. The user has already hit these problems in real use, so every rule below comes from an actual mistake. Apply all of them silently while writing, then run the checklist at the end.

## When this applies

- The user says the script will go through Cartesia / an AI voice / TTS: apply this skill fully.
- The user only asks for a script and never mentions voice tools: write a normal script, and add one line at the end offering a "Cartesia-ready" version.
- The user reports a word sounded wrong: fix that word using the rules below, give a replacement, and keep using that replacement for the rest of the conversation, and suggest adding it to `references/word-fixes.md`.

## Output format

- Deliver the spoken text only, inside one code block, so it copies cleanly.
- Nothing inside the block except the words to be spoken: no headings, timestamps, stage directions, brackets, emoji, markdown, bold, or labels like "হুক:".
- Put a blank line between paragraphs. Each paragraph is a breath group.
- After the block, add a short list of the risky words you changed, so the user can see what to look at if the voice still errs. Keep this list brief.

## Rule 1: Write English names in Bangla script, with suffixes attached

TTS reads `Nvidia-র` as "Nvidia" plus a stray letter. Never put a hyphen plus a Bangla suffix after an English word.

- Write the name in Bangla spelling, then attach the suffix directly: এনভিডিয়ার, গুগলের, চ্যাট জিপিটির, অ্যাপলের.
- Brand names with two words keep a space so they are not fused wrongly: ওপেন এআই, চ্যাট জিপিটি, সিটাডেল সিকিউরিটিজ.
- Acronyms are written as spoken Bangla: এআই, টিপিইউ, জিপিইউ, আইপিও, এপিআই. With a suffix: এআইয়ের, টিপিইউর.
- Don't leave Latin letters in the spoken text unless the user explicitly asks for English words to be spoken in English. If the user wants a specific English term spoken in English, keep it in Latin letters and make sure it has no attached Bangla suffix (rephrase instead).
- Use the common Bangladeshi pronunciation spelling: অ্যানথ্রপিক, অরাকল, ভেরা, দ্য ইনফরমেশন.

## Rule 2: Verbs ending in a bare "ল" get an "ো"

The voice clips a final hoshonto-sounding ল (reads করল like "কর"-ish or "লাগাল" wrongly). Write the full vowel ending for past-tense and similar verbs:

ছিল → ছিলো, হচ্ছিল → হচ্ছিলো, করল → করলো, জানাল → জানালো, এল → এলো, লিখল → লিখলো, লাগাত → লাগাতো, বলল → বললো, দিল → দিলো, নিল → নিলো, গেল → গেলো, হল → হলো.

Apply the same pattern to any verb in this shape (-ল / -ত endings that the voice shortens). Do NOT change place or brand nouns that naturally end in ল (গুগল, অরাকল, মডেল, টুল) - those are already pronounced right.

## Rule 3: Replace words the voice stumbles on

Some correctly spelled words still come out wrong, usually heavy conjuncts or look-alike words. Swap them for simple synonyms instead of fighting the spelling. Known cases are in `references/word-fixes.md`. Read that file before writing.

General approach for a new problem word:
1. Replace it with a shorter, common synonym (দরকষাকষি → দরদাম).
2. If no good synonym, rephrase the sentence to avoid the word.
3. As a last resort, respell phonetically.
Prefer rephrasing over unusual spellings.

Also avoid putting কী and কি next to each other in the same line; the voice blurs them. Rephrase so one of them goes away.

## Rule 4: Numbers, years, money, percentages in words

Write numbers as spoken Bangla words, not digits: 2030 → দুই হাজার তিরিশ, 600 → ছয়শো, 86% → ছিয়াশি শতাংশ, $100 billion → একশো বিলিয়ন ডলার. Never use digits or symbols like %, $, +.

## Rule 5: Punctuation that shapes the voice

- Sentence end: দাঁড়ি (।) for statements, ? for questions. Do not use "." at the end of Bangla sentences.
- Comma (,) where a speaker would take a small breath, especially before a clause that finishes the thought: "তাহলে আমাদের কী লাভ? চিপের বাজারে প্রতিযোগিতা বাড়লে, এআই চালানোর খরচ কমে।"
- Short sentences. Aim for under about 15 words each. Break long ones.
- Avoid dashes, parentheses, quotes, colons and slashes inside the spoken text; they cause odd pauses or are read aloud.
- A deliberately short one-line sentence ("ভাড়া না, কেনা।") works as a dramatic beat. Use a few.

## Rule 6: Spoken Bangladeshi tone and structure

- Default to "আপনি" form unless the user asks for "তুমি".
- Conversational, not newsreader. Contractions of thought like "মানে," "তবে," "এবার" help it feel spoken.
- Hook first: the opening line must stop a viewer in about 3 seconds. Short (around 8-10 words), a question or a shock, then a follow-up line that creates an open question. Never open with an introduction like "আজকে আমরা আলোচনা করবো".
- Story shape beats a list. Give the topic characters and a twist when it fits (for example a king, a devoted follower, a quiet challenger).
- Keep facts honest. If something is a report and not confirmed, say it in the script ("এটা এখনো রিপোর্ট"). Do not invent numbers.
- Default length: 2 to 3 minutes is roughly 330 to 420 Bangla words. If the user gives a length, follow it.
- End with a question to the audience and a follow/comment line.

## Final checklist (run before replying)

1. Any Latin letters or hyphen-plus-suffix left? Convert them.
2. Any past-tense verb still ending in bare ল? Add ো.
3. Any word from `references/word-fixes.md` still present? Replace it.
4. Any digit, %, $ left? Write in words.
5. Are কী and কি side by side? Rephrase.
6. Only spoken text inside the code block, with । and ? punctuation and blank lines between paragraphs?
7. Hook is short and strong?

Then give the script, followed by the short list of changed risky words, and one line inviting the user to name any word the voice still gets wrong.

## Memory: Record Fixes Without Being Asked

- **Before you start**, read the rules that already apply. In an Agent Video Editor workspace
  (`scripts/pipeline.py` exists): `python scripts/pipeline.py brief <slug>`, then follow
  `projects/<slug>/BRIEF.md`. Anywhere else: the "Learned User Preferences" list in the project's `AGENTS.md`
  or `CLAUDE.md`.
- **Every time the user corrects something**, fix it and record it in the same turn. Never ask "should I
  remember this?" and never wait to be told to.
  - Workspace: `python scripts/pipeline.py learn "<rule>" --scope project:<slug>`. Use `global`,
    `style:<id>` or `skill:cartesia-bangla-voice` instead when the user says "always" or "never". A fix the user already made
    on another video is promoted to a wider scope automatically, so they never have to ask twice.
  - Anywhere else: add `- <rule> (YYYY-MM-DD)` under a `Learned User Preferences` heading in the project's
    `AGENTS.md` (create the heading if it is missing).
- Write each rule as one sentence that says what to do, with the concrete value (`-16 LUFS`, `weight 800`,
  `frame 0`), so the next video can be checked against it. Tell the user in one line: "Saved: ...".
- A mispronounced word is a word fix, not a rule: add it to `references/word-fixes.md`.
