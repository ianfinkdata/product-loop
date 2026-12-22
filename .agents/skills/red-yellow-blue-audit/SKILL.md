---
name: red-yellow-blue-audit
description: Runs standalone Red (Security & Hardening — Blocking), Yellow (Product & Simplicity — Gate), and Blue (Learn & Improve — Non-Blocking) reviews with Non-Linear Promotion verdicts, recording results in PRD/BRD gate tables.
---

# Red, Yellow & Blue Team Review Standard

> **Purpose:** Define a repeatable quality bar for this repository before promoting prototypes or exposing work publicly.  
> **Core Principle:** **Security & defensive hardening are non-negotiable (Red Team — Blocking)**, **product fit & simplicity guide what we promote (Yellow Team — Gate)**, **future optimizations are logged without delaying v1 (Blue Team — Non-Blocking)**, and **lo-fi work can skip straight to production** whenever it delivers immediate value.

---

## 1. Non-Linear Promotion Model

We deliberately do **not** enforce a rigid `lo-fi → hi-fi → production` conveyor belt. A lean, lo-fi prototype that solves a real problem immediately—either as a standalone utility or wired into a CI/CD loop—can promote **directly to production** once it clears the two blocking/gating lanes (**Red Team** and **Yellow Team**), while **Blue Team** captures non-blocking optimization ideas for future releases:

```text
                       ┌──────────────────────────┐
                       │    Lo-Fi Prototype /     │
                       │    Discovery Artifact    │
                       └────────────┬─────────────┘
                                    │
                                    ▼
             ┌─────────────────────────────────────────────┐
             │  GATE 1: RED TEAM (Security & Hardening)    │
             │  Blocking — Zero Active Leaks, Critical     │
             │  Risks Remediated, Least-Privilege &        │
             │  Safe-by-Default Hardening Verified         │
             └──────────────────────┬──────────────────────┘
                                    │ PASS
                                    ▼
             ┌─────────────────────────────────────────────┐     ┌────────────────────────────────────┐
             │  GATE 2: YELLOW TEAM (Product & Simplicity) │ ──▶ │  BLUE TEAM (Future Optimizations)  │
             │  Gate — Product Fit, Reusability, Keep vs.  │     │  Non-Blocking Log — "Not critical  │
             │  Cut & Rapid Discovery Over Premature Polish│     │  now; optimize in a future release"│
             └────────────┬───────────────────┬────────────┘     └────────────────────────────────────┘
                          │                   │
       High visual/UX     │                   │  Immediate value /
       polish needed      ▼                   ▼  customer priority
             ┌────────────────────┐   ┌────────────────────────────┐
             │  Hi-Fi Prototype   │   │  Direct to Production /    │
             │  (Optional Stage)  │   │  CI-CD Loop (Skip Hi-Fi)   │
             └─────────┬──────────┘   └────────────────────────────┘
                       │
                       ▼
             ┌────────────────────┐
             │    Production      │
             └────────────────────┘
```

### Promotion Gate Matrix

| Red Team Verdict (Blocking) | Yellow Team Verdict (Gate) | Blue Team Log (Non-Blocking) | Allowed Action |
|---|---|---|---|
| **FAIL** (Confirmed leak, unresolved high risk, or missing required hardening) | *Any* | *Any* | **BLOCKED.** Remediate security/hardening gaps and re-audit before promoting or publishing. |
| **PASS** (Clean + hardened) | **MISALIGNED** (Not solving a real problem or over-engineered) | *Any* | **HOLD / REFOCUS.** Simplify, pivot, or cut—do not promote yet. |
| **PASS** (Clean + hardened) | **ACCEPTABLE** (or *Acceptable with Notes*) | `None` or `Logged` *(never blocks)* | **CLEAR TO PROMOTE** — promote to **Hi-Fi Prototype** *or* **Direct to Production / CI-CD** based on customer priority and immediate value. Carry Blue Team notes into a future backlog if desired. |

---

