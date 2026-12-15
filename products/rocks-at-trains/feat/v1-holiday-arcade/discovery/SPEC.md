# Technical & Design Specification: Rocks @ Trains (v1 MVP)

- **Companion PRD/BRD:** [PRD_BRD.md](./PRD_BRD.md)
- **Target Deliverable:** `products/rocks-at-trains/feat/v1-holiday-arcade/delivery/index.html`
- **Automated Test Suite:** `products/rocks-at-trains/feat/v1-holiday-arcade/delivery/test_game.mjs`

---

## 1. Visual Direction & Scene Architecture (Mid-Morning Philly Winter)
- **Logical Canvas Resolution:** `960 × 540` (16:9), CSS responsive with crisp DPR scaling.
- **Time of Day & Palette (Mid-Morning Winter):**
  - **Sky:** Crisp pale winter morning gradient (`#bcd6ec` zenith → `#ddeaf5` horizon) with a soft low morning sun halo (`#fff7dc`) and drifting winter clouds.
  - **Distant Backdrop:** Muted slate-blue Philadelphia industrial & rowhouse skyline (`#8fa4b8` / `#788ea3`) — brick warehouse silhouettes, classic water tower, power pylons, snow-capped roofs.
  - **Midground Corridor (2 Parallel Rail Tracks):**
    - **Far Track (`y = 265`):** Smaller train scale (`0.68×`), slightly cooler atmospheric haze, longer rock flight time (`0.42s`), higher bonus potential.
    - **Near Track (`y = 355`):** Full train scale (`1.0×`), crisp detail, faster rock flight time (`0.28s`), big visceral hits.
    - Track details: gravel ballast, weathered wooden ties, steel rails with morning glint, snow drifts piled along the embankment.
  - **Foreground:** Snow-covered berm (`y = 435–540`), wooden rail-yard fence posts draped with festive red-and-green evergreen garland & warm holiday bulbs, and a bottom-center **pile of jagged trackside rocks**.
  - **Atmosphere:** 60–80 layered drifting snowflakes (foreground + midground parallax).

---

## 2. Core Gameplay & Physics Engine
### 2.1 Controls
- **Mouse / Pointer:** Move crosshair across canvas; Left-Click / Tap to throw a rock at `(aimX, aimY)`.
- **Keyboard Fallback:** `WASD` / `Arrow Keys` move crosshair, `Space` / `Enter` throws rock.
- **Utility Keys:** `M` toggles audio mute, `P` / `Esc` pauses/resumes, `R` restarts round.
- **Throw Cooldown:** `0.22s` between throws (snappy arcade cadence without accidental beam spam).

### 2.2 Parabolic 3D-Projected Rock Throw
- Origin: `(480, 515)` (bottom-center rock pile).
- Target: `(targetX, targetY)` where the player clicked.
- **Depth Plane Classification (by `targetY`):**
  - Near Track zone: `y ∈ [285, 415]` → `track = 'near'`, `flightDuration = 0.28s`, `endScale = 0.42`.
  - Far Track zone: `y ∈ [200, 285)` → `track = 'far'`, `flightDuration = 0.42s`, `endScale = 0.26`.
  - Off-track (sky or foreground snow): `track = 'none'`, `flightDuration = 0.34s`, always resolves as a miss.
- **Trajectory Interpolation (`t ∈ [0, 1]`):**
  - `x(t) = lerp(startX, targetX, t)`
  - `y(t) = lerp(startY, targetY, t) - arcHeight * 4 * t * (1 - t)` (smooth parabolic apex, `arcHeight = 95px` near / `135px` far)
  - `scale(t) = lerp(1.0, endScale, t)`
  - Rock rotates continuously in flight; a subtle translucent target reticle ring shrinks to pinpoint impact at `t = 1`.
- **Hit Resolution at `t >= 1`:**
  - Check all active cars on the rock's target `track` (Near or Far) at the exact moment of impact.
  - Each car has a bounding box `[car.x, car.x + car.w]` × `[trackY - car.h, trackY]` plus optional **weak-spot sub-boxes** (e.g., passenger windows, locomotive headlamp/bell, festive wreath).
  - If impact hits a weak spot → **BULLSEYE** bonus points + sparkle burst + higher pitch SFX.
  - Else if impact hits car body → standard car points + dent/spark/dust burst.
  - Else → **MISS** (snow puff if on ground/track, streak resets to `1×`).

---

