---
name: prd-brd-requirements
description: >-
  Guides interactive PRD and BRD requirements gathering before implementation.
  Use when the user asks to gather requirements, write a PRD or BRD, scope a
  new feature or project, define a problem statement, establish a unit of work
  and progress metrics, or quantify expected time/cost/value savings — phrases
  like "gather requirements", "write a PRD", "write a BRD", "create a PRD/BRD",
  "scope this feature", "requirements gathering", "define problem and value".
---

# PRD / BRD Requirements Gathering Skill

Use this skill to run a structured, interactive requirements discovery before writing code or kicking off a project. Every output MUST clearly surface three core pillars:

1. **Problem Statement** — Who is impacted, what is broken/slow/missing today, and the cost of doing nothing.
2. **Unit of Work & Progress Tracking** — The atomic, countable unit that measures forward progress toward the outcome (baseline → target, milestones, and Definition of Done).
3. **Expected Value** — Quantified (or explicitly bounded) savings/value in **time**, **cost**, **quality/rework reduction**, or **risk/capability**, with transparent assumptions.

---

## Workflow

### Step 1 — Gather Ambient Context First
Before asking the user questions, briefly inspect any referenced GitHub issue, spec, or repo files so you do not ask for information already written down.

### Step 2 — Choose Document Size (Adaptive)
- **Lean Brief (default for small/medium features or single tools):** One combined `PRD_BRD.md` (or `<slug>-prd-brd.md`).
- **Full Split (for multi-module, cross-team, or multi-milestone initiatives):** Separate `BRD.md` (business problem, stakeholders, value/ROI, KPIs) and `PRD.md` (functional/non-functional requirements, user flows, unit-of-work breakdown, acceptance criteria).

Confirm the output path and mode if not obvious.

### Step 3 — Run the Interactive Discovery Interview
Conduct 1–2 focused rounds of questions (keep it tight — 3 to 5 high-signal questions per round). Ensure you surface:

1. **Problem Statement & Status Quo**
   - What specific pain, bottleneck, or gap are we solving, and for whom?
   - How is this handled today, and what happens if we leave it unchanged?
2. **Unit of Work & Outcome Metric**
   - What single countable **unit of work** tracks progress toward the outcome? *(Examples: PBIP models summarized, claims audited, hours of manual runbook steps eliminated, defects caught pre-merge, media items indexed.)*
   - What is the current baseline vs. target state, and how will we verify completion?
3. **Expected Value (Time, Cost, or Other Savings)**
   - Where does the value come from — time saved (hrs/week or cycle time), direct cost avoided, error/rework reduction, or strategic unlock?
   - What rough numbers or assumptions back this up? *(If exact numbers aren't known, capture a defensible range and label it `[ASSUMPTION]`.)*
4. **Scope & Constraints**
   - What is strictly **in scope** for v1 vs. **explicitly out of scope** (non-goals)?
   - Any hard constraints (tooling, runtime, offline/local-only, security, deadlines)?
5. **Cadence & Reusability *(Mandatory)***
   - **Will this be a one-time use or a recurring workflow?**
     - If **recurring**, assume the user wants it packaged as a reusable **Agent Skill** (`.agents/skills/<name>/SKILL.md`).
     - If the user also indicates it is **reusable / scheduled / team-shared**, ensure a **GitHub Actions workflow** (`.github/workflows/<name>.yml`) is scoped and configured (including calendar/date-pattern gating if applicable).

### Step 4 — Quality Gate (Before Writing)
Verify all five checks pass before generating the document(s):
- [ ] **Non-circular problem statement:** Describes the underlying pain/gap, not just "we need to build X."
- [ ] **Countable unit of work:** Progress can be tracked objectively (not vague "improve X").
- [ ] **Explicit value math:** Shows time/cost/other savings with stated baseline assumptions (or clearly tagged `[ESTIMATE]` / `[ASSUMPTION]`).
- [ ] **Clear boundaries:** Non-goals and acceptance criteria are concrete enough to test against.
- [ ] **Cadence & automation decision:** Explicitly captures one-time vs. recurring (Skill required if recurring) and reusable/scheduled (GitHub Action required if reusable).

### Step 5 — Draft the Document(s)
Read [templates.md](./references/templates.md) and use either the **Lean Combined PRD/BRD** template or the **Full Split BRD + PRD** templates.
- Mark any unresolved items explicitly with `[OPEN QUESTION]` or `[ASSUMPTION]`.
- Keep prose crisp, scannable, and free of filler.

### Step 6 — Review & Sign-Off
Present a short summary of the captured **Problem Statement**, **Unit of Work**, **Expected Value**, and any remaining `[OPEN QUESTION]` items, and ask the user to confirm or tweak before moving to implementation.
