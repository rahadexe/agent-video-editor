# Getting the transcript

The order is: **your own transcription first, Whisper only if that fails, and an honest report if Whisper is weak on this machine.**

## Why this order

Whisper on a weak CPU, with Bangla and English mixed in one sentence, can produce many wrong words. A transcript with errors puts wrong text on screen, so the quality of this step decides the quality of every graphic. Using the best available method first, and checking the result, is cheaper than fixing wrong graphics later.

## Step A: transcribe it yourself

1. Extract the voice: `ffmpeg -i raw.mp4 -vn -ac 1 -ar 16000 voice.wav`. For long videos cut it into chunks of 3-5 minutes with 2 s overlap so no chunk is too large to handle.
2. If you can take audio as input directly, or you have a built-in speech or transcription tool, use it. Ask for text with sentence or phrase timestamps (start and end in seconds).
3. Save the sentences as `sentences.json`: `[{"text": "...", "start": 0.2, "end": 3.4}]`.
4. Turn them into word times: `python scripts/align_words.py sentences.json --out transcript.json` (accuracy about +/-0.3 s, fine for motion-graphic beats).
5. Go to "Check it" below.

If you cannot hear or transcribe audio in this environment at all, say so in one line and go to Step B. Do not invent a transcript.

## Step B: Whisper

Use `faster-whisper` if it installs (it is faster and lighter), otherwise `openai-whisper` or `whisper.cpp`.

- Model: `large-v3` on a GPU. On CPU only, `medium` for a good result and `small` as the minimum for Bangla. Do not use `base` or `tiny` for Bangla: they are unusable.
- Settings: `language="bn"`, `word_timestamps=True`, `vad_filter=True`, `beam_size=5`, `condition_on_previous_text=False` (this stops repetition loops from spreading), temperature fallback on.
- Put the tool and brand names you expect into `initial_prompt` (for example "Claude, Gemini, Muse AI, Node.js") so they are spelt right.
- Long audio: run per chunk (as above) and shift the times by each chunk's start.

## Check it

```bash
python scripts/check_transcript.py transcript.json --duration <audio seconds> --out transcript_report.json
```

- **OK**: carry on.
- **WARN or BAD**: first try to fix it. Rerun with the next larger model, or smaller chunks, or `language="bn"` forced if it mis-detected the language. Run the check again.
- **Still WARN or BAD after a retry**: tell the creator plainly, in their language, before building graphics. Say which method you used, the model and whether it ran on CPU, and the numbers that failed (for example "21% of words came out in the wrong script", "only 0.07 words/second"). Then offer the options: use a larger model (needs a stronger device or more time), the creator provides the script or subtitles, or the creator corrects a first draft you produce. Do not silently continue with a bad transcript.

Even an OK transcript needs your own proofreading, because the checker cannot see wrong-but-plausible words. Read it through once for tool names, numbers and prices, which appear on screen in large type.

## Report to the creator

Always include in the final report: which method produced the transcript (own / Whisper + model name), the verdict, and anything you corrected by hand.
