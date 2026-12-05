---
name: product-prototype-loop
description: >-
  Runs a structured, spec-governed multi-agent Product Discovery & Delivery Loop
  for rapid product prototyping (games, tools, web apps, utilities). Pairs a Tech
  Leader coordinator with 4 specialized subagents — Product Manager, Product
  Designer, Product Engineer, and Marketing Researcher — gated by a Lean PRD/BRD
  and Technical Spec as the Definition of Done. Use when the user asks to
  prototype a new product idea with PM/Designer/Engineer/Marketing subagents or
  run a full discovery-to-delivery MVP loop.
---

# Product Prototype Loop Skill

Use this skill to take a raw product idea from concept to a verified, self-contained MVP using a disciplined **Tech Leader + 4-Role Subagent** collaboration loop.

## Role Architecture
- **Tech Leader (Coordinator — main agent):** Runs initial discovery (`prd-brd-requirements`), owns `PRD_BRD.md` and `SPEC.md` as the Definition of Done (DoD), orchestrates subagents, resolves trade-offs, and gates final sign-off.
- **Marketing Researcher (`self` or read-only research subagent with web search):** Surveys existing products/competitors, identifies white space, and recommends build/pivot/scope direction before heavy engineering starts.
- **Product Manager (subagent):** Translates `PRD_BRD.md` + `SPEC.md` into prioritized vertical slices, edge-case checklists, and runs acceptance audits against the DoD.
- **Product Designer (subagent):** Owns UX, visual hierarchy, layouts/wireframes, interaction feel, and post-build UX critique.
- **Product Engineer (subagent):** Implements the MVP + automated smoke/logic tests, resolves review findings, and verifies clean execution.

---

## Workflow

### Phase 0 — Discovery, Spec & Market Gate (Human-in-the-Loop)
1. Run the `prd-brd-requirements` skill (3–5 tight discovery questions) to lock Problem Statement, Unit of Work, Expected Value, Scope, and Cadence.
2. Create a tracking GitHub Issue (per repo rules).
3. In parallel:
   - Launch the **Marketing Researcher** subagent to check existing products and market differentiation.
   - Draft three governance docs in the prototype folder (`prototypes/<slug>/`):
     - `PRD_BRD.md` (Lean Combined PRD/BRD — serves as the DoD)
     - `SPEC.md` (Concrete functional, UX, architecture, and test spec)
     - `AGENTS_BRIEF.md` (Role contracts and collaboration protocol)
4. Present the Spec, PRD/BRD summary, and Marketing Research brief to the user for **Sign-Off** before starting the build.

### Phase 1 — Discovery Alignment (PM + Product Designer in Parallel)
Once the user approves:
1. Invoke **Product Manager** and **Product Designer** subagents in parallel with `PRD_BRD.md`, `SPEC.md`, and `MARKET_RESEARCH.md`.
   - **PM** outputs: prioritized slice plan, edge-case matrix, and acceptance verification checklist.
   - **Designer** outputs: concrete layouts/wireframes, visual/color/typography hierarchy, and interaction/tuning constants.
2. Tech Leader merges any conflicting decisions into a single clean handoff brief.

### Phase 2 — Delivery & Automated Verification (Product Engineer)
1. Invoke **Product Engineer** subagent with the Tech Leader's unified handoff brief + PM checklist + Designer blueprints.
2. Product Engineer builds the MVP and an automated logic/smoke test suite, running tests until 100% pass.

### Phase 3 — Tandem Review & Polish Loop (PM + Designer → Engineer)
1. Invoke **Product Manager** and **Product Designer** in parallel to review the built files against `PRD_BRD.md` and `SPEC.md`.
2. If any P0/P1 defects or UX gaps are surfaced, send them to the **Product Engineer** for a targeted fix-and-retest pass.

### Phase 4 — Tech Leader DoD Gate & Closeout
1. Tech Leader runs the automated test suite independently and verifies every checkbox in `PRD_BRD.md` §6 (Acceptance Criteria).
2. Update workspace memory / GitHub Issue with the outcome and present the playable/usable MVP to the user.
