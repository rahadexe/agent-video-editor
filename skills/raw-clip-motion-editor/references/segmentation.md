# Deciding raw footage vs motion graphics

## Contents
- Inputs
- Segment types
- Decision rules
- Cue words
- EDL format
- Worked example

## Inputs

- `transcript.json`: words with start/end seconds.
- `activity.json`: per-0.5 s screen change energy, change bounding box, `static_spans`, `cuts`.
- `edl.json` proposed by `scripts/segment.py`. It is a first draft. Review every line.

## Segment types

| Type | Meaning |
|---|---|
| `INTRO` | Opening: hook, promise, what the viewer will get. Motion graphics, optionally with 2-4 s of raw preview. |
| `RAW` | Raw screen footage shown. May carry effects: zoom, arrow, click ring, highlight, speed ramp, caption chips. |
| `MG` | Full motion-graphic scene built from what the voice says. Raw footage is hidden or shrunk to a small card. |
| `CHAPTER` | 1.2 s title card between steps. Only when the video has clear steps. |
| `OUTRO` | Recap and CTA. Motion graphics. |

## Decision rules

Work through the transcript sentence by sentence and ask: *is the screen showing what the voice is describing right now?*

1. **Screen active and voice describes it** ("এখন এখানে ক্লিক করবেন", "আমি লিখছি...") -> `RAW`.
2. **Screen static (static span of 5 s or more) while the voice keeps talking** -> `MG`, unless the voice is clearly pointing at something on the still screen ("এই যে দেখুন এই অপশনটা"). In that case stay `RAW` and add a zoom/arrow on the target.
3. **Voice explains a concept, price, comparison, list of benefits, warning or recap** while the screen is idle, loading or irrelevant -> `MG`.
4. **Waiting** (loading, installing, rendering) with little speech -> `RAW` with a speed ramp (2-4x) and a small "4x" chip; if the voice fills the wait with explanation -> `MG` for the spoken part, then back.
5. **Very short stills** (under 5 s) never switch to `MG`. Hold the raw footage and let the voice carry it; a subtle slow zoom (1.0 to 1.05) is enough.
6. **Do not flip-flop.** A `MG` or `RAW` block shorter than 3 s is merged into its neighbour. Switching back and forth every few seconds feels jittery.
7. **Budget.** Aim for 10-25% of runtime as `MG` (excluding intro/outro). Above 35%, re-check rule 2: you are probably covering raw footage the viewer wanted to see.
8. **Screen off.** A black or blank screen (`dark_spans` in `activity.json`) while the creator talks is `MG` from 3 s upward; there is nothing to watch, so the words become the picture.
9. **Intro/outro.** There is no fixed length. The opening is `INTRO` (motion graphics) for as long as the creator is only hooking and promising, until he moves to the actual task; if he starts working at once, there is no intro. Motion graphics can also sit in the middle (rules 2, 3, 8) and at the end. You judge each place from the words and the screen. Outro starts at the final recap or thanks. If there is no recap, create a short outro from the last 8-12 s.

## Cue words (for effects inside RAW)

Look in the voice for these, in Bangla and English. They tell you *when* an effect is wanted. `activity.json` tells you *where*.

| Cue | Effect |
|---|---|
| ক্লিক, click, চাপ, প্রেস, press, ট্যাপ, tap, সিলেক্ট, select, ড্রপডাউন | click ring + arrow at the changed region, with a small zoom |
| লিখ, টাইপ, type, paste, পেস্ট, ইনপুট, input | smooth zoom to the typed area, highlight box |
| এই যে, এখানে, দেখুন, লক্ষ করুন, look, here | arrow or highlight on the region that changes next |
| আপলোড, upload, ড্র্যাগ, drag, ড্রপ | arrow along the drag path |
| ইনস্টল, install, লোড, loading, অপেক্ষা, wait, রেন্ডার | speed ramp 2-4x |
| সেটিংস, settings, মেনু, menu, কানেক্ট | zoom to the corner or panel where the change occurs |
| প্রথমে, দ্বিতীয়ত, ধাপ, step, এরপর | chapter card or small step chip |

Where does the effect go? Use the bounding box of changed pixels in `activity.json` within about 1 s after the cue. If the box is tiny (cursor) or empty, extract a frame at that time and look at it to find the control the creator is talking about.

## EDL format

```json
{
  "fps": 30, "width": 1920, "height": 1080, "duration": 612.4,
  "segments": [
    {"id": 1, "type": "INTRO", "start": 0.0, "end": 14.2, "reason": "hook + promise",
     "beats": [{"start": 0.0, "end": 2.6, "words": "আপনিও কি AI দিয়ে unlimited video edit করতে চান?",
                "template": "hook-question", "transition_in": "scale-fade",
                "mockup": "video-timeline",
                "visual_brief": "timeline window slides in, playhead sweeps once, 'unlimited' turns accent blue",
                "sync_events": [
                  {"t": 0.0, "word": "আপনিও", "action": "timeline window slides in from the right"},
                  {"t": 1.1, "word": "unlimited", "action": "word turns accent blue and the playhead sweeps once"}],
                "emphasis": ["unlimited"]}]},
    {"id": 2, "type": "RAW", "start": 14.2, "end": 96.0, "reason": "screen demo",
     "effects": [
       {"type": "zoom", "start": 31.0, "end": 36.5, "target": [0.62, 0.18, 0.30, 0.12], "scale": 1.9},
       {"type": "click", "at": 34.2, "target": [0.70, 0.22]},
       {"type": "arrow", "start": 33.6, "end": 35.2, "target": [0.70, 0.22], "from": "left"},
       {"type": "speed", "start": 60.0, "end": 71.0, "rate": 3}
     ]},
    {"id": 3, "type": "MG", "start": 96.0, "end": 124.0, "reason": "screen static 28 s, creator explains pricing",
     "beats": []},
    {"id": 4, "type": "OUTRO", "start": 590.0, "end": 612.4, "reason": "recap + CTA", "beats": []}
  ]
}
```

Targets are fractions of the frame: `[x, y, w, h]` for regions, `[x, y]` for points.

## Worked example

Transcript at 96-124 s: "এই Muse AI কিন্তু বাংলাদেশ থেকে সরাসরি পাওয়া যায় না... তবে একটা সোর্স আছে যেখান থেকে অল্প মূল্যে নেওয়া যায়..."; screen static the whole time.

- Rule 2 applies: static for 28 s, voice explains availability and price -> `MG`.
- Beats (each at most 4.5 s, so 28 s becomes 8-10 beats, never one long scene): "বাংলাদেশ থেকে সরাসরি পাওয়া যায় না" (`warning-card`, Muse badge with a blocked mark), "তবে একটা সোর্স আছে" (`contrast-split`, arrow to a source card), "অল্প মূল্যে" (`price-tag`, small price tag in the positive colour), and so on, with a different transition between them. See `scene-design.md`.
- Return to `RAW` when the voice says to go back to the screen.
