# Technical & Game Design Specification: Itsy-Bitsy Bites (v1 MVP)

- **Companion PRD/BRD:** [PRD_BRD.md](./PRD_BRD.md)
- **Deliverable:** `prototypes/spider-sim/index.html` (standalone playable MVP) + `prototypes/spider-sim/test_sim.mjs` (headless simulation tests)
- **Target Runtime:** Modern desktop browsers (Firefox / Chrome) via direct `file://` open; Node 18+ for `test_sim.mjs`.

---

## 1. Visual & Grid Architecture
- **Display Surface:** Monospace ASCII grid rendered onto an HTML5 `<canvas>` (fixed logical grid: **64 columns × 28 rows**, crisp monospace font such as `JetBrains Mono` / `Fira Code` / `monospace` fallback, auto-scaled cleanly to viewport with dark charcoal `#0d1117` background).
- **Color & Glyph Palette:**
  - **Green Sticky Surfaces (`GREEN_STICKY`):** `#39ff14` / `#22c55e` highlight (`#`, `=`, `[`, `]`, `+` or solid ASCII block borders `█`/`▒` with bright green glow).
  - **Spider (`@` / `m` / `w` animated legs):** Crisp bright white `#f8fafc` (turns pulsing red/orange when hunger < 25%).
  - **Persistent Web Strands:** Soft ice-white/cyan `#bae6fd` using directional ASCII glyphs (`-`, `|`, `/`, `\`, `+`, `*` for anchor nodes).
  - **Charging / Preview Line:** Dashed dim cyan `#38bdf8` showing live aim direction and charged reach while holding `B`.
  - **Planted Pin (Mode 3):** Pulsing bright yellow `#facc15` `*` marker.
  - **Free Flying Bugs:** Amber `#fbbf24` alternating wings (`%` / `x` or `v` / `^`).
  - **Trapped Bugs:** Pulsing magenta/pink `#f472b6` (`*` / `@` / `!`) with subtle wiggle so the player spots meals immediately.
- **HUD Layout (Top & Bottom Bars inside/around Arena):**
  - **Top HUD:** `LEVEL 1/3: <Name>` | `MEALS: 2/3` | `HUNGER: [██████░░░░] 62%` | `INSTINCT [SELECT]: 1:SHOT | 2:DRAGLINE | 3:PIN`
  - **Bottom HUD:** Compact NES controller bar showing live button highlights (`WASD: Move/Aim` · `A[Space/K]: Jump` · `B[J/Shift]: Hold Web` · `SEL[Tab/Q]: Instinct` · `START[Enter/P]: Pause/Retry`) + Charge meter bar when `B` is held.

---

## 2. NES-Spec Input Mapping
Strict 8-button NES budget (D-Pad + A + B + Select + Start):

| NES Button | Primary Keyboard | Alternate Keyboard | Action |
|---|---|---|---|
| **D-Pad Up** | `W` | `ArrowUp` | Aim up / climb vertical green surface or web |
| **D-Pad Down** | `S` | `ArrowDown` | Aim down / **drop through web platform** / descend |
| **D-Pad Left** | `A` | `ArrowLeft` | Move left / aim left |
| **D-Pad Right** | `D` | `ArrowRight` | Move right / aim right |
| **A Button** | `Space` | `K` | Jump (also wall-jump off green surfaces) |
| **B Button** | `J` | `Shift` | Hold to charge/extrude web; release to fire/anchor (tap in `PIN` mode to plant pin) |
| **Select** | `Tab` | `Q` | Cycle active Web Instinct (`SHOT` → `DRAGLINE` → `PIN`) |
| **Start** | `Enter` | `P` | Start game / Pause / Retry on Game Over or Victory |

*Prevent default browser scrolling on `Space`, `Tab`, and Arrow keys.*

---

## 3. Core Physics & Web Mechanics

### 3.1 Spider Movement & Surface Model
- Sub-cell continuous 2D physics (`x, y, vx, vy` in grid units) snapped to ASCII cells on render for buttery 60fps feel with authentic ASCII visuals.
- **Gravity & Jump:** Snappy NES-style platformer gravity with short-hop feel, coyote time (~100ms), and jump buffering (~100ms).
- **Sticky Surface Clinging:** Touching a `GREEN_STICKY` surface lets the spider cling/crawl along it with D-Pad (or jump off with `A`).
- **One-Way Web Platforms:**
  - Moving **upward** (`vy < 0`): spider passes freely underneath any web strand.
  - Falling **downward** (`vy >= 0`): if spider's feet cross a web strand segment (and not currently in `dropThroughTimer > 0`), spider lands on the web and can walk along its slope/span.
  - **Drop-Through:** Pressing `S` / `ArrowDown` while standing on a web sets a brief `dropThroughTimer` (~220ms), letting the spider fall cleanly below the web without re-snapping to it.
- **Extensible Surface Table:**
  ```js
  export const SurfaceType = {
    EMPTY: 0,
    GREEN_STICKY: 1,
    // Reserved for future versions:
    // YELLOW_SLIPPERY: 2,
    // RED_HAZARD: 3,
    // BLUE_BOUNCY: 4,
  };
  ```

### 3.2 Hold-to-Charge & 3 Web Instincts (`Select` Toggle)
Hold duration of `B` maps linearly (with a crisp min/max clamp, e.g. `0.0s → 1.2s` = `3 → 22` grid cells) to web silk length:

1. **Instinct 1 — `SHOT` (Bridge Strand):**
   - Hold `B` to charge silk reach (preview ray updates in real time along 8-way WASD aim vector; defaults to last facing direction if neutral).
   - Release `B` to fire a fast silk projectile from the spider's current position up to the charged distance.
   - **Attachment Rule:** If the ray/projectile hits a `GREEN_STICKY` surface or an existing anchored web strand within the charged distance, a **persistent web strand** locks between the launch point (or nearest valid anchor) and the hit point. If it hits nothing sticky, the silk fizzles harmlessly with a brief ASCII puff (`·`).
2. **Instinct 2 — `DRAGLINE` (Extrude):**
   - Press and hold `B` while touching a `GREEN_STICKY` surface or existing web to anchor the start point and continuously extrude a live silk line behind the spider as it moves/jumps, up to max charged tension length.
   - Release `B` (or touch another `GREEN_STICKY` surface/web) to anchor the end point if on a sticky surface/web (or snap to nearest sticky surface within 1.5 cells), locking a persistent web strand.
3. **Instinct 3 — `PIN` (Two-Tap Anchor):**
   - Quick tap `B` (<200ms) while on or adjacent to a `GREEN_STICKY` surface or existing web plants a glowing silk **Pin (`*`)**.
   - Move/reposition or aim with WASD, then hold `B` to charge length and release `B` to shoot a straight silk strand **from the Pin** toward the aimed direction (or spider's current position if aiming toward self) up to charged length; locks persistently when it connects to a sticky surface or existing web.

### 3.3 Bugs, Trapping & Hunger Loop
- **Spawning:** Maintain `3–5` active bugs per level (respawning in open air away from the spider after a short delay when eaten).
- **Flight AI:** Smooth wandering sine/boids-like flight with gentle wall avoidance so bugs traverse the arena naturally (higher speed & tighter erratic turns in Levels 2 and 3).
- **Web Trapping:** If a free bug's bounding radius intersects any persistent web segment, it transitions to `TRAPPED` (snaps to the strand, stops flying, pulses magenta). Trapped bugs stay stuck for ~12 seconds before struggling free (encouraging the spider to actually traverse its web to eat!).
- **Meal Collection:** When the spider overlaps a `TRAPPED` bug (or intercepts a bug mid-air? Design decision: **must be trapped in web** to reward web-building, per core game goal!), the bug is eaten: `meals++`, hunger refills by `+20%` (capped at `100%`), brief floating `+1 MEAL` ASCII pop.
- **Hunger Timer:** Drains continuously at level-tuned rate (Level 1: ~1.5%/sec, Level 2: ~1.8%/sec, Level 3: ~2.0%/sec). At `0%`, state transitions to `GAME_OVER` (press `Start` to retry current level).

---

## 4. Handcrafted ASCII Levels (v1 MVP)
All 3 levels are bounded by `GREEN_STICKY` outer frames so the spider always has a valid starting surface to stick its first web to:
1. **Level 1 — *The Box Corner*:** Clean bounded chamber with two green sticky corner ledges. **Quota:** 3 meals. Teaches movement, charging webs, trapping, and drop-through.
2. **Level 2 — *The Courtyard Pillars*:** Bounded chamber with two vertical green sticky pillars and a central floating green block, creating open air corridors where bugs weave. **Quota:** 5 meals. Rewards `SHOT` bridges and `DRAGLINE` spans.
3. **Level 3 — *The Canopy Gaps*:** Wide open chamber with elevated green sticky islands and ceiling anchor ribs — ground is sparse, encouraging multi-strand web networks and `PIN` cross-bracing. **Quota:** 7 meals.

---

## 5. Architecture & Test Harness
- Keep simulation engine cleanly modular inside a single `<script type="module">` (or inline script + exportable pure simulation module `sim.js` inlined or imported? **Important:** `file://` in Chrome/Firefox blocks ES `import` from local files due to CORS! Therefore, `index.html` MUST be 100% self-contained with zero external script imports. To support `test_sim.mjs` cleanly in Node without duplicating logic, place pure simulation functions in a well-delimited block or extract via a tiny loader in `test_sim.mjs` that evaluates the pure engine section of `index.html`!).
- **Required Automated Tests (`test_sim.mjs`):**
  1. Spider movement, gravity, jump, and green sticky surface collision.
  2. One-way web platform: upward pass-through, downward landing, and `Down` drop-through.
  3. All 3 web instincts (`SHOT`, `DRAGLINE`, `PIN`) + `Select` cycling + hold-duration length scaling.
  4. Bug collision with web triggers `TRAPPED` state; spider touching trapped bug increments meals and restores hunger.
  5. Hunger reaching `0` triggers `GAME_OVER`; meeting quota advances Level 1 → 2 → 3 → `VICTORY`.
