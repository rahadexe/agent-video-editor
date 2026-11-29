# Prompt to give with the raw clip (copy-paste)

Use the raw-clip-motion-editor skill. Follow its rules strictly, especially references/less-text-more-motion.md and references/motion-elements.md.

Hard rules for this video:
1. Motion graphics, not a slideshow. No white "UI card" or box as a beat's hero. No pill labels above cards, no green tick pills, no rows of small captioned tiles. Build each beat as a scene of 2-4 moving objects (devices, logo tiles, hubs with drawing lines, counters, cursors, clips on a timeline, locks, pins, particles) with camera motion.
2. Never show the spoken sentence. On screen: a 0-3 word label, a big number, or a tag. Punchline-only text cards, max 1 in 4 beats.
3. No visual stays more than 3 s (a continuing scene max 6 s, and it must change big things at the spoken words). Something visible changes at every key spoken word, and at least every 1.5 s.
4. Decide yourself where motion graphics go (opening hook, middle stretches where the screen is still or off, ending), and keep real screen recordings as raw footage with only smooth zoom in/out and an arrow plus click ring on clicks.
4b. Build every beat from assets/motion-kit.tsx (copy it into the Remotion project); do not draw static boxes.
5. Reference videos are ideas only. Never copy their elements; design every visual from my words.
6. Before rendering: run `python scripts/make_beats.py --edl edl.json --validate --strict` and fix every problem. After the 1-minute test render: run `python scripts/check_idle.py` and fix every idle stretch. Then show me 6 frames from the render and tell me honestly what is still weak.
7. Render only the first 60 seconds first and wait for my feedback.
