# PRD / BRD: Repository Hardening, Coalesce Repair & Executive Narrative

- **Status:** M1–M3 Implemented & Re-Audited — Ready for PR Review (`feat/ryb-audit-and-exec-brief`)
- **Owner:** Ian Fink
- **Date:** 2026-12-21
- **Branch:** `feat/ryb-audit-and-exec-brief`
- **Related Artifacts:** [RYB_AUDIT_REPORT.md](./RYB_AUDIT_REPORT.md), [IMPLEMENTATION_PLAN.md](./IMPLEMENTATION_PLAN.md), [EXECUTIVE_BLUF.md](./EXECUTIVE_BLUF.md)
- **Usage Cadence & Reusability *(Mandatory)*:**
  - **Audit & hygiene check:** **Recurring** — run before every promotion / public release and after any major repo refactor.
  - **Packaging decision:** Reuse existing `.agents/skills/red-yellow-blue-audit/SKILL.md` (add deterministic path/link/hygiene script) **plus** a lightweight GitHub Actions PR workflow (`.github/workflows/repo-checks.yml`, `permissions: contents: read`) so tests and drift checks run automatically on PRs at zero LLM token cost.

---

## 1. Problem Statement
- **Who is impacted:** Repository owner, BI/platform stakeholders evaluating `product-loop`, and AI coding agents executing skills against the coalesced repo layout.
- **Current pain / gap:** While `product-loop` contains clean, leak-free prototypes and 140/140 passing unit/game tests, its December coalesce left **silent structural drift**: 1 broken fixture-protection guard (`PROTECTED_FIXTURES_DIR`), 2 SQLite/M hardening gaps, 1 unescaped `innerHTML` path in `itsy-bitsy-bites`, 6 scripts with stale pre-coalesce default paths, 32 broken relative Markdown links, 2 mismatched/incomplete `SKILL.md` definitions (`db-lofi-eda`, `github-issues`), and a `README.md` lagging behind the live `index.html` front door. Separately, leadership lacks a concise executive BLUF framing *what* was built and *how* Power BI / platform + Databricks work better together ("yes, and") without creating a second consumer permission layer.
- **Status quo (cost of doing nothing):** Agents invoking stale `SKILL.md` commands fail or silently skip tests (`test_model_expansion.py`), `--overwrite` in `pbir_template_engine.py` could overwrite checked-in reference fixtures without throwing, and external reviewers hit broken links and stale showcase counts when reading the repo.

---

## 2. Expected Value & ROI

| Value Dimension | Baseline (Today) | Target (Post-Delivery) | Estimated Savings / Impact | Confidence / Assumptions |
|---|---|---|---|---|
| **Time (Rework & Agent Retries)** | Agents/contributors hit broken paths/links and debug stale skill commands (~15–30 min per session `[ASSUMPTION]`) | Single deterministic CI check + accurate `SKILL.md` paths + working defaults across all scripts | ~2–4 hrs/month saved in troubleshooting and LLM turn retries `[ESTIMATE]` | `[ASSUMPTION]` 2–3 `pbip-workbench` / audit sessions per week |
| **Cost (AI Plan Quota)** | Running repeated `xhigh` manual audits across a 217-file repo burns rolling 5-hour/weekly Pro quota | Zero-token Python static checks + CI tests handle routine audits; `xhigh` reserved for architectural/security review only | Est. 60–80% fewer LLM tokens per future RYB audit pass `[ESTIMATE]` | `[ASSUMPTION]` Shifts scanning/tests to deterministic local/CI runs |
| **Quality / Risk** | 4 Red P1 hardening gaps, 32 broken links, 1 silent-green skipped test, 0 CI test runs | 0 Red P0/P1 findings, 0 broken links, 100% real test execution in CI | Blocks accidental fixture overwrites, unsafe SQLite writes, and HID/localStorage XSS regressions | High confidence — verified by deterministic checks |
| **Strategic Alignment** | No single executive brief uniting `product-loop` with the Power BI + Databricks "yes, and" story | 1 crisp BLUF brief articulating value, unified consumer permissions, and honest current-state boundaries | Faster stakeholder alignment & pilot scoping | High confidence — reusable across leadership demos |

---

## 3. Unit of Work & Progress Tracking
- **Primary Unit of Work:** **1 Verified Audit Remediation Item** (a concrete Red finding, stale script path, broken doc/skill link, or CI/doc alignment item closed with an automated verification command).
- **Total Scope / Target (v1 Remediation):**
  - **4 Red P1 Hardening Fixes** (`R-P1-1` through `R-P1-4`)
  - **6 Stale Script Default Path Fixes** (including removing silent-green skip in `test_model_expansion.py`)
  - **32 Broken Relative Markdown Links + 2 Mismatched `SKILL.md` Files** (`db-lofi-eda`, `github-issues`) + **6 Stale CLI Example `SKILL.md`s**
  - **1 Portfolio Front-Door Sync** (`README.md` Aisles 0–5 + all 7 products + `itsy-bitsy-bites` `101/101`)
  - **1 CI Guard Workflow** (`.github/workflows/repo-checks.yml`)