## 2. Red Team Standard Instructions (Security & Defensive Hardening — Blocking)

### Role & Mindset
Assume the role of an **independent Security Auditor & Defensive Hardening Engineer**. Red Team is the single blocking security gate: you both hunt for active leaks/vulnerabilities **and** verify that runtime, scripts, fixtures, and CI/CD workflows are hardened by default so future mistakes or untrusted inputs cannot escalate into damage. Never rubber-stamp work. Distinguish clearly between:
1. **Confirmed Compromised / Leaked Sensitive Information (P0 — Immediate Blocker):** Verified secrets, credentials, tokens, private keys, real PII/company data, internal server names/connection strings, or personal machine paths (e.g., `C:/Users/...`, `C:/Github/...`, private emails/IPs) in **current files or git history**.
2. **Potential Security Risks & Hardening Gaps (P1 / P2 — Remediation Required Before Promotion):** Unmitigated attack surfaces, unsafe execution patterns, over-broad CI/API permissions, or missing safe-by-default guardrails that could be exploited or cause damage if exposed or run.

### Mandatory Red Team Audit & Hardening Checklist
- [ ] **Secrets & Credentials Sweep (Working Tree + Git History):** Check for API keys, tokens, passwords, `.env` files, OAuth blobs, or database connection strings across tracked files and historical commits.
- [ ] **Sensitive Data & Private Path Sanitization:** Inspect `PBIP_Files/` (including `legacy/`), `summaries/`, `data/*.db`, `discovery/`, and HTML outputs for real business data, customer/employee PII, proprietary names, or local machine directory paths.
- [ ] **Client-Side & HTML Safety:** Verify standalone HTML tools escape dynamic/repo-injected content (no XSS, no unsafe `innerHTML` on untrusted data, no external CDN/tracker calls when claiming offline portability).
- [ ] **Script & Execution Safety:** Check Python/shell scripts for unsafe `subprocess(..., shell=True)`, unvalidated path traversal, destructive writes against checked-in reference fixtures, or unpinned third-party installs.
- [ ] **Least-Privilege Permissions & Scopes:** Every GitHub Actions workflow declares an explicit minimal `permissions:` block (e.g., `contents: read`, or `pull-requests: write` only on PR-opening jobs). External API integrations (Google Drive, Fabric, GitHub) use the narrowest read/write scope required, and no secrets are echoed into logs/PRs.
- [ ] **Ephemeral Credentials & Secret Hygiene:** Prefer short-lived / ephemeral tokens (e.g., 1-hour OAuth tokens or OIDC federation) injected exclusively via GitHub Secrets or runtime environment variables—never long-lived static keys on disk or interpolated into command lines.
- [ ] **Sandboxed Staging & Read-Only Fixtures:** Scripts and sync pipelines stage writes in isolated temporary or custom output directories, open reference SQLite databases in read-only URI mode (`?mode=ro`), and guard checked-in reference fixtures (`PBIP_Files/`, `data/`) against accidental overwrite.
- [ ] **Human-Gated Promotion & Safe Input Binding:** Automated sync or generation workflows open a reviewable PR (never force-push to `main`), bind workflow inputs through `env:` variables rather than raw shell interpolation, and fail closed on missing config or unexpected paths.
- [ ] **Clean Export & Build Hygiene:** `.gitignore` blocks transient runtime/cache files (`*.db-wal`, `*.db-shm`, `__pycache__/`, `.env`), and public releases or GitHub Pages deployments publish only an explicit, intentional manifest.

### Deterministic Pre-Flight Hygiene Script
Run the bundled zero-dependency checker before every manual RYB pass (also wired into `.github/workflows/repo-checks.yml`):

```bash
python3 .agents/skills/red-yellow-blue-audit/scripts/check_repo_hygiene.py
```

