# Style #1: Clean Light Studio Minimal (`clean_light_studio`)

> **Visual Direction:** Airy, high-craft Apple-Keynote light studio — bright diagonal ice-white/sky canvas with soft drifting volumetric light pools, crisp ink contrast, dark obsidian contrast anchors, and generous open negative space.
> **Non-Locked Reminder:** This file defines *atmosphere, color, and typography* — never lock every Reel into identical layouts. Always invent fresh hooks and scene structures from each video's own words.

---

## Canvas & Volumetric Lighting
- **Base Gradient:** `linear-gradient(165deg, #FAFCFF 0%, #EEF4FC 52%, #DFECFA 100%)`
- **Volumetric Light Pools (Zero `filter: blur()`):** Use 2–3 slow-drifting `radial-gradient(circle, ...)` glows that subtly tint toward the active scene's accent color (renders 3–5× faster in Remotion with zero banding).
- **Clean Glow Discipline:** Keep volumetric blooms cool and pure (Sapphire Blue, Sky Cyan, Emerald, Soft Terracotta) — avoid muddy yellow-green halos over bright ice-white backgrounds.

## Color Hierarchy
- **Primary Ink:** `#0F172A`
- **Secondary / Muted:** `#64748B`
- **Studio Primary Blue:** `#1E6FB8` / Bright Action `#2563EB`
- **Emerald Positive / Free / Ready:** `#10B981`
- **Crimson Warning / Cost / Razor:** `#E0343B`
- **Violet Accent (Captions / Motion Curves):** `#7C3AED`
- **Amber Accent (Color Grading / Highlights):** `#F59E0B`
- **Subject Brand Accents:** Match each mentioned brand faithfully (e.g., Terracotta, YouTube Red, Facebook Blue).

## Typography Pairing
- **Bangla:** `Hind Siliguri` (`weights: ['500', '600', '700']`, `subsets: ['bengali', 'latin']`)
- **Latin & Numbers:** `Inter` (`weights: ['600', '700', '800']`, `subsets: ['latin']`)
- **Other Languages:** Pair `Inter` with the cleanest high-craft Google Font for that script (e.g., `Noto Sans Devanagari`, `Cairo`, etc.).
- **Display Scale & Restraint:** Bold `700–800` for standalone 1–2 word punches (`72–108 px` on `1080×1920`), tight clean tracking (`-0.02em` to `-0.03em`), zero borders or pill wrappers around standalone headlines.

## Surface & Contrast Feel
- **Dark Cinema Contrast Anchors:** On a bright light-studio canvas, sleek dark obsidian surfaces (`#0F172A → #1E293B`) for 3D devices, metallic billing cards, cinema video players, and live audio cut strips create effortless studio depth.
- **Naked Official Logos (`tile={false}`):** Float crisp official vector logos directly on the open canvas with soft `drop-shadow` — only seat a logo inside a clean white circle when placed over a saturated colored interior.
- **Pure Uncluttered Frame:** No top progress bar, no bottom captions (unless requested), and no stacked white SaaS card decks.
