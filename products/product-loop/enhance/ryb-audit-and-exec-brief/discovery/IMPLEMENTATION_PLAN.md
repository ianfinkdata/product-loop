# Implementation Plan & Pro Plan Quota Vet

- **Branch:** `feat/ryb-audit-and-exec-brief` (branched from `main` @ `20a7d26`)
- **Companion Docs:** [RYB_AUDIT_REPORT.md](./RYB_AUDIT_REPORT.md) · [PRD_BRD.md](./PRD_BRD.md) · [EXECUTIVE_BLUF.md](./EXECUTIVE_BLUF.md)
- **Order of Execution:** **Red (Blocking) → Yellow (Coalesce Repair) → CI / Hygiene → Re-Audit → Blue (Optional v2)**

---

## 1. Google AI Pro Plan Quota Vet (First Pass)

> **Transparency Note:** Agents cannot read your live Antigravity quota meter directly. Run `/usage` in `agy` CLI to check your exact remaining **5-hour rolling window** and **weekly cap** percentages before kicking off execution.

### What We Know About Your Setup
- **Plan mechanics (paid Google AI Pro personal account):** Shared quota governed by **both** a rolling **5-hour window** and an overarching **weekly cap** (trial accounts receive lower caps). Optional Google One AI credit overages are controlled via `/settings` → *Use AI Credits*.
- **Selected setting (`Gemini Helium — XHigh / Extra`):** Highest thinking effort generates substantially more internal reasoning tokens per turn than `Medium` or `Low`. Because agentic turns re-send conversation context on every step, long multi-turn loops and multi-agent swarms at `XHigh` burn Pro quota rapidly.
- **Repository footprint (favorable):** `product-loop` is remarkably compact — **217 tracked files, 4.79 MB total**, and ~70 non-PBIP code/doc files. Running deterministic local Python checks (0 subagents) kept this entire RYB audit + PRD/BRD + plan + BLUF inside a single lean pass.

### Estimated Risk of Hitting Pro Plan Limits

| Work Unit | Recommended Model / Effort | Quota Risk on Pro Plan | Why |
|---|---|---|---|
| **Phase 0 (This Pass):** Full deterministic RYB scan + 4 discovery docs on feature branch | `Gemini Helium (XHigh)` *(single agent, 0 subagents)* | **Low–Medium** (safe inside one 5-hour window if you have >40% left) | Heavy lifting ran in 2 local Python scripts instead of dumping 217 files into context or spawning 4 subagents. |
| **M1 — Red Team P1 Fixes (4 small targeted edits + tests)** | **`Medium` (Helium or Hydrogen)** | **Low** | Surgical 5–20 line edits in 4 known files (`pbir_template_engine.py`, `generate_mockup.py`, `itsy-bitsy-bites/index.html`, hardened template note). **Do not keep `XHigh` on** for mechanical edits. |
| **M2 — Yellow Team Coalesce & Link Repair (6 scripts, 32 links, 8 `SKILL.md`s, `README.md`)** | **`Low` / `Medium` + deterministic Python fix script** | **Low–Medium** | Batch link/path updates in one Python script + one verification pass. If done manually file-by-file at `XHigh`, risk jumps to **Medium–High**. |
| **M3 — CI Workflow + P2 Hygiene + Re-Audit** | **`Low` / `Medium`** (0-token audit script + 1 YAML file) | **Low** | Tiny YAML + single rerun of existing scanner & tests. |
| **Full multi-agent swarm (4+ `XHigh` subagents)** | *Avoid on Pro* | **High** (likely to hit 5-hour window and dent weekly cap) | Reserve `product-prototype-loop` multi-agent runs for `Medium`/`Hydrogen`, or split across 5-hour windows. |

### Concrete Quota Guardrails for Execution
1. Run `/usage` right now; if your 5-hour window is below ~40% or weekly cap is tight, pause after reviewing this branch or drop to **`Medium`** before starting M1.
2. Start a **fresh conversation** (or `/compact`) before executing M1–M3 so you don't re-send this audit's full file-read history on every edit turn.
3. Keep `XHigh` for **security/architecture reviews** (like this pass and final Red Team sign-off); drop to `Medium`/`Low` for edits, link fixes, and test runs.
4. Keep **0 subagents** for M1–M3 (every file and line number is already pinned below).

---

## 2. Phased Implementation Plan

### Phase M1 — Red Team P1 Hardening (Blocking — ~15–25 min)

| Step | Target File(s) | Exact Change | Verification |
|---|---|---|---|
| **1.1** | `products/pbip-workbench/feat/pbir-template-engine/delivery/pbir_template_engine.py` | Fix `PROTECTED_FIXTURES_DIR` (L32) to point to `products/pbip-workbench/shared/PBIP_Files` (and add `shared/data/` protection); guard `shutil.rmtree` (L178, L331) against repo-root / parent deletion. | Add unit test confirming `PermissionError` when targeting `shared/PBIP_Files` or `shared/data/` without `--allow-fixture-overwrite`. |
| **1.2** | `.agents/skills/pbir-mockup-generator/scripts/generate_mockup.py` | Change L613 `sqlite3.connect(...)` to `?mode=ro` URI mode; quote `tname` safely on L618 (`'"' + tname.replace('"', '""') + '"'`). | Run script read-only against `cross_filter_sample.db` (confirm zero `-wal`/`-shm` created and `git status` clean). |
| **1.3** | `products/pbip-workbench/feat/lineage-and-sql-explorer/delivery/SQLITE_PBI_CONNECTOR_SAFE.md` *(new note)* | Document hardened Power Query M-to-Python template (safe JSON/escaped path, `?mode=ro`, double-quoted identifiers, local dict instead of `globals()`) referencing `expressions.tmdl` caveat without mutating the fixture unless owner approves. | Inspect note against R-P1-3 checklist; zero private paths. |
| **1.4** | `products/itsy-bitsy-bites/feat/v1-spider-sim/delivery/index.html` & `delivery/test_sim.mjs` | Add `escHtml()` covering `& < > " '`; escape `getActiveProfileName()`, `connectedPadName`, and `slot.name` (L1853–1855, L1888) or use `textContent`. Add static escaping check to `test_sim.mjs`. | Run `gjs -m` or `node` on `test_sim.mjs` (100% green). |

