# PRD / BRD: Itsy-Bitsy Bites (ASCII HTML MVP)

- **Status:** Delivered (Phase 4 DoD Gate Verified — 105/105 Automated Assertions Passing)
- **Owner:** Ian Fink
- **Tech Leader:** Antigravity (Coordinator)
- **Date:** 2026-11-27
- **Related Issue:** [ubuntu2604 #81](https://github.com/ianfinkdata/ubuntu2604/issues/81)
- **Usage Cadence & Reusability *(Mandatory)*:** Recurring — the underlying multi-agent Product Discovery & Delivery Loop is packaged as a reusable Agent Skill (`.agents/skills/product-prototype-loop/SKILL.md`). *(No GitHub Actions schedule required for v1; invoked on-demand per new product idea.)*

---

## 1. Problem Statement
- **Who is impacted:** Solo creator / game designer exploring lightweight, retro-constrained interactive products.
- **Current pain / gap:** Jumping straight into a heavy game engine or full art pipeline to test a novel mechanic (NES-constrained 2D web crafting + bug-trapping survival) burns days before answering the core question: *"Is the loop actually fun, and does it occupy a distinct niche?"* Separately, running ad-hoc single-agent coding sessions tends to blur product discovery, UX design, engineering, and market validation into one unexamined pass.
- **Status quo (cost of doing nothing):** Either the idea stays an untested note indefinitely, or weeks are sunk into polish/engine setup on an unvalidated mechanic without checking existing market competition.

---

## 2. Expected Value & ROI
| Value Dimension | Baseline (Today) | Target (Post-Delivery) | Estimated Savings / Impact | Confidence / Assumptions |
|---|---|---|---|---|
| **Time to Playable Validation** | ~1–2 weeks setting up an engine, sprites, and ad-hoc iteration | <1 session to a playable 3-level HTML ASCII MVP + market brief | ~80–90% faster concept validation | `[ASSUMPTION]` Single-file HTML/JS + ASCII rendering removes asset & build overhead |
| **Cost** | $0 direct software cost, high opportunity cost of unvalidated build time | $0 hosting/runtime (offline `file://` HTML) + early market-fit signal before deeper investment | Avoids sunk effort on saturated mechanics | `[ASSUMPTION]` Marketing research informs whether to spin out, pivot, or keep as a personal arcade toy |
| **Process Reusability** | One-off prompting with no standard PM/Designer/Engineer/Marketing structure | Reusable `product-prototype-loop` Agent Skill with spec-gated DoD | Repeatable discovery→delivery cadence for all future product prototypes | Validated directly by delivering Spider Simulator MVP |

---

## 3. Unit of Work & Progress Tracking
- **Primary Unit of Work:** **1 Verified Playable MVP Capability** (an end-to-end mechanic or level slice that passes automated logic tests and Tech Lead / PM / Designer acceptance review against `SPEC.md`).
- **Total Scope / Target (v1 MVP):** **8 Verified Core Capabilities** across **3 Handcrafted ASCII Levels** + **1 Market Research Brief** + **1 Reusable Skill**.
- **Progress Formula / Cadence:** `Verified Capabilities / 8` reviewed at each Discovery→Delivery loop gate.

| Milestone | Unit-of-Work Target | Verification / Done Signal |
|---|---|---|
| **M0 — Discovery & Market Gate** | `PRD_BRD.md`, `SPEC.md`, `AGENTS_BRIEF.md`, `MARKET_RESEARCH.md` | Owner approves spec + market direction before build starts |
| **M1 — Core Movement & Web Physics** | NES input rig, gravity/jump, green sticky boundaries, pass-through & drop-through web platforms | Spider moves, jumps, passes up through webs, drops down through webs cleanly |
| **M2 — 3 Web Instincts (`Select` Toggle)** | Shot/Bridge, Dragline/Extrude, and Two-Tap Pin modes with hold-to-charge length | All 3 modes attach to green surfaces/webs, persist, and toggle cleanly via `Select` |
| **M3 — Bugs, Trapping, Hunger & 3 Levels** | Random flying bugs, web trapping, meal collection, hunger timer fail state, 3 ASCII levels | All 3 levels playable start-to-finish; hunger=0 triggers Game Over; Level 3 win screen works |
| **M4 — Cross-Functional QA & DoD Sign-Off** | Automated test suite + PM/Designer/Tech Lead acceptance audit | 100% Acceptance Criteria checked; zero console errors via `file://` |

---

## 4. Scope
### In Scope (v1 MVP)
- Single standalone HTML file (`prototypes/spider-sim/index.html`) runnable directly offline via `file://` in Firefox/Chrome with zero external dependencies.
- Crisp ASCII-art 2D arena with green-highlighted sticky boundary shapes and surfaces.
- Strict NES-era button set: D-Pad (`WASD` / Arrows), `A` (Jump), `B` (Hold-to-charge Web), `Select` (Cycle 3 web instincts), `Start` (Pause / Restart).
- All 3 spider web-building instincts toggled via `Select`:
  1. **Shot / Bridge Strand** (hold `B` to charge length + 8-way aim, release to shoot & anchor).
  2. **Dragline / Extrude** (hold `B` while moving to spin a continuous silk line, release to anchor).
  3. **Pin / Two-Tap** (tap `B` to plant anchor pin, then hold-and-release `B` to fire strand from pin).
- Persistent webs acting as one-way platforms (pass through from underneath; press Down to drop below).
- Randomly spawned flying ASCII bugs that get trapped on web contact and are collected by the spider as meals.
- 3 handcrafted ASCII levels with escalating meal quotas, distinct green sticky boundary shapes, and a draining hunger timer (fail state on starvation; partial refill per meal).
- Automated logic/smoke tests (`prototypes/spider-sim/test_sim.mjs`) verifying core simulation rules.

### Out of Scope (Non-Goals)
- Additional surface colors/behaviors (e.g., slippery yellow, hazard red, bouncy blue) — architecture will expose a `SurfaceType` hook, but v1 ships Green (sticky) only.
- Sound effects / chiptune audio, gamepad API mapping, leaderboards, or save/high-score persistence.
- Complex Verlet/soft-body rope physics (clean straight/segmented geometric silk strands are sufficient for ASCII MVP).
- Mobile/touch controls or external hosting/deployment.

---

## 5. Functional & Non-Functional Requirements
- **FR-1 (NES Controls):** Map all actions strictly to D-Pad (`WASD`/Arrows), `A` (`Space`/`K` Jump), `B` (`J`/`Shift` Web), `Select` (`Tab`/`Q` Cycle Web Instinct), and `Start` (`Enter`/`P` Pause/Restart), with an on-screen HUD showing active mode and controls.
- **FR-2 (Hold-to-Charge Web Amount):** Holding `B` visibly charges available silk length/budget for the action; releasing fires or anchors proportionally to hold duration (capped at max length).
- **FR-3 (3 Web Instincts via `Select`):** Player can cycle between `SHOT`, `DRAGLINE`, and `PIN` at any time via `Select`, with clear ASCII visual feedback for aiming, extruding, or planted pins.
- **FR-4 (Sticky Surfaces & Persistence):** Level boundaries and geometric shapes highlighted in green accept web attachments. Anchored webs persist for the duration of the level.
- **FR-5 (One-Way Web Platforms):** Spider passes upward through webs unimpeded, lands on top of webs when falling, and drops below a web when pressing `Down` (`S`/`ArrowDown`).
- **FR-6 (Bug Spawning & Trapping):** Bugs spawn randomly within open level space, fly along lively 2D paths, become visibly trapped upon touching a web strand, and award +1 meal (plus partial hunger recovery) when touched by the spider.
- **FR-7 (3 Levels & Hunger Fail State):** 3 distinct handcrafted ASCII levels with escalating meal quotas and hunger timers. Reaching the meal quota advances to the next level (or Victory after Level 3); hunger reaching 0 triggers Game Over with instant `Start` retry.
- **FR-8 (Extensible Surface Architecture):** Surface tiles/shapes use a typed `SurfaceType` table (`GREEN_STICKY` in v1) so future color behaviors require zero physics rewrite.
- **NFR-1 (Zero-Dependency Offline HTML):** Runs directly via `file://` with zero CDN, bundler, or server dependencies.
- **NFR-2 (Performance & Readability):** Smooth 60fps monospace ASCII rendering, high-contrast dark background, unmistakable color coding (green sticky surfaces, bright white/cyan webs, warm amber/magenta bugs, pulsing trapped state).
- **NFR-3 (Automated Verification):** Core simulation logic is decoupled enough to run automated assertions via Node (`test_sim.mjs`) covering all 3 web modes, platform pass/drop-through, bug trapping, and win/loss transitions.

---

## 6. Acceptance Criteria (Definition of Done)
- [x] `prototypes/spider-sim/index.html` opens directly in Firefox/Chrome via `file://` with zero console errors.
- [x] Spider moves, jumps, climbs/sticks to green surfaces, passes up through persistent webs, and drops down through webs on `Down`.
- [x] All 3 web instincts (`SHOT`, `DRAGLINE`, `PIN`) toggle cleanly via `Select`, scale length with `B` hold duration, and anchor to green sticky surfaces (and existing webs).
- [x] Randomly spawned flying bugs visibly trap on webs and can be collected by the spider to increment the meal counter and restore hunger.
- [x] All 3 handcrafted ASCII levels are completable, escalating in layout/quota, and hunger reaching 0 cleanly triggers Game Over + `Start` restart.
- [x] Automated test suite (`test_sim.mjs`) passes 100% of assertions (`105/105` verified via `gjs -m`; Node 18+ compatible, including Group 6 escaping checks).
- [x] PM, Product Designer, and Product Engineer sign off on their respective domains; Tech Leader verifies against this DoD.

---

## 7. Open Questions & Assumptions
- `[ASSUMPTION]` A 64×28 (or similar ~16:9) monospace ASCII cell grid rendered on HTML5 `<canvas>` delivers the crispest 60fps ASCII visual fidelity with zero DOM layout jitter.
- `[ASSUMPTION]` Web strands can attach to both green sticky surfaces AND existing anchored webs, letting players build multi-stage web networks across wide gaps (especially in Level 3).
- `[OPEN QUESTION]` Pending Marketing Researcher brief: should Spider Simulator remain a fun local arcade prototype in `ubuntu2604`, or does the market gap justify planning a future spinout?
