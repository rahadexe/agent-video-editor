# Effects on raw footage

## Contents
- Smooth zoom
- Click ring
- Arrow
- Highlight box
- Speed ramp
- Dead air and filler
- Effect budget
- Code sketches

## Smooth zoom

Purpose: gently focus attention on a UI area without jarring cuts or blurry over-zooming.

- Scale **1.14 to 1.25** for normal desktop UI focus (keeps surrounding context crisp and comfortable); go up to **1.45–1.75** only when reading tiny single-line text (never above 2.0 on compressed recordings).
- Centre the zoom on the target region's centre, then **clamp** so the cropped window never goes outside the frame.
- Timing: zoom in 0.6-0.8 s, hold at least 1.5 s while the action happens, zoom out 0.6-0.8 s.
- Easing: ease-in-out cubic, `cubic-bezier(0.4, 0, 0.2, 1)`. Linear or bouncy zooms look cheap.
- Start the zoom about 0.3 s before the cue word, so the viewer is already looking at the target when the click or typing happens.
- When the creator types, follow the text: pan slowly to keep the caret in the right third of the zoomed view.
- Zoom out fully before the next unrelated action. Two nearby zooms to different places: pan between them instead of zooming out and in.

## Click ring

- A circle at the click point: radius 16 px to 60 px over 0.5 s, stroke 4 px in `#E60023` (or accent colour), opacity 1 to 0, ease-out.
- Add a very quiet click SFX.
- Use it only for key clicks the viewer must repeat, not every cursor movement.

## Arrow

- Use a **curved tapered Red-and-White SVG arrow** (`#E60023` fill, `#FFFFFF` 4.5 px stroke, soft drop shadow — see `assets/transitions-and-arrows.tsx` `CurvedRedArrow`). It pops in cleanly from the side with the most empty space, bobs subtly (`±5 px`), and fades smoothly out.
- **Pixel calibration is mandatory:** ALWAYS extract the exact raw frame at the arrow's timestamp (`ffmpeg -ss <t> -i raw.mp4 -frames:v 1`) and visually verify the exact `[x, y]` of the button/row where the creator's mouse hovers. Never guess coordinates—pointing even one row off ruins credibility.
- Never cover the control it points to, and never place a redundant arrow on a control already pointed out seconds earlier.
- Use arrows for "এই যে", "এখানে", "দেখুন" moments and specific rows/buttons. Skip them for obvious full-screen views.

## Highlight box

- Rounded rectangle outline (3-4 px, accent colour) that draws itself around the target in 0.3 s, then optionally dims the rest of the frame to 60% brightness. Use for typed text, a key setting or a result.
- Remove it when the voice moves on.

## Speed ramp

- For waiting (install, load, render): 2x to 4x with a ramp of 0.3 s in and out, a small "3x" chip in a corner, and the voice either muted for that stretch or kept natural if the narrator is speaking over it (never speed up the voice).
- Do not speed up anything the viewer has to read or follow.

## Dead air and filler

The voice is the master clock, so only cut raw footage where the voice is silent or the voice track is being edited too. If the creator asked for tightening: remove silences longer than 0.8 s and filler stretches, with 0.1 s of padding on each side, and ripple the raw footage in sync. Hide the cut with a tiny push-in (1.00 to 1.04) on the following clip. Never cut inside a word.

## Effect budget

At most one new effect (zoom, arrow, ring, highlight) per 4 seconds of raw footage on average. A zoom plus a click ring on the same action counts as one. Long stretches with nothing added are fine and often best.

## Code sketches (Remotion)

```tsx
// Smooth zoom: derive transform from the current zoom effect
const ease = Easing.bezier(0.4, 0, 0.2, 1);
const p = interpolate(frame, [s, s + 20, e - 20, e], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
const scale = 1 + (targetScale - 1) * p;
const cx = clamp(tx, 0.5 / scale, 1 - 0.5 / scale);   // target centre, kept inside the frame
const cy = clamp(ty, 0.5 / scale, 1 - 0.5 / scale);
const style = {transformOrigin: '0 0',
  transform: `scale(${scale}) translate(${-(cx - 0.5 / scale) * W}px, ${-(cy - 0.5 / scale) * H}px)`};

// Click ring
const t = interpolate(frame, [at, at + 12], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.quad)});
const ring = {width: 36 + 72 * t, height: 36 + 72 * t, opacity: 1 - t, border: '4px solid var(--accent)', borderRadius: '50%'};
```

Use `<OffthreadVideo>` for the raw clip and `playbackRate` for speed ramps (with `Audio` handled separately so the voice is not sped up).
