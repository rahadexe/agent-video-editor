# Motion & Craft Laws for Digital Product Ads

Universal visual, typographic, and motion-design rules for producing agency-grade digital product commercial ads. Brand-agnostic, asset-free, and applicable to any script or niche.

---

## 1. Frame-0 Scroll-Stopping Hook (`0.00s – 3.00s`)
- **Action from Frame 0:** The very first frame (`f = 0`) must already show a clear focal visual mid-motion — never an empty screen, blank chat window, or grey wireframe skeleton.
- **Visual-First, Zero Clutter:** Communicate the opening pain point or promise through physical motion graphics rather than text paragraphs:
  - *Transaction/Trust pain:* A tangible payment capsule flying along a curved path toward a recipient node, snapping the connection on impact and 3D-flipping into a crimson blocked emblem.
  - *Product/Limit pain:* An authentic-looking app interface actively running, then hitting a crisp native visual wall.
- **No Robotic Hook Labels:** Never clutter the first 3 seconds with generic AI-looking badges (`FREE QUOTA`, `PAYMENT DECLINED`, `Page Inbox`, `INSTANT · 100%`).

---

## 2. Continuous Purposeful Motion (Zero "Stop-and-Freeze", Zero Aimless Wobble)
Ads feel stiff or slide-like when elements animate in over `0.35s` and then sit motionless for 2–3 seconds. Conversely, continuous aimless `Math.sin` bobbing looks amateurish. Always pair **crisp tactile entrances (`outBack`)** with **purposeful continuous secondary motion**:

| Visual Moment | Purposeful Secondary Motion |
|---|---|
| **Background Canvas** | Slowly drifting dot-matrix parallax (`10–14 px/s`), faint rotating geometric rings (`6–8 deg/s`), and smooth optical camera push (`0.985 → 1.048`). |
| **Payments, Delivery & APIs** | Glowing data beads streaming continuously along vector rails (bidirectional `↓ / ↑` for APIs), plus live progress bars filling inside cards. |
| **Cards & Physical Objects** | Gentle continuous 3D parallax tilt (`rotateY`) + sweeping diagonal metallic specular light-glint across the card surface. |
| **Multi-Brand / Feature Showcases** | Word-locked 3D flips (`flip3d`), subtle dashed circuit lines connecting active nodes, or a smoothly gliding horizontal logo ribbon behind giant stat counters. |
| **All-in-One / Hub Beats** | Mini icons physically flying along curved paths and converging into the central app/website hub. |
| **Status Transitions** | A live spinning loader that visibly snaps into a crisp green `✓` or crimson `✕` on the exact spoken word. |
| **CTA & Outro** | Continuous diagonal glossy shimmer sweeping across the CTA button + animated vector cursor gliding in and clicking with an expanding tap-ripple ring. |
| **Scene Handoffs** | Fast overlapping transitions (`ENTER 5f / EXIT 4f`) with subtle vertical + scale momentum; use a **diagonal architectural curtain wipe** (`polygon(...)`) for the main problem → solution turning point. |

---

## 3. Typography & Factual Honesty
- **Bangla Script Safety:** Load `Hind Siliguri` (`600, 700`) + `Inter` (`600, 700, 800`). Animate Bangla headlines **whole-word staggered** (`text.split(/\s+/)`), NEVER character-by-character (which breaks Bangla conjuncts/ligatures).
- **Less Text = More Premium:** Use large, bold headlines (`58–104px`) only on key spoken beats. **Never** add tiny Bangla sub-captions underneath large visuals (`4K UHD`, brand grids, payment rails).
- **Prevent Mid-Flight Line Wraps:** Always apply `whiteSpace: 'nowrap'` on floating pills, currency capsules, and headlines so numbers/symbols never wrap onto two lines while scaling or moving.
- **Zero Fabricated Claims:** Never invent numbers (`60% OFF`, `100% Instant`, `24/7`) that are not explicitly stated in the script. When the script mentions a general benefit (e.g., "big reseller discount"), use an honest iconic visual (price-tag `%` emblem + `Regular Rate → Reseller Rate` visual drop bar).
- **Clean UI Micro-Copy:** Avoid unnecessary hyphens or redundant checkmarks inside buttons/pills (`Auto Sell` instead of `Auto-Sell ✓`; `Plan Selected` instead of `Plan Selected ✓`).

---

## 4. Logos, Brand Marks & Layout Hygiene
- **100% Boxless Official Logos:** Always float transparent official SVGs or de-fringed PNGs directly on the light canvas with soft drop-shadows (`drop-shadow(0 14px 26px rgba(15, 23, 42, 0.11))`). **Never** trap logos inside white rounded boxes and **never** draw circular rings around them.
- **Brand Mark Fidelity:** Always use the client's current official favicon and light/dark wordmarks. Match pulse geometry to the logo shape (e.g., geometric squircle pulse for angular marks instead of circular ripples).
- **Always Balanced Framing:** Never render an isolated left card with an empty right half while waiting for a subsequent spoken phrase. Use centered stacked rows or symmetrical layouts so every frame looks intentional.
- **Zero Stray Artifacts:**
  - No stray colored stripe along the top edge of the canvas.
  - No decorative curved horns/lines sticking awkwardly out of browser/UI cards.
  - Always set `overflow: hidden` on growing bars/containers so inner labels never bleed outside while animating from small heights.
  - Never use `mixBlendMode: 'overlay'` inside a `clipPath` container (Chromium renders a visible faint bounding rectangle).
