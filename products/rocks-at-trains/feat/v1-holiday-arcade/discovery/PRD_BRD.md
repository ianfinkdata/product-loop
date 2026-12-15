# PRD / BRD: Rocks @ Trains (Holiday Arcade Gallery Shooter MVP)

- **Status:** Delivered (Phase 4 DoD + Red → Yellow → Blue Gate Verified — 19/19 Tests Passing)
- **Owner:** Ian Fink
- **Tech Leader:** Antigravity (Coordinator)
- **Date:** 2026-12-14
- **Related Issue:** [product-loop #8](https://github.com/ianfinkdata/product-loop/issues/8)
- **Usage Cadence & Reusability *(Mandatory)*:** One-time showcase prototype, publishable directly to GitHub Pages (with Red → Yellow → Blue gate). No recurring Agent Skill or scheduled GitHub Actions workflow required for v1.

---

## 1. Problem Statement
- **Who is impacted:** Solo creator / game designer and friends looking for a quick, laugh-out-loud, zero-friction festive holiday browser game.
- **Current pain / gap:** There is no lightweight, instant-play, offline-portable arcade gallery shooter capturing the absurdly cozy, snowy mid-morning Philadelphia rail-yard "throw rocks at trains" Christmas tradition. Building a traditional game with an engine, external art packs, and hosting backend takes days of setup before validating whether the core rock-arc timing and train-target scoring loop feels genuinely addictive.
- **Status quo (cost of doing nothing):** The holiday game concept stays a fun inside joke instead of becoming a playable, shareable GitHub Pages showcase in `product-loop`.

---

## 2. Expected Value & ROI
| Value Dimension | Baseline (Today) | Target (Post-Delivery) | Estimated Savings / Impact | Confidence / Assumptions |
|---|---|---|---|---|
| **Time to Playable Showcase** | ~1–2 weeks setting up a game engine, sprites, audio assets, and build pipeline | <1 session to a polished, tested, single-file HTML5 Canvas + Web Audio MVP | ~85–90% faster concept-to-playable cycle | `[ASSUMPTION]` Procedural Canvas 2D + Web Audio eliminates asset & bundler overhead |
| **Hosting & Distribution Cost** | $0–$20/mo hosting or local-only build | $0 static GitHub Pages + offline `file://` single-file portability | $0 ongoing cost; instant URL shareability | `[ASSUMPTION]` Zero-CDN single-file HTML works identically offline and on GitHub Pages |
| **Quality & Rework Risk** | Ad-hoc prototyping often ships broken hitboxes, silent crashes, or copyright/security issues | Spec-gated multi-agent loop + automated Node logic tests + Red → Yellow → Blue audit | Zero console errors, deterministic physics/scoring tests, clean IP posture | Validated via `test_game.mjs` and Phase 4 gate |

---

## 3. Unit of Work & Progress Tracking
- **Primary Unit of Work:** **1 Verified Playable MVP Capability** (an end-to-end gameplay, visual, audio, or persistence slice verified against `SPEC.md` and automated tests).
- **Total Scope / Target (v1 MVP):** **7 Verified Core Capabilities** + **1 Market Research Brief** + **Red → Yellow → Blue Gate Sign-Off**.
- **Progress Formula / Cadence:** `Verified Capabilities / 7` reviewed at each Discovery → Delivery phase gate.

| Milestone | Unit-of-Work Target | Verification / Done Signal |
|---|---|---|
| **M0 — Discovery & Market Gate** | `PRD_BRD.md`, `SPEC.md`, `AGENTS_BRIEF.md`, `MARKET_RESEARCH.md`, GitHub Issue #8 | Owner approves Phase 0 spec & scope |
| **M1 — Mid-Morning Philly Rail Yard & 2-Track Scene** | Mid-morning winter sky, Philly skyline silhouette, 2 depth-layered tracks, falling snow, festive foreground trim | Scene renders cleanly at 60fps with clear Near/Far depth readability |
| **M2 — Parabolic Rock Throw & Leading Physics** | Mouse/touch + keyboard aim crosshair, 3D-projected parabolic rock arc, track-depth travel time, cooldown rhythm | Rocks arc smoothly to Near/Far track plane with accurate hit/miss resolution |
| **M3 — Train Generator & Target Scoring** | Multi-car trains (Locomotive, Boxcar, Passenger Window, Coal Car, Festive Car, Golden Caboose) across 3 rush waves | All 6 car types spawn, animate, and award distinct points + hit particles |
| **M4 — Timed Rush, Combos & Local High Score** | 75s countdown, 3 escalating waves, `1×`–`5×` streak multiplier, safe `localStorage` high score, end-of-round rank card | Full 75s loop plays start → end → instant replay with accurate stats |
| **M5 — Web Audio Synth & Game Feel** | Procedural clangs, glass shatters, snow thuds, train horn, festive jingles, mute toggle (`M`), screen shake & floating popups | Audio plays cleanly after user gesture and mutes/unmutes reliably |
| **M6 — Automated Verification & R/Y/B Gate** | `test_game.mjs` (100% pass), PM + Designer review, Red → Yellow → Blue audit | All Acceptance Criteria checked; zero external dependencies or console errors |

---

## 4. Scope
### In Scope (v1 MVP)
- Single standalone HTML file (`products/rocks-at-trains/feat/v1-holiday-arcade/delivery/index.html`) runnable offline via `file://` and deployable directly to GitHub Pages.
- Crisp **mid-morning** snowy Philadelphia rail-yard setting (bright winter sky, pale morning sun, snow-dusted embankment, distant industrial/rowhouse silhouettes, drifting snow, festive foreground garland/lights).
- First-person arcade gallery shooter view facing **2 depth-layered train tracks** (Near Track + Far Track).
- Mouse/touch aiming & click/tap throwing (plus keyboard accessibility fallback: Arrow/WASD aim + Space throw, `M` mute, `P` pause, `R` restart).
- 3D-projected parabolic rock throw physics with distinct Near/Far flight times requiring authentic arcade target-leading.
- **75-second Timed Holiday Rush** with 3 escalating intensity phases, 6 distinct train car target types, `1×`–`5×` combo streak multiplier, floating score popups, and local high-score persistence (`localStorage` with safe fallback).
- 100% procedural Web Audio API sound effects (metallic clang, window shatter, snow thud, train horn, festive jingle chimes) with mute button.
- Automated Node logic/smoke test suite (`products/rocks-at-trains/feat/v1-holiday-arcade/delivery/test_game.mjs`).

### Out of Scope (Non-Goals)
- Copyrighted character sprites, show logos, voice clips, or licensed holiday music tracks (original parody/homage spirit only).
- Online multiplayer, global backend leaderboards, or user accounts.
- Complex power-up shops, upgrade trees, or multi-level story campaign (deferred to potential v2 `enhance/`).
- External CDNs, third-party JS/CSS libraries, or build bundlers.

---

## 5. Functional & Non-Functional Requirements
- **FR-1 (Mid-Morning Snowy Rail Yard):** Render a bright mid-morning winter Philadelphia rail-yard scene on HTML5 `<canvas>` with clear visual contrast between sky, distant buildings, snow embankment, Far Track, Near Track, and foreground rock pile.
- **FR-2 (Gallery Aim & Parabolic Throw):** Track pointer/touch (and keyboard) crosshair smoothly; throwing launches a rock along a parabolic arc toward the aimed `(x, y)` coordinate, resolving impact at the target depth plane (`Near` vs `Far` track or `Miss` in snow/sky).
- **FR-3 (Multi-Car Trains & Escalating Waves):** Spawn multi-car trains moving left-to-right or right-to-left on both tracks across 3 timed phases (0–25s, 25–50s, 50–75s) with escalating speed, train frequency, and bonus car spawns.
- **FR-4 (Scoring, Weak Spots & Streak Multiplier):** Award car-specific base points (`+50` to `+500`), bonus points for window/headlamp bullseyes, multiply by active streak (`1×` to `5×` on consecutive hits), and reset streak to `1×` on misses.
- **FR-5 (75s Round Loop & High Score):** Provide Title screen → active 75s rush → End-of-Round scorecard (Score, High Score, Accuracy %, Best Streak, Hits, Holiday Rank) → one-click instant replay.
- **FR-6 (Procedural Web Audio):** Synthesize all SFX via Web Audio API unlocked on first user gesture, with an accessible Mute toggle (`M` key + HUD button).
- **NFR-1 (Zero-CDN Offline & GitHub Pages Ready):** Single self-contained HTML file with zero external requests, zero external fonts/assets, and responsive canvas scaling.
- **NFR-2 (Security & Hygiene):** No `innerHTML` with untrusted strings, safe `localStorage` try/catch wrapper, zero hardcoded personal paths or secrets, clean copyright/parody posture.
- **NFR-3 (Automated Testability):** Pure deterministic simulation engine (trains, parabolic rock flight, hit detection, scoring, combo, timer, wave escalation) verified via Node (`test_game.mjs`) with 100% pass rate.

---

## 6. Acceptance Criteria (Definition of Done)
- [x] `products/rocks-at-trains/feat/v1-holiday-arcade/delivery/index.html` opens cleanly via `file://` and static HTTP (GitHub Pages) with zero console errors and zero external network requests.
- [x] Mid-morning snowy Philadelphia rail-yard aesthetic is crisp, readable, and unmistakably daytime winter (not dark dusk/night).
- [x] Aiming and throwing rocks feels responsive with true parabolic depth scaling and Near/Far track hit detection.
- [x] All 6 train car types spawn across escalating waves and award accurate points, combo multipliers, and distinct visual/audio feedback.
- [x] Full 75-second timed rush completes cleanly, persists local high score safely, displays accuracy/streak/rank summary, and restarts cleanly with zero leaked timers/state.
- [x] Automated test suite (`delivery/test_game.mjs`) passes 100% of assertions (`19/19` verified via `gjs -m`; dual-runtime `node` + `gjs` compatible).
- [x] PM, Product Designer, Product Engineer, and Red → Yellow → Blue audit gates all pass and are recorded below.

---

## 7. Red → Yellow → Blue Review Gate
| Lane | Status | Verdict | Key Notes |
|---|---|---|---|
| **Red Team** (Security & Hardening — Blocking) | Passed | **PASS** | Zero external `http://`/`https://` CDNs, zero `innerHTML`/`outerHTML`/`document.write`, `try/catch` around `localStorage` & clipboard, zero personal paths/secrets, zero third-party show/rail trademarks (`RED_TEAM_STATIC_CLEAN`). |
| **Yellow Team** (Product & Simplicity — Gate) | Passed | **PROMOTE TO GITHUB PAGES** | Crisp mid-morning Philly winter look, tactile 2-track rock-leading physics, 75s 3-wave rush + emoji Copy Score Card, Phase 3 PM/Designer P0/P1 fixes verified (`19/19` tests green). |
| **Blue Team** (Learn & Improve — Non-Blocking) | Recorded | **CAPTURE FOR v2** | Future `enhance/` ideas: optional penalty "Yard Safety Flag" car for *Point Blank*-style discipline, Wave 3 wind-gust crosswind physics, and touch drag-to-aim mode. |

---

## 8. Open Questions & Assumptions
- `[ASSUMPTION]` 75 seconds is the sweet spot for an arcade holiday rush (long enough for 3 distinct escalating waves, short enough for immediate "one more round!" replayability).
- `[ASSUMPTION]` A 960×540 logical 16:9 canvas scaled cleanly to fit the viewport gives crisp arcade proportions on both desktop monitors and smaller screens.
- `[ASSUMPTION]` Pending Marketing Researcher brief (`MARKET_RESEARCH.md`) to confirm differentiation and any high-leverage arcade feel details before Phase 1.