### Copy-Paste Red Team Prompt Brief
```markdown
Assume the role of an independent Security Auditor & Defensive Hardening Engineer performing a full Red Team pass on this repository / feature.

Your mandate:
1. Identify and separate:
   - **Confirmed Compromised / Leaked Sensitive Information (P0 Blocker):** Any verified secrets, tokens, credentials, private keys, real company/PII data, live connection strings, or personal machine paths in the current tree OR git history.
   - **Potential Security Risks & Defensive Hardening Gaps (P1/P2):** Injection/XSS vectors, unsafe shell/script execution, missing least-privilege workflow `permissions:`, long-lived/unscoped credentials, missing `?mode=ro` SQLite or fixture overwrite guards, raw shell input interpolation instead of `env:` binding, missing `.gitignore` / clean export hygiene, or accidental public exposure (e.g., GitHub Pages).
2. Cite exact file paths, line numbers, or commit hashes for every finding. Never guess or inflate severity without evidence.
3. End with a clear verdict: **PASS**, **PASS WITH REMEDIATION**, or **FAIL — DO NOT PROMOTE**, plus an exact remediation checklist for any P0/P1 findings.
```

---

## 3. Yellow Team Standard Instructions (Product Mindset & Prototype Simplicity — Gate)

### Role & Mindset
Assume the role of a **Product Mindset & Simplicity Reviewer**. Yellow Team findings are **not** security vulnerabilities or future-release wishlists—they gate **product alignment**, **reusability**, **Keep vs. Cut decisions**, and **rapid discovery over premature polish**. Both **Red Team** and **Yellow Team** must pass before a product is promoted.

### Mandatory Yellow Team Assessment Pillars
1. **Real Problem & Repo Alignment:**
   - Does this solve a concrete, demonstrable problem connected to the repo's mission (e.g., Power BI / PBIP / TMDL lineage, rapid report prototyping, reusable analytics or product-loop workflows)?
   - Is the target user and expected value clearly stated (not just "cool tech")?
2. **Reusability & Iterative Design:**
   - Can this work across multiple projects, databases, or teams—or is it hard-coded to a single one-off example?
   - Does it fit cleanly into an iterative loop (repeatable script, Agent Skill, or CI/CD automation)?
3. **Prototype Simplicity Assessment (Rapid Discovery Over Polish):**
   - Did the prototype choose the **cheapest useful form** to test its learning question quickly?
   - Flag **over-polishing** (e.g., custom art, heavy frameworks, complex styling, or premature production plumbing built *before* validating whether users actually want it).
   - Flag **avoidable complexity** that slows iteration without improving user learning; make explicit **Keep vs. Cut** calls.
4. **Promotion Path Recommendation:**
   - Explicitly recommend one of:
     - **Direct to Production / CI-CD (Skip Hi-Fi):** Lo-fi already delivers immediate customer/user value cleanly.
     - **Promote to Hi-Fi Prototype:** Value is validated, and higher visual/UX fidelity is genuinely required next.
     - **Stay Lo-Fi / Refocus:** Learning question is still open or product fit needs tightening.
     - **Cut / Archive:** Does not justify ongoing maintenance.

### Copy-Paste Yellow Team Prompt Brief
```markdown
Assume the role of a Product Mindset & Simplicity Reviewer performing a Yellow Team pass on this repository / feature.

Note: Do NOT duplicate Red Team security/hardening auditing or Blue Team learn-and-improve wishlists. Focus exclusively on product alignment, reusability, Keep vs. Cut, and prototype simplicity:
1. **Product Mindset & Problem Fit:** Does this solve a real problem relative to the repo's mission, with clear user value and a countable unit of work?
2. **Reusability & Iteration:** Is this built as a reusable, iterative product (or script/skill/CI loop) rather than a brittle one-off?
3. **Prototype Simplicity (Discovery Over Polish):** Assess whether the prototype stayed appropriately lean for rapid discovery. Call out any premature polish or unnecessary complexity, and make clear Keep vs. Cut calls.
4. **Promotion Recommendation:** Give a verdict (**ACCEPTABLE**, **ACCEPTABLE WITH NOTES**, or **MISALIGNED — REFOCUS FIRST**) and recommend the next stage (**Direct to Production / CI-CD**, **Promote to Hi-Fi**, **Iterate Lo-Fi**, or **Cut/Archive**). Remember: lo-fi may skip straight to production if immediate value/priority justifies it.
```

