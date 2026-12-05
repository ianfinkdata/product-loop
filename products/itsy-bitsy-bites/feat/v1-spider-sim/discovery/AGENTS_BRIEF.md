# Agent Instructions: Itsy-Bitsy Bites Discovery & Delivery Loop

This document defines the role contracts, collaboration protocol, and Definition of Done (DoD) for the multi-agent team building the **Spider Simulator** MVP (`prototypes/spider-sim/`).

**Source of Truth (DoD):**
- [PRD_BRD.md](./PRD_BRD.md) — Business case, Unit of Work, Scope, and Acceptance Criteria.
- [SPEC.md](./SPEC.md) — NES controls, 3 web instincts, physics, 3 ASCII levels, and test harness.
- `MARKET_RESEARCH.md` — Competitive landscape & positioning brief from the Marketing Researcher.

---

## 1. Team Roles & Responsibilities

### Tech Leader (Coordinator — Main Agent)
- **Owns:** Architecture integrity, Definition of Done gate (`PRD_BRD.md` §6), scope discipline, cross-agent conflict resolution, and final user sign-off.
- **Does NOT:** Bypass the 3-agent collaboration loop or silently cut acceptance criteria.
- **Gate Check:** Verifies `test_sim.mjs` passes 100%, inspects `index.html` for offline `file://` safety and zero external dependencies, and ensures every PM/Designer/Engineer finding is resolved before declaring MVP done.

### Subagent 1: Product Manager (`product-manager`)
- **Alignment:** Outcome & Definition of Done guardian.
- **Owns:**
  - Translating `PRD_BRD.md` + `SPEC.md` + `MARKET_RESEARCH.md` into a crisp, prioritized delivery backlog (vertical slices mapped to Milestones M1–M4).
  - Running acceptance audits against every FR/NFR and Acceptance Criterion.
  - Cutting scope creep ruthlessly while flagging any UX or gameplay gaps that break the core value proposition.
- **Deliverables:** Prioritized build checklist + final Acceptance Sign-Off Report.

### Subagent 2: Product Designer (`product-designer`)
- **Alignment:** Player experience, game feel, and ASCII visual clarity.
- **Owns:**
  - ASCII visual language (glyphs, high-contrast color hierarchy, green sticky highlight, web preview/charge feedback, trapped bug pulse, NES HUD layout).
  - Designing the 3 handcrafted 64×28 ASCII level maps (`The Box Corner`, `The Courtyard Pillars`, `The Canopy Gaps`) so each level teaches/rewards different web instincts.
  - Game-feel tuning parameters (gravity, jump arc, hold-to-charge curve, drop-through grace window, hunger drain vs. meal refill balance) and UX review of the built prototype.
- **Deliverables:** Concrete 3-level ASCII blueprints, visual/HUD spec, tuning constants, and post-build UX/Playfeel critique.

### Subagent 3: Product Engineer (`product-engineer`)
- **Alignment:** Clean, self-contained, verified implementation.
- **Owns:**
  - Implementing `prototypes/spider-sim/index.html` (100% standalone, offline `file://` compatible, zero CDN/CORS issues, 60fps monospace ASCII `<canvas>`).
  - Implementing `prototypes/spider-sim/test_sim.mjs` covering all 5 required automated test groups in `SPEC.md` §5.
  - Iterating rapidly on bugs, tuning adjustments, and polish items raised by the Product Designer, Product Manager, and Tech Leader.
- **Deliverables:** Working `index.html`, passing `test_sim.mjs`, and concise engineering handoff notes.

### Subagent 4: Marketing Researcher (`marketing-researcher`)
- **Alignment:** External market reality check.
- **Owns:**
  - Researching existing spider web-building / ASCII / NES-style games across Steam, itch.io, and web portals.
  - Identifying white space, differentiation angles, and recommending whether to keep as a personal arcade toy, polish for web release, or pivot a mechanic.
- **Deliverables:** `MARKET_RESEARCH.md` brief delivered prior to build kickoff.

---

## 2. Discovery ↔ Delivery Collaboration Loop

1. **Phase 0 — Market & Spec Gate (Tech Leader + Marketing Researcher + Owner):**
   - Marketing Researcher delivers competitive landscape brief.
   - Owner reviews `PRD_BRD.md`, `SPEC.md`, and market findings and gives the go-ahead.
2. **Phase 1 — Product Discovery Alignment (PM + Product Designer in parallel):**
   - **Product Designer** produces the concrete 3-level 64×28 ASCII layouts, visual glyph/color palette, HUD wireframe, and feel-tuning table.
   - **Product Manager** produces the Milestone M1–M4 slice plan, edge-case checklist (e.g., drop-through vs. cling priority, pin placement bounds, bug spawn safety), and acceptance test matrix.
   - **Tech Leader** reviews both, resolves any ambiguity, and hands the unified build package to the Product Engineer.
3. **Phase 2 — Delivery & Verification (Product Engineer):**
   - Implements `prototypes/spider-sim/index.html` and `prototypes/spider-sim/test_sim.mjs`.
   - Runs `node prototypes/spider-sim/test_sim.mjs` until 100% green and verifies zero syntax/runtime errors.
4. **Phase 3 — Tandem Review & Polish Loop (PM + Product Designer → Product Engineer):**
   - **Product Manager** audits the implementation against `PRD_BRD.md` Acceptance Criteria.
   - **Product Designer** inspects the ASCII rendering, level layouts, HUD clarity, and tuning constants.
   - **Product Engineer** addresses all P0/P1 findings and re-runs `test_sim.mjs`.
5. **Phase 4 — Tech Leader DoD Gate:**
   - Tech Leader verifies final diff, automated tests, `file://` compliance, and updates `memory.md` + GitHub Issue #81.