*Rollback:* Purely scoped feature-branch commits; `git revert` per step with zero impact on `main` or checked-in fixtures.

### Phase M2 — Yellow Team Coalesce Repair & Studio Alignment (~20–35 min)

| Step | Target File(s) | Exact Change | Verification |
|---|---|---|---|
| **2.1** | `load_sqlite_to_dataframes.py` (L31–33), `generate_pbip_gallery.py` (L25–26), `generate_weekly_digest.py` (L19, L256), `inspect_tmdl_model.py` (L228), `test_model_expansion.py` (L22, L58–61) | Repoint all default paths to `products/pbip-workbench/shared/` and canonical `delivery/` scripts. Change `test_model_expansion.py` L59–61 to **fail** (`assert extract_script.exists()`) instead of silently returning `True`. | Run `--list-dbs`, `generate_pbip_gallery.py --help`, `inspect_tmdl_model.py`, and `test_model_expansion.py` (all 5/5 real passes). |
| **2.2** | `crossfilter_demo_brd.md`, `crossfilter_demo_prd.md`, `cross-filter-schema-decoder.md`, `PROTOTYPE_SPEC.md`, `repo-overworld-prd-brd.md`, `pbip-summary/SKILL.md`, `testing_and_validation.md` | Fix all 32 broken relative links (and update `repo-overworld-prd-brd.md`'s stale gate table to link to `RYB_AUDIT_REPORT.md` / current `docs/red-yellow-blue-review-standard.md`). | Deterministic link checker reports **0 broken relative links**. |
| **2.3** | `.agents/skills/db-lofi-eda/SKILL.md`, `github-issues/SKILL.md`, + 6 PBIP `SKILL.md`s | Resolve `db-lofi-eda` per owner answer (restore script or archive stub). Parameterize `github-issues` `<owner>/<repo>` and strip `ubuntu2604`-only instructions. Refresh CLI paths in the remaining 6 PBIP `SKILL.md`s. | Spot-check every command block references an existing repo path. |
| **2.4** | `README.md`, `products/itsy-bitsy-bites/feat/v1-spider-sim/discovery/PRD_BRD.md` | Sync `README.md` to live **Aisles 0–5** and list all 7 products (`product-loop`, `pbip-workbench`, `itsy-bitsy-bites`, `rocks-at-trains`, `hw-loop`, `local-model-overwatch`, `gnome-keybind-manager`). Update `itsy-bitsy-bites` PRD assertion count (`94/94` → `101+/101+`). | Manual skim + link checker pass. |

### Phase M3 — P2 Hygiene, Automated CI & Final Gate (~15–20 min)

| Step | Target File(s) | Exact Change | Verification |
|---|---|---|---|
| **3.1** | `pbir_theme_generator.html`, `pbir_mobile_theme_generator.html` | Add minimal `escHtml()` helper (`R-P2-1`). | Syntax check + manual smoke check if opened. |
| **3.2** | `.gitignore` | Add `.overwatch-sandbox/` (`R-P2-3`). | `git check-ignore .overwatch-sandbox/test` succeeds. |
| **3.3** | `.github/workflows/file-size-guard.yml` & new `.github/workflows/repo-checks.yml` | Pin `actions/checkout` to commit SHA (`R-P2-2`), keep `permissions: contents: read`. Run all 3 Python `unittest` suites + `test_model_expansion.py` + `test_game.mjs` + `test_sim.mjs` (Node) + a compact stdlib check for broken links & secrets/paths. | Workflow syntax valid and runs green on PR. |
| **3.4** | Re-run RYB Audit (`RYB_AUDIT_REPORT.md`) | Flip Red Team to **`PASS`** and Yellow Team to **`ACCEPTABLE`**, open PR against `main`, and await owner merge approval. | Clean `git diff main`, all tests green, 0 Red P0/P1 findings. |

### Phase M4 — Optional Post-Merge Cleanup & Next Discovery Cycle (Blue Team)
- Close or re-scope `ianfinkdata/product-loop#4` (`hw-loop` Controller Hub) and delete merged remote branch `origin/feat/rocks-at-trains`.
- Kick off a **new `Discover` cycle** (`prd-brd-requirements`) for the **Databricks Gold-Layer → PBIP/TMDL → Power BI Permissions** reference architecture (`B-3` + `B-4`).

---

## 3. Immediate Decision Needed From Owner
Before running M1–M3, confirm the 3 open choices in [PRD_BRD.md §8](./PRD_BRD.md):
1. **`db-lofi-eda` skill:** Restore missing script or retire/archive stub?
2. **`expressions.tmdl`:** Keep fixture read-only + add safe companion guide (recommended), or edit fixture directly?
3. **Execute M1–M3 on this branch now (at `Medium` effort) or merge these 4 discovery docs first as a clean planning PR?**