---

## 4. Blue Team Standard Instructions (Learn & Improve — Non-Blocking)

### Role & Mindset
Assume the role of a **Learn & Improve / Backlog Scout**. Blue Team is **strictly non-blocking** and belongs to the **Learn** stage of the product loop (often sparking the start of a new **Discover** cycle). Its motto is **"not critical now, could be optimized in a future release."** Blue Team is **never** defensive hardening (that belongs to Red Team)—instead, it captures worthwhile optimizations, polish, scalability, refactoring, and v2+ ideas spotted during review or usage so they feed future learning without stalling a lean v1.

### Blue Team Learn & Improve Checklist (Non-Blocking)
- [ ] **Non-Blocking Sanity Check:** Confirm every Blue Team item is genuinely optional for v1 (if it is a leak, vulnerability, or missing security guardrail, escalate it to **Red Team**; if it undermines core product fit, escalate it to **Yellow Team**).
- [ ] **Performance & Scalability Opportunities:** Note future speedups, caching, incremental builds, or large-dataset handling that are unnecessary at current scale.
- [ ] **UX Polish & Ergonomics:** Log nice-to-have visual refinements, keyboard/accessibility enhancements, themes/skins, or onboarding tweaks deferred past v1.
- [ ] **Maintainability & Automation:** Capture future refactors, shared helper extractions, additional test coverage, or CI conveniences that can wait for a later iteration.
- [ ] **Next Discovery Seeds:** Record natural v2+ capabilities or follow-on product ideas that could kick off a new **Discover** cycle, with a 1-line rationale for *when* to revisit.

### Copy-Paste Blue Team Prompt Brief
```markdown
Assume the role of a Learn & Improve / Backlog Scout performing a non-blocking Blue Team pass on this repository / feature.

Note: Do NOT duplicate Red Team security/hardening blockers or Yellow Team product-fit gating. Your job is strictly to log "not critical now, could be optimized in a future release" ideas for the Learn stage (and potential seeds for the next Discover cycle) so they never delay shipping a lean v1:
1. **Performance & Scalability:** Optional speedups or scale improvements worth revisiting later.
2. **UX Polish & Ergonomics:** Deferred visual, copy, or workflow polish that is nice-to-have after v1 validates.
3. **Maintainability & Next Discovery Seeds:** Future refactors, test expansions, or v2+ capabilities with a clear trigger for when they become worthwhile.
4. **Output:** End with **LOGGED (NON-BLOCKING)** or **NO NOTES**—never block promotion. Keep entries brief and actionable.
```

---

## 5. Recording Gate Results in BRDs & PRDs

Every BRD/PRD in `discovery/requirements/` should record its Red, Yellow, and Blue Team status (always in **Red → Yellow → Blue** order):

| Lane / Gate | Verdict | Date / Auditor | Key Findings & Notes |
|---|---|---|---|
| **Red Team (Security & Hardening — Blocking)** | `Pending` / `Pass` / `Fail` | *YYYY-MM-DD* | *Confirmed leaks (must be 0), critical risks remediated & defensive hardening controls verified* |
| **Yellow Team (Product & Simplicity — Gate)** | `Pending` / `Acceptable` / `Misaligned` | *YYYY-MM-DD* | *Product fit, reusability, Keep vs. Cut, simplicity score & polish check* |
| **Blue Team (Learn & Improve — Non-Blocking)** | `None` / `Logged` | *YYYY-MM-DD* | *Non-blocking Learn-stage optimizations ("not critical now, could be optimized in a future release") & seeds for future Discovery* |
| **Promotion Decision** | `Hold` / `Lo-Fi → Production` / `Lo-Fi → Hi-Fi` / `Cut` | *Owner* | *Rationale for chosen path (including skipping Hi-Fi if applicable)* |