- **Progress Formula / Cadence:** `Closed Items / Total Target Items` verified at each phase gate in [IMPLEMENTATION_PLAN.md](./IMPLEMENTATION_PLAN.md).

| Milestone | Unit-of-Work Target | Verification / Done Signal |
|---|---|---|
| **M0 — Discovery & Gate Baseline *(Done on this branch)*** | 4 discovery docs (`RYB_AUDIT_REPORT.md`, `PRD_BRD.md`, `IMPLEMENTATION_PLAN.md`, `EXECUTIVE_BLUF.md`) | Committed cleanly on `feat/ryb-audit-and-exec-brief`; owner approves open questions |
| **M1 — Red Team P1 Remediation (Blocking)** | 4/4 Red P1 items fixed (`R-P1-1`..`R-P1-4`) | Unit tests prove `PermissionError` on `shared/PBIP_Files`, `?mode=ro` active, `escHtml()` verified in `test_sim.mjs`, hardened M-to-Python template documented |
| **M2 — Yellow Team Coalesce & Skill Repair** | 6 scripts + 32 links + 8 `SKILL.md`s + `README.md` + `PRD_BRD.md` drift fixed | Zero broken links; `test_model_expansion.py` runs all 5 real checks (0 silent skips); `db-lofi-eda` resolved |
| **M3 — Automated CI & Hygiene Gate** | 1 `.github/workflows/repo-checks.yml` + deterministic audit script + R-P2-1/2/3 | GitHub Actions passes all Python/JS tests + link/hygiene checks with `permissions: contents: read` |
| **M4 — Re-Audit & Merge to `main`** | Re-run RYB audit gate → flip Red to `PASS` and Yellow to `ACCEPTABLE` | PR reviewed & merged by owner; optional `main` tag |

---

## 4. Scope

### In Scope (v1)
- Discovery artifacts on `feat/ryb-audit-and-exec-brief` (this PR/branch).
- Follow-up remediation of all 4 Red Team P1 gaps (`R-P1-1`..`R-P1-4`) and P2 quick wins (`R-P2-1`..`R-P2-3`).
- Repairing post-coalesce paths across all 6 Python scripts, 32 broken Markdown links, 8 `SKILL.md` files, and `README.md` / `itsy-bitsy-bites` PRD counts.
- Adding a minimal, zero-dependency GitHub Actions check workflow (`.github/workflows/repo-checks.yml`).
- Delivering the executive BLUF narrative (`EXECUTIVE_BLUF.md`) framing the Power BI / platform + Databricks "yes, and" story.

### Out of Scope (Non-Goals)
- Building live Databricks connectors, OAuth/PAT credential handling, or Unity Catalog notebooks inside `product-loop` (future v2 discovery cycle once approved).
- Modifying checked-in `.pbip`, `.Report`, `.SemanticModel`, or `.db` reference fixtures destructively (any `expressions.tmdl` fixture edit requires explicit owner approval + Power BI Desktop re-save).
- Splitting `generate_mockup.py` / `generate_repo_overworld.py` into multi-file packages (logged as Blue Team `B-2`).
- Executing `local-model-overwatch` M1 model benchmarking or changing `ubuntu2604` scripts.

---

## 5. Functional & Non-Functional Requirements
- **FR-1 (Fixture Guard Integrity):** `pbir_template_engine.py` MUST raise `PermissionError` before deleting or writing inside `products/pbip-workbench/shared/PBIP_Files/` or `shared/data/` unless `--allow-fixture-overwrite` is passed explicitly.
- **FR-2 (Read-Only SQLite Everywhere):** `generate_mockup.py` and all read scripts MUST connect via `?mode=ro` URI mode and double-quote-escape table identifiers.
- **FR-3 (Client-Side Output Escaping):** `itsy-bitsy-bites/feat/v1-spider-sim/delivery/index.html` MUST escape or assign via `textContent` all dynamic strings (`getActiveProfileName()`, `connectedPadName`, `slot.name`).
- **FR-4 (Accurate Coalesce Paths & Zero Broken Links):** Every script default, `SKILL.md` command, and relative Markdown link in `product-loop` MUST resolve to an existing file (or be intentionally removed/re-pointed).
- **FR-5 (No Silent-Green Tests):** `test_model_expansion.py` MUST fail loudly rather than return `True` if `extract_m_and_sql.py` is missing.
- **FR-6 (Automated CI Checks):** A single PR/push GitHub Actions workflow MUST run all 5 existing test suites plus static link/hygiene checks using stdlib Python + Node/GJS.
- **NFR-1 (Least Privilege & Offline Portability):** Minimal `permissions: contents: read`, SHA-pinned Actions, zero CDNs, Python 3.9+ stdlib, UTF-8, `pathlib.Path`.
- **NFR-2 (Sanitization):** Zero private machine paths, secrets, real emails, or `-wal`/`-shm` artifacts in any committed file.