## 3. Train Cars, Waves & Scoring
### 3.1 Car Types
| Car Type | Base Pts | Weak Spot / Bonus | Visual Cue | Hit SFX |
|---|---|---|---|---|
| `LOCOMOTIVE` | `50` | Headlamp/Bell (`+200`) | Heavy dark-green/black engine, smokestack puff, snowplow | Deep iron BONK / Brass bell |
| `BOXCAR` | `100` | Holiday graffiti stencil (`+50`) | Rust-red / weathered blue freight car | Metallic CLANG |
| `COAL` | `150` | Piled coal mound (`+50`) | Open hopper brimming with dark coal | Dusty THUD + black puff |
| `PASSENGER` | `200` | Glowing windowpanes (`+100`) | Cream/crimson commuter car with warm lit windows | Crisp glass SHATTER |
| `FESTIVE` | `350` | Giant holiday wreath/bow (`+150`) | Evergreen & candy-stripe holiday express car | Festive JINGLE-CLANG |
| `CABOOSE` | `500` | Cupola lantern (`+250`) | Rare bright red-and-gold tail car | Triumphant BELL + HORN |

### 3.2 75-Second Escalating Rush Waves
- **Wave 1 — Early Morning Freight (`0s – 25s`):** Slower freight trains (`130–185 px/s`), generous spacing, mostly Boxcars + Coal + occasional Passenger car. Teaches rock lead-time cleanly.
- **Wave 2 — Mid-Morning Commuter Rush (`25s – 50s`):** Faster trains (`190–265 px/s`), simultaneous Near + Far track crossings, Passenger + Festive cars appear frequently.
- **Wave 3 — Holiday Express Finale (`50s – 75s`):** High-speed express trains (`250–340 px/s`), frequent Festive cars and Golden Cabooses, celebratory distant train horn on wave start.

### 3.3 Combo Multiplier & Ranks
- **Streak Multiplier:** Every consecutive hit increments `streak`. Multiplier = `Math.min(5, 1 + Math.floor(streak / 3))` (`1×` at 0–2, `2×` at 3–5, `3×` at 6–8, `4×` at 9–11, `5×` at 12+).
- **End-of-Round Holiday Ranks:**
  - `< 2,500`: *Snowbank Tosser*
  - `2,500 – 5,999`: *Trackside Amateur*
  - `6,000 – 10,999`: *South Philly Slugger*
  - `11,000 – 17,999`: *Holiday Freight Menace*
  - `18,000+`: *Christmas Morning Legend*

---

## 4. HUD, States & Persistence
- **Game States:** `TITLE` → `PLAYING` → `PAUSED` → `GAMEOVER`.
- **Top HUD Bar (minimal, high-contrast frosted winter glass):**
  - Left: `SCORE` + `BEST`
  - Center: `TIME` (large countdown `1:15` → `0:00`, pulses red/gold in final 10s) + Wave label
  - Right: `STREAK xN` badge + `[M] Sound` + `[P] Pause` buttons
- **Title Overlay:** Crisp title **"ROCKS @ TRAINS"**, cheeky subtitle *"A Very Philly Christmas Morning Tradition"*, 1-line controls hint (*Aim & click to lead passing trains — hit windows, wreaths & cabooses for big combos!*), and big **"THROW ROCKS!"** button.
- **Game Over Overlay:** Final Score, New Best badge (if beaten), Accuracy %, Cars Hit, Max Streak, Holiday Rank, and **"PLAY AGAIN"** button.
- **Persistence:** `localStorage.getItem('rocks_at_trains_highscore_v1')` wrapped in `try/catch` so strict sandboxed/offline contexts never throw.

---

## 5. Architecture & Automated Test Suite (`test_game.mjs`)
- Keep the pure simulation engine (`createGameState`, `spawnTrain`, `throwRock`, `stepSimulation`, `getWaveForTime`, `getMultiplier`, `getRank`) cleanly modularized inside `index.html` (and exportable/extractable via a clean marker block or inline UMD/ESM pattern so `test_game.mjs` tests the **exact** production engine code from `index.html` without duplicating logic).
- **`delivery/test_game.mjs` required test groups:**
  1. **Wave & Difficulty Escalation:** Verifies Wave 1/2/3 transitions across 0–75s and speed scaling.
  2. **Parabolic Rock Physics & Depth Planes:** Verifies Near vs. Far flight durations, parabolic apex, and throw cooldown enforcement.
  3. **Hit Detection & Weak Spots:** Verifies body hits, weak-spot bullseyes, track-plane isolation (Near rock cannot hit Far train), and off-track misses.
  4. **Combo Multiplier & Scoring:** Verifies streak ramp (`1×` → `5×`), exact point math, and streak reset on miss.
  5. **Round Lifecycle & Clean Reset:** Verifies 75s countdown reaching `GAMEOVER`, accuracy/rank calculation, and clean state reset on replay.
  6. **Static HTML & Red-Team Hygiene:** Verifies `index.html` has zero external `http://`/`https://` CDN links, zero `innerHTML` sinks, valid JS syntax, and safe `localStorage` handling.
