# Smart Intake & Autonomous Asset Acquisition

This skill is designed so **anyone** can install it and get studio-grade Reels without needing a pre-populated asset library. Follow this exact two-part protocol: **Ask Smartly Once**, then **Source Autonomously If Skipped**.

---

## Part 1 — What to Ask the User (Single Concise Batch)

First, inspect the user's audio/script so your intake questions are **specific to their video** (never ask a generic 15-item questionnaire!). Then ask in **one short message**:

1. **Assets Mentioned in Your Script:**
   - List the exact brands, tools, products, or personal channels heard in their voiceover.
   - Ask for any **personal assets** that cannot be downloaded publicly:
     - Creator's **YouTube / Facebook / Instagram channel screenshot** (light or dark mode) or profile avatar + featured thumbnail (if the script says *"subscribe to my channel"* or *"check my page"*).
     - Any **specific product photo, app screenshot, or custom logo** they want featured.
2. **Audio Preference:**
   - **Pure raw voiceover only** (clean voice, zero music, zero SFX), OR
   - **Voice + subtle UI SFX** (soft clicks/pops/whooshes), OR
   - **Voice + light background music** (user supplies track or asks agent to source royalty-free).
3. **Visual Direction / Style:**
   - Default (`Clean Light Studio Minimal` — bright, airy, Apple-Keynote look), OR ask if they want a different vibe (Dark Cinema, Neon Tech, Warm Editorial, custom brand colors).
4. **Exact Factual Details (Only if Ambiguous in Script):**
   - Exact pricing (e.g., `"$20/mo"`), exact comment trigger keyword, or exact `@handle` so nothing is guessed.
5. **Preview vs. Direct Render:**
   - Open **Live Remotion Studio** first for frame-by-frame review & tweaks (recommended), OR render the final `1080×1920` MP4 directly?

> **Skip Intake When Told:** If the user explicitly says *"don't ask anything, just complete it"* / *"আমাকে কিছু জিজ্ঞেস করতে হবে না"*, proceed immediately using the autonomous defaults below!

---

## Part 2 — Autonomous Asset Fallback (Never Block!)

If the user does not provide an asset — or says *"handle it yourself"* — resolve every missing visual cleanly using this priority order:

### 1. Official Brand, App & Social Platform Logos
- **First:** Search any local project asset folder if one exists.
- **Second (Online Vector Sources):** Download crisp official SVG / high-res transparent PNG logos from reliable public sources (e.g., Simple Icons CDN `cdn.simpleicons.org`, official brand press kits, Wikimedia Commons SVG, or local installed app resources if the app is on the user's machine).
- **Third (Clean Vector Fallback):** If an official SVG is unavailable, render a refined minimalist vector monogram — **never** drop in a blurry low-res screenshot with a white box background or an OS emoji.

### 2. Custom Illustrations, Editorial Artwork & Thumbnails
- **If an image-generation model/tool is available** and a scene genuinely benefits from bespoke artwork (e.g., stylized studio thumbnail, abstract 3D object, product visual): generate a high-resolution, style-matched image cleanly and remove/blend backgrounds seamlessly.
- **Otherwise (Pure Code Motion Graphics — Often Better!):** Craft crisp, infinite-resolution vector visuals directly in Remotion TSX + SVG (3D tilted device frames, metallic credit cards with EMV chips, multi-track NLE editors, precision dials, architectural bar+curve charts, animated waveforms, live color-grading wipes).

### 3. Creator Channel Outros (When User Provides vs. Skips Screenshot)
- **When user provides a channel screenshot:**
  - Tightly crop the circular **profile avatar** (with smooth alpha circle mask) and **featured video thumbnail** (removing mobile status bars, navigation bars, and stray text edges).
  - Rebuild the channel name, `@handle`, subscriber count, and interactive `Subscribe → Subscribed` button in **crisp vector typography** inside Remotion (infinite 1080p/4K sharpness — never stretch a blurry raw screenshot!).
- **When user does NOT provide a channel screenshot:**
  - Show the clean official platform logo (`youtube.svg` / `facebook.svg` / `instagram.svg`) floating naturally (`tile={false}`) paired with an interactive `Subscribe` / `Follow` tap animation — never fabricate a fake face or someone else's channel!

### 4. Numbers, Prices & Facts
- **Never fabricate unstated figures.** If the script says *"extra subscription fee"* without naming a price, verify the real public price (or ask the user); if still unspecified, use clean truthful visual metaphors (rising spend bars, `$ → $$$`, `PRO`) rather than inventing fake currency amounts.
