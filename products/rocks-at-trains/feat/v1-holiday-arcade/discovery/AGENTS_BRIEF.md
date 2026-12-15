# Agent Instructions: Rocks @ Trains Discovery & Delivery Loop

This document defines the role contracts, collaboration protocol, and Definition of Done (DoD) for the multi-agent team building **Rocks @ Trains** (`products/rocks-at-trains/feat/v1-holiday-arcade/`).

**Source of Truth (DoD):**
- [PRD_BRD.md](./PRD_BRD.md) — Problem statement, value, scope, Acceptance Criteria, and Red/Yellow/Blue gate.
- [SPEC.md](./SPEC.md) — Mid-morning Philly winter visual spec, parabolic rock physics, 6 train car types, 75s wave loop, Web Audio, and test harness.
- [MARKET_RESEARCH.md](./MARKET_RESEARCH.md) — Competitive landscape & positioning brief from the Marketing Researcher.

---

## 1. Team Roles & Responsibilities

### Tech Leader (Coordinator — Main Agent)
- **Owns:** Architecture integrity, Definition of Done gate (`PRD_BRD.md` §6), Red → Yellow → Blue audit execution, cross-agent conflict resolution, and Owner sign-off.
- **Gate Check:** Runs `node products/rocks-at-trains/feat/v1-holiday-arcade/delivery/test_game.mjs` independently, confirms zero external dependencies and clean `file://` + GitHub Pages compatibility, and updates GitHub Issue #8.

### Subagent 1: Marketing Researcher (`research`)
- **Owns:** Surveying arcade gallery shooters, holiday browser games, and Sunny fan mini-games; identifying white space, replayability hooks, and IP/copyright guardrails.
- **Deliverable:** `MARKET_RESEARCH.md`.

### Subagent 2: Product Manager (`research` / `self`)
- **Owns:** Translating `PRD_BRD.md` + `SPEC.md` + `MARKET_RESEARCH.md` into a prioritized vertical slice plan, edge-case matrix, and final DoD acceptance audit.
- **Deliverables:** Phase 1 Slice & Edge-Case Plan + Phase 3 Acceptance Audit.

### Subagent 3: Product Designer (`research` / `self`)
- **Owns:** Mid-morning Philly winter color palette, train car silhouettes & visual readability, HUD layout, crosshair/rock-arc game-feel tuning, and post-build UX critique.
- **Deliverables:** Phase 1 Visual/Tuning Blueprint + Phase 3 UX/Playfeel Critique.

### Subagent 4: Product Engineer (`self`)
- **Owns:** Implementing `delivery/index.html` (zero-CDN offline Canvas 2D + Web Audio) and `delivery/test_game.mjs`, running tests until 100% pass, and resolving Phase 3 review findings.
- **Deliverables:** Working `index.html`, passing `test_game.mjs`, and engineering notes.

---

## 2. Phase Cadence
1. **Phase 0 (Market & Spec Gate):** Tech Leader + Marketing Researcher draft governance docs → Owner Sign-Off.
2. **Phase 1 (Discovery Alignment):** PM + Product Designer run in parallel → Tech Leader merges into a single handoff brief.
3. **Phase 2 (Delivery & Verification):** Product Engineer builds `index.html` + `test_game.mjs` → 100% green tests.
4. **Phase 3 (Tandem Review & Polish):** PM + Product Designer review built code in parallel → Product Engineer fixes any P0/P1 findings.
5. **Phase 4 (Tech Leader DoD & R/Y/B Gate):** Tech Leader runs tests independently, completes Red → Yellow → Blue gate in `PRD_BRD.md`, updates GitHub Issue #8, and hands playable game to Owner.