---

## 6. Acceptance Criteria (Definition of Done)
- [x] All 4 discovery docs committed cleanly on `feat/ryb-audit-and-exec-brief` with zero secrets or private paths.
- [x] `pbir_template_engine.py` unit test confirms `PermissionError` protects `products/pbip-workbench/shared/PBIP_Files/` and `shared/data/`.
- [x] `generate_mockup.py` uses `?mode=ro` + escaped identifiers; hardened M-to-Python template note published.
- [x] `itsy-bitsy-bites/delivery/index.html` passes new escaping assertion in `test_sim.mjs` (105/105 green).
- [x] All 6 stale Python script default paths resolved; `test_model_expansion.py` passes all 5 checks with zero silent skips (core 6/6 tables have descriptions & all UUIDs valid; undocumented fixture additions logged under Blue Team `B-9`).
- [x] Zero broken relative Markdown links across the repository (`check_repo_hygiene.py`).
- [x] `db-lofi-eda` skill rebuilt clean (`db_lofi_eda.py`, `?mode=ro`, zero calendar-gate cron clutter, `4/4` unit tests) and `github-issues` skill generalized off `ubuntu2604`-only paths.
- [x] `README.md` reflects live Aisles 0–5 and all 7 studio products; `itsy-bitsy-bites` PRD reflects `105/105`.
- [x] `.github/workflows/repo-checks.yml` added with `permissions: contents: read` and SHA-pinned Actions.
- [x] Re-run Red → Yellow → Blue audit records **Red: `PASS`** and **Yellow: `ACCEPTABLE`**.

---

## 7. Red → Yellow → Blue Gate Tracking

| Lane / Gate | Verdict | Date / Auditor | Key Findings & Notes |
|---|---|---|---|
| **Red Team (Security & Hardening — Blocking)** | **`PASS`** | `2026-12-21` | Re-audited post M1–M3: 0 P0 leaks, 0 open P1 gaps, 0 open P2 gaps. See [RYB_AUDIT_REPORT.md](./RYB_AUDIT_REPORT.md). |
| **Yellow Team (Product & Simplicity — Gate)** | **`ACCEPTABLE`** | `2026-12-21` | 152/152 assertions + 5/5 TMDL stages passing, 0 broken links, stale defaults fixed, `db_lofi_eda.py` rebuilt clean, `README.md` & PRDs synced. |
| **Blue Team (Learn & Improve — Non-Blocking)** | `Logged` | `2026-12-21` | 9 non-blocking items (`B-1`..`B-9`, incl. Databricks Gold-layer bridge and helper TMDL table docs for `__metadata`/`_measures`). |
| **Promotion Decision** | **`Clear to Promote (PR → main)`** | Owner | All M1–M3 changes verified on `feat/ryb-audit-and-exec-brief`; pending owner PR review/merge & CI run on GitHub. |

---

## 8. Assumptions & Open Questions
- `[ASSUMPTION]` Time/quota savings estimates assume 2–3 `pbip-workbench` / audit sessions per week and shifting deterministic scanning out of LLM turns.
- `[ASSUMPTION]` Reference fixtures under `products/pbip-workbench/shared/` remain untouched during M1/M2 unless explicitly approved.
- `[OPEN QUESTION]` **`db-lofi-eda` skill fate:** Should we copy/restore the missing `db_lofi_eda.py` script into `product-loop` (if it still lives elsewhere), or retire/archive `.agents/skills/db-lofi-eda/` cleanly?
- `[OPEN QUESTION]` **`expressions.tmdl` fixture update:** Leave the checked-in `crossfilter_demo` fixture untouched and publish a hardened reference template alongside it (recommended), or also update `expressions.tmdl` directly and re-validate in Power BI Desktop?
- `[OPEN QUESTION]` **Issue `#4` & `origin/feat/rocks-at-trains` cleanup:** Approve closing merged/shipped issue `#4` (moving its Blue Team items to a new enhancement issue if desired) and deleting the merged remote branch `origin/feat/rocks-at-trains`?
- `[OPEN QUESTION]` **Next Discover cycle (Databricks bridge):** After M1–M3 clear, should we scope a v2 `enhance/` discovery doc demonstrating a **zero-credential** Databricks Gold-layer → PBIP/TMDL → Power BI workspace-permissions blueprint?
