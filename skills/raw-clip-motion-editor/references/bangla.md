# Bangla rendering and voice notes

## Rendering

- Render in Remotion (Chrome), which shapes Bangla correctly. Do not use ffmpeg `drawtext` for Bangla: it often breaks conjuncts (যুক্তাক্ষর) and vowel signs.
- Load the font explicitly and wait for it before rendering, so the first frames do not use a fallback:
  ```ts
  import {loadFont} from '@remotion/google-fonts/HindSiliguri';
  const {fontFamily} = loadFont('normal', {weights: ['500', '700'], subsets: ['bengali', 'latin']});
  ```
  Use the `bengali` subset. Put the English font after it in the `font-family` stack so Latin letters use it.
- **Animate by word, never by character.** Splitting a Bangla word into code points separates a consonant from its vowel sign or hasanta and the result renders wrongly. If a per-letter effect is wanted, use a per-word mask or a left-to-right wipe over the whole word.
- Bangla has taller line height needs than English: use line-height 1.35-1.5 and leave room above the headline for vowel signs.
- Do not use `text-transform` or letter-spacing on Bangla text. Letter-spacing breaks joins.
- Keep numbers in the form the creator spoke. If the creator says "দুইশো ডলার", show either "২০০ ডলার" or "$200" consistently for the whole video; ask once if unsure.

## Mixed Bangla and English

- Keep English tool names as English words (Claude, Gemini, Node.js, Whisper). The creator speaks them in English even inside Bangla sentences.
- Bangla suffixes attached to English names ("Gemini-তে", "Claude এর") look best with a thin space and the suffix in the body colour, English name in the accent colour.
- Line breaks: do not break between an English name and its Bangla suffix.

## Transcription

- Whisper language `bn`; for videos that are heavily English, leave language detection on, or run twice and merge.
- Expect errors on English words, tool names, numbers and fast speech. Always proofread the transcript before using it for text on screen.
- Fillers like "মানে হচ্ছে", "এইখানে", "তো", "সো" must not appear on screen. When turning speech into on-screen text, shorten to the key phrase: show the meaning, not the verbatim transcript, as long as the key word still appears on screen while it is spoken.
