# Mockup kit

Reusable, simplified interface components for motion-graphic beats. Build each as one component with props, so any script can use it. All are flat, rounded (radius 16-24 px at 1080p), with a soft shadow, drawn **large**, 50-70% of the frame width, as the hero of the beat (never a small card in a corner).

## Contents
- Shared construction rules
- Components
- Unknown apps
- Animation patterns inside mockups

## Shared construction rules

- Real content, not lorem ipsum: use words from the transcript (the channel name, the actual prompt, the actual file name).
- Maximum 3 short labels visible in a mockup at once, each readable at 36 px or larger at 1080p; no paragraphs or micro-text. Use bars or blur for the rest. Mockups are cues, not screenshots.
- A mockup has a title bar or header so it reads as an interface, then at most one focus element (a button, a bubble, a field) that animates.
- Colour: neutral card (white or very light) with one brand-coloured accent. The focus element uses the accent.
- Corner radius, shadow and font follow `style-system.md`. UI text inside a mockup uses the same body font, never below 36 px at 1080p.

## Components

| Kit name | Anatomy | Typical motion |
|---|---|---|
| `messenger-ui` | header (avatar circle, name, small "online" line), 2-3 bubbles (left grey, right accent), input bar with send icon | a bubble types out letter by letter (Latin) or fades in word by word (Bangla); typing-dots pulse before it; Join/Start button pulses |
| `ai-chat-prompt` | large rounded input field, attach clip icon, send arrow, a file chip | a file chip slides into the field, the prompt text types, the send arrow lights up |
| `browser-window` | three dots, address bar, a simple page block layout | address types, a button highlights, page sections load in |
| `terminal-window` | dark card, prompt symbol, 2-3 lines of command | a command types, the next line prints with a green tick |
| `code-editor` | dark card, line numbers, coloured code lines as bars | bars write in line by line, cursor blinks |
| `file-card` | file icon (zip/pdf/video), file name, size | slides in, "upload" arrow fills a ring, tick appears |
| `permission-popup` | small dialog, title, two buttons (Allow highlighted) | pops in with scale, cursor moves to Allow, click ring, popup closes |
| `settings-panel` | list rows with toggles | toggles flip one by one, the key row highlights |
| `social-post-card` | avatar, name, media block, reaction row (like/comment/share icons) | media block fades in, like count ticks up, card duplicates into other platform colours |
| `video-timeline` | preview window with a play button, 3 coloured tracks, playhead | the playhead sweeps, clips snap in |
| `schedule-calendar` | day row with time slots or a clock, slot chips | slots fill in order with a tick |
| `queue-list` | stacked cards, counter badge | cards stack up, counter counts to the number said |
| `dashboard-chart` | 2-3 stat cards, a line or bar chart | line draws, number counts up |
| `progress-loader` | progress bar, percent, small spinner or clock | fills with ease, tick at 100% |
| `vault-login` | username and password fields, lock icon | dots appear, fly into a lock, lock closes |
| `wallet-money` | wallet, coin or price tag | coin drops in, tag swings, red X or green $0 stamp |

## Unknown apps

If the script names an app not listed (or one you do not know), do not invent its look. Show a generic window (`browser-window` or a rounded card) with the app's name in the header, plus the one action being described (a button, a field, a toggle). Ask the creator for a logo if the app appears more than twice.

## Animation patterns inside mockups

Make the mockup *do* what the voice describes, in step with the words.

1. **Type** (a prompt, message, command): text appears in time with the words. For Bangla, reveal word by word, never letter by letter.
2. **Click**: cursor eases in along a gentle curve (0.4 s), a click ring, the element reacts (press scale 0.96 then back), then the result appears.
3. **Fill**: bar, ring or list fills in step with the spoken duration.
4. **Count**: numbers count to the spoken figure over about 1 s.
5. **Hand-off**: an object leaves one mockup and enters another to show a flow (a file chip leaves the folder, lands in the chat).
