# Red, Yellow & Blue Team Audit Report — `product-loop`

- **Audit Target:** `product-loop` repository (`main` @ `20a7d26`, 217 tracked files, 4.79 MB, 17 commits across all refs)
- **Audit Date:** 2026-12-21
- **Standard Applied:** [`docs/red-yellow-blue-review-standard.md`](../../../../../docs/red-yellow-blue-review-standard.md) (strict **Red → Yellow → Blue** order)
- **Baseline Test Run:** **140 / 140 automated assertions passing** (`overworld-market` 5/5, `controller-hub` 9/9, `device-registry` 6/6, `rocks-at-trains` 19/19, `itsy-bitsy-bites` 101/101)
- **Branch:** `feat/ryb-audit-and-exec-brief` (discovery/audit artifacts only; `main` and reference fixtures untouched)

---

## Summary Gate Matrix (Post-Remediation Re-Audit — 2026-12-21)

| Lane / Gate | Initial Verdict (`20a7d26`) | Re-Audit Verdict (M1–M3) | Key Findings |
|---|---|---|---|
| **Red Team (Security & Hardening — Blocking)** | `FAIL — REMEDIATE P1 GAPS` | **`PASS`** | **0 P0 leaks, 0 open P1 gaps, 0 open P2 gaps.** `R-P1-1` fixed + unit-tested (`4/4`), `R-P1-2` fixed (`?mode=ro` + quoted identifiers), `R-P1-3` mitigated via `SQLITE_PBI_CONNECTOR_SAFE.md` (fixture preserved), `R-P1-4` fixed + tested (`105/105`), `R-P2-1/2/3/4` resolved (including SHA-pinned GitHub Actions and `check_repo_hygiene.py`). |
| **Yellow Team (Product & Simplicity — Gate)** | `ACCEPTABLE WITH NOTES` | **`ACCEPTABLE`** | **152/152 assertions + 5/5 TMDL stages passing**, **0 broken links** across 227 tracked files, 6 stale script defaults repaired, **`db_lofi_eda.py` rebuilt clean** (`?mode=ro`, no calendar-gate cron clutter; `4/4` tests), 8 `SKILL.md`s updated, `README.md` synced to live Aisles 0–5 and all 7 studio products. |
| **Blue Team (Learn & Improve — Non-Blocking)** | `LOGGED (NON-BLOCKING)` | **`LOGGED (NON-BLOCKING)`** | Remaining v2+ items: `B-2` split large single-file generators, `B-3` `sqlglot` Spark SQL / Databricks AST upgrade, `B-4` Databricks Gold-layer → PBIP/TMDL reference blueprint, `B-6` close/re-scope open issue `#4` and prune local stale `origin/feat/rocks-at-trains` ref, plus **`B-9` document later-added fixture items** (`__metadata` 10 cols, `_measures` 1 col + 2 measures, and `dim_opportunity_status`'s calculated column `Opportunity Status Group`, plus fix `inspect_tmdl_model.py` trailing `' =` parsing on calculated column names). All 6 core tables have descriptions and all UUIDs pass. |
| **Promotion Decision** | `Hold` | **`CLEAR TO PROMOTE (PR → main)`** | Red `PASS` + Yellow `ACCEPTABLE` cleared on `feat/ryb-audit-and-exec-brief`. Ready for owner PR review and merge. |

---

## 1. Red Team Audit (Security & Defensive Hardening — Blocking)

### 1.1 Confirmed Compromised / Leaked Sensitive Information (P0 — Immediate Blocker)
- **None (0 confirmed hits).**
  - **Secrets & credentials sweep (working tree + 17-commit git history):** Zero API keys, GitHub tokens, PATs, private keys, JWTs, OAuth blobs, `.env` files, or live connection strings.
  - **Private path sanitization:** The prior #47 P0 path in `products/pbip-workbench/shared/PBIP_Files/crossfilter_demo/crossfilter_sales.SemanticModel/definition/expressions.tmdl:1` is already scrubbed to a generic placeholder (`<drive>:\path\to\cross_filter_sample.db`). All remaining path pattern hits across tracked files are generic doc examples (`AGENTS.md:15`, `docs/red-yellow-blue-review-standard.md:60`, `red-yellow-blue-audit/SKILL.md:65`, `testing_and_validation.md:50`), regex assertions in `test_game.mjs:479`, or synthetic test fixtures (`/home/alice/...` and `AA:BB:CC:DD:EE:01` in `test_device_registry.py`).
  - **SQLite databases (`?mode=ro` inspection):** `products/pbip-workbench/shared/data/calendar.db` (`1,306,624` bytes; `calendar_dim` 7,671 rows, `dynamic_calendar` view 1,461 rows) and `cross_filter_sample.db` (`532,480` bytes; 6 synthetic tables, 1,000-row spine) contain zero emails, paths, hostnames, or Databricks/Fabric tenant URLs.
  - **Commit author identity:** All 17 commits use GitHub's privacy-preserving `users.noreply.github.com` email.
  - **Zero `shell=True`, `os.system`, `os.popen`, `pickle`, `yaml.load`, or unpinned installers** across all Python/shell scripts. All `subprocess.run` / `Popen` calls pass argument lists with explicit `shell=False` or default `False`.
  - **Public-name note (non-leak):** `Cavebox` / `cavebox` appears in `products/hw-loop/feat/controller-hub/discovery/PRD_BRD.md:21` and `products/local-model-overwatch/feat/v1-overwatch-starter/discovery/PRD_BRD.md:90`. This is an intentionally public project hostname per owner guidelines, not a secret.

### 1.2 Potential Security Risks & Hardening Gaps (P1 — Remediation Required)

| ID | Location | Finding | Remediation |
|---|---|---|---|
| **R-P1-1** | `products/pbip-workbench/feat/pbir-template-engine/delivery/pbir_template_engine.py:32,178,331` | **Broken fixture overwrite guard (silent fail-open).** `PROTECTED_FIXTURES_DIR = (REPO_ROOT / "PBIP_Files").resolve()` resolves inside `feat/pbir-template-engine/PBIP_Files` (which does not exist) instead of `products/pbip-workbench/shared/PBIP_Files`. Combined with `shutil.rmtree(out_dir)` (L178) and `shutil.rmtree(out_report_dir)` (L331) under `--overwrite`, `_guard_fixture_write()` silently fails to protect checked-in PBIP fixtures. | Resolve `PROTECTED_FIXTURES_DIR` relative to the studio `shared/PBIP_Files` path (and guard `shared/data/` too), fail closed if the resolved target equals the repo root or a parent directory, and add a unit test verifying `PermissionError` is raised on `shared/PBIP_Files` writes. |
| **R-P1-2** | `.agents/skills/pbir-mockup-generator/scripts/generate_mockup.py:613,618` | **SQLite opened without `?mode=ro` + unescaped identifier interpolation.** `sqlite3.connect(str(sqlite_db_path))` opens databases read-write (risking unintended writes or `-wal`/`-shm` side effects), and `f'SELECT * FROM "{tname}"'` does not double-escape embedded quotes in `tname`. | Switch to `sqlite3.connect(f"file:{Path(sqlite_db_path).resolve().as_posix()}?mode=ro", uri=True)` and quote table identifiers via `'"' + tname.replace('"', '""') + '"'`. |
| **R-P1-3** | `products/pbip-workbench/shared/PBIP_Files/crossfilter_demo/crossfilter_sales.SemanticModel/definition/expressions.tmdl:19-30` | **Unsafe M-to-Python template pattern (in reference fixture).** `DbTables` interpolates `DbFilePath` directly into a single-quoted Python literal (`db_path = '" & CleanDbPath & "'`), connects without `?mode=ro`, injects unescaped `tbl` into SQL, and mutates `globals()[tbl]`. Safe inside this static sample, but unsafe if copied verbatim for real deployments. | Do **not** blindly overwrite the fixture without Power BI Desktop re-validation. Instead, publish a hardened reference snippet (JSON-escaped path / env binding, `?mode=ro`, quoted identifiers, dict return instead of `globals()`) in `lineage-and-sql-explorer/delivery/` and document the caveat alongside the fixture. *(Optional owner decision: update `expressions.tmdl` in Power BI Desktop.)* |
| **R-P1-4** | `products/itsy-bitsy-bites/feat/v1-spider-sim/delivery/index.html:1853-1855,1888` | **Unescaped `innerHTML` with semi-untrusted values.** `hudProfile.innerHTML` interpolates `getActiveProfileName()` (user-editable `localStorage`), `mapperPadInfo.innerHTML` interpolates `connectedPadName` (`navigator.getGamepads()[i].id` — external USB/HID descriptor string), and L1888 escapes only `"` (`replace(/"/g, '&quot;')`) rather than `& < > " '`. | Replace `innerHTML` interpolation on dynamic values with `textContent` / DOM `createElement`, or add a shared `escHtml()` helper covering `&`, `<`, `>`, `"`, and `'`. Add a regression check in `test_sim.mjs` (matching `rocks-at-trains`'s TG-6 check). |

### 1.3 Defensive Hardening & Hygiene Gaps (P2 — Low-Risk Hardening)

| ID | Location | Finding | Remediation |
|---|---|---|---|
| **R-P2-1** | `products/pbip-workbench/feat/layout-and-theme-tools/delivery/pbir_theme_generator.html` (9 `.innerHTML` sites) & `pbir_mobile_theme_generator.html` (4 `.innerHTML` sites) | Missing `escHtml()` helper. Currently safe because `JSON.parse` only clones hardcoded internal `VIBES` constants (zero external import paths today), but fragile if JSON import is added later. | Add a small `escHtml()` helper and escape labels/hex values before future import features are built. |
| **R-P2-2** | `.github/workflows/file-size-guard.yml:14` | Uses floating tag `actions/checkout@v4` instead of a full commit SHA (workflow `permissions: contents: read` is already properly minimal). Also `find "{}"` lacks explicit guard for odd filenames (though `-0` handles spaces). | Pin `actions/checkout` to a verified commit SHA when updating workflows. |
| **R-P2-3** | `.gitignore` | Blocks `*.db-wal`, `*.db-shm`, `*.db-journal`, `__pycache__/`, `.env`, `*.local.json`, `products/hw-loop/local/`, and `**/.pbi/localSettings.json`, but does not yet exclude `.overwatch-sandbox/` (referenced as a candidate untracked folder in `local-model-overwatch` PRD). | Add `.overwatch-sandbox/` to `.gitignore` once `local-model-overwatch` M1 sandbox location is confirmed. |
| **R-P2-4** | `products/itsy-bitsy-bites/feat/v1-spider-sim/delivery/index.html` vs. `products/rocks-at-trains/feat/v1-holiday-arcade/delivery/index.html` | `rocks-at-trains` includes automated hygiene test `TG-6` (zero URLs, zero `innerHTML`, safe `localStorage`), whereas `itsy-bitsy-bites` and `index.html` (`generate_repo_overworld.py`) do not enforce a uniform repo-wide static check. | Fold a lightweight stdlib static hygiene check into CI (or a shared test script). |

### 1.4 Clean Red Team Checks Verified
- `products/rocks-at-trains/feat/v1-holiday-arcade/delivery/index.html`: Zero external URLs, zero `innerHTML`/`outerHTML`/`document.write`, `try/catch` around `localStorage` & clipboard, `19/19` tests green.
- `index.html` / `generate_repo_overworld.py`: Uses `esc()` escaping on dynamic text and `test_render_html_escapes_script_closing_tag_and_title` (`5/5` green). Only external URL is the intentional partner link to `https://github.com/ianfinkdata/unreal`.
- `products/pbip-workbench/feat/layout-and-theme-tools/delivery/pbir_layout_editor.html:1863`: `fetch('templates/PBIR_template.json')` is gated to `http(s)` and same-origin relative path only (no CDN/tracker).
- `products/hw-loop/` (`device_registry.py`, `controller_hub.py`): Strict OS-action allowlist, `shell=False`, timeouts, atomic `0600` local store writes, `try/finally` `EVIOCGRAB`/`uinput` teardown (`15/15` tests green).
- `products/pbip-workbench/feat/lineage-and-sql-explorer/delivery/load_sqlite_to_dataframes.py`: Enforces `?mode=ro` URI mode (L117) and single-statement SELECT/WITH/EXPLAIN validation (L120-138).

---

## 2. Yellow Team Review (Product Mindset & Simplicity — Gate)

### 2.1 Product Mindset & Problem Fit
- **Verdict:** **`ACCEPTABLE WITH NOTES`**
- **What is working well:**
  - The repo successfully evolved from a single PBIP script dump into a **spec-governed AI Product Studio** (`Discover → Prototype → Gate → Learn`) with consistent `feat/`/`enhance/`/`fix/` and `discovery/`/`delivery/` lanes.
  - Every active product ships the **cheapest useful artifact** (zero-CDN offline HTML, stdlib Python CLI, pure-Python `evdev`/`uinput`, Markdown PRD/BRD specs) backed by fast, dependency-free automated tests (`140/140` passing in <1s).
  - The **Hub-and-Satellite cross-filter pattern** (`crossfilter_demo` + `cross-filter-schema-decoder.md`) is genuinely reusable across verticals (Sales, Healthcare, Claims, Supply Chain) rather than a brittle one-off report.
  - `gnome-keybind-manager` cleanly exemplifies the **Anti-Creep Rule** (living scripts stay in `ubuntu2604`; `product-loop` stores only discovery + RYB audit record).

### 2.2 Concrete Product & Reusability Gaps (Post-Coalesce Drift)

1. **Stale Python script default paths (6 scripts broken after coalesce):**
   - `products/pbip-workbench/feat/lineage-and-sql-explorer/delivery/load_sqlite_to_dataframes.py:31-33` — `DEFAULT_DATA_DIR = REPO_ROOT / "data"` misses `products/pbip-workbench/shared/data/`.
   - `products/pbip-workbench/feat/pbir-template-engine/delivery/generate_pbip_gallery.py:25-26` — `DEFAULT_ROOT = REPO_ROOT / "PBIP_Files"`, `DEFAULT_OUTPUT = REPO_ROOT / "PBIP_Tools" / "pbip_template_gallery.html"` miss the coalesced paths.
   - `products/pbip-workbench/feat/pbir-template-engine/delivery/pbir_template_engine.py:32` — `PROTECTED_FIXTURES_DIR` (also escalated as Red **R-P1-1**).
   - `.agents/skills/pbip-summary/scripts/generate_weekly_digest.py:19,256` — `EXTRACTOR_PATH` and `--output-dir` point to deleted root `scripts/` and `summaries/`.
   - `.agents/skills/tmdl-model-expander/scripts/inspect_tmdl_model.py:228` — default path points to `PBIP_Files/...`.
   - `.agents/skills/tmdl-model-expander/scripts/test_model_expansion.py:22,58-61` — points to deleted root `PBIP_Files/` and `scripts/`, AND **silently returns `True`** (`Skipping: extract_m_and_sql.py not found`) — a silent-green test gap.
2. **Broken relative Markdown links (32 links across 6 files):**
   - `.agents/skills/pbip-summary/SKILL.md` (2), `.agents/skills/tmdl-model-expander/references/testing_and_validation.md` (1), `cross-filter-schema-decoder.md` (2), `crossfilter_demo_brd.md` (5), `crossfilter_demo_prd.md` (5), `PROTOTYPE_SPEC.md` (3), `repo-overworld-prd-brd.md` (14 — also still shows stale 2026-11-28 `FAIL` gate note and links to deleted `public-spinout-manifest.md` and `red-and-yellow-team-review-standard.md`).
3. **Stale / mismatched `.agents/skills/` definitions (8 of 11 skills):**
   - **`db-lofi-eda/SKILL.md`:** Points to `scripts/db_lofi_eda.py`, `scripts/check_calendar_gate.py`, and `.github/workflows/calendar-gated-db-eda.yml` — **none exist in `product-loop`**.
   - **`github-issues/SKILL.md`:** Hardcoded to `ianfinkdata/ubuntu2604` (including `docs/index.html` and `scripts/archive_pipeline.py` rules) instead of parameterizing the target repo (`ianfinkdata/product-loop` vs. other repos).
   - `chat-to-query`, `embed-base64-background`, `pbip-summary`, `pbir-mockup-generator`, `pbir-template-engine`, `tmdl-model-expander` still show pre-coalesce CLI paths (`scripts/...`, `PBIP_Files/...`, `PBIP_Tools/...`, `data/...`).
4. **Portfolio front-door drift (`README.md` vs. `index.html`):**
   - `index.html` renders **6 Aisles (0–5)** including **Aisle 3: Rocks @ Trains Shelf**, while `README.md` still says **Aisles 0–4** and omits `rocks-at-trains`, `hw-loop`, `local-model-overwatch`, and `gnome-keybind-manager`.
   - `products/itsy-bitsy-bites/feat/v1-spider-sim/discovery/PRD_BRD.md` still cites `94/94` assertions (actual test run: **`101/101`**).
   - `generate_repo_overworld.py` still retains legacy `pbip` mode defaults (`PBIP_Tools/`, `PBIP_Files/`, `scripts/`) even though `product-loop` mode is the canonical build.

### 2.3 Keep vs. Cut / Consolidate Calls

| Asset / Area | Call | Rationale & Recommended Promotion Path |
|---|---|---|
| `products/product-loop/feat/overworld-market/` (`index.html`) | **KEEP** | Proven zero-CDN GitHub Pages front door (`5/5` tests). **Promote:** already live on Pages; sync `README.md` + `repo-overworld-prd-brd.md`. |
| `products/pbip-workbench/` (`feat/*` + `shared/`) | **KEEP (FIX PATHS)** | Flagship Power BI / semantic-layer showcase. **Promote:** Lo-Fi → Production after **R-P1-1/2/3** + stale path repair. |
| `products/rocks-at-trains/` | **KEEP** | Cleanest template of the 4-phase loop (`19/19` incl. `TG-6` security check). **Promote:** already live on Pages; add row to `README.md`. |
| `products/itsy-bitsy-bites/` | **KEEP (FIX ESCAPING)** | Strong gameplay showcase (`101/101` tests). **Promote:** fix **R-P1-4**, update PRD count to `101/101`. |
| `products/hw-loop/` | **KEEP (STABLE STUDIO)** | Cleanest stdlib Linux hardware utilities (`15/15` tests). **Candidate for future `ubuntu2604` clean-break drop** if daily use grows (`docs/repo-lifecycle.md`). |
| `products/local-model-overwatch/` | **HOLD / RESOLVE 3 OQs** | Strong containment spec (`agents.md`), zero shipped code yet. Resolve its 3 open questions (tok/s floor, `.overwatch-sandbox/`, runner) before M1 build. |
| `products/gnome-keybind-manager/` | **KEEP (LINK-ONLY)** | Exemplary external showcase pattern (zero duplicated scripts). |
| `.agents/skills/db-lofi-eda/SKILL.md` | **CUT OR RESTORE** | Currently broken (references 3 missing files). Either import the missing `db_lofi_eda.py` script cleanly or remove/archive the skill stub so agents never invoke dead commands. |
| `.agents/skills/github-issues/SKILL.md` | **CONSOLIDATE** | Parameterize `<owner>/<repo>` and strip `ubuntu2604`-only `docs/index.html` / `archive_pipeline.py` copy so one skill serves `product-loop` cleanly. |
| `generate_repo_overworld.py` legacy `pbip` mode | **DEPRECATE LATER** | Keep for test compatibility now, mark legacy, and focus future edits on `product-loop` mode. |

---

## 3. Blue Team Notes (Learn & Improve — Non-Blocking)

*Status: **`LOGGED (NON-BLOCKING)`** — None of the items below block v1 promotion; capture as future `enhance/` or `fix/` cycles.*

1. **B-1 — Add CI Test & Hygiene Workflow:** `.github/workflows/` currently checks only 5 MB file sizes. Add a lightweight stdlib workflow running the 3 `unittest` suites + Node/GJS game tests + a broken-link / stale-path / `innerHTML` hygiene check on every PR (0 external packages).
2. **B-2 — Split Monolithic Generators:** `.agents/skills/pbir-mockup-generator/scripts/generate_mockup.py` (`4,197` lines / 168 KB) and `generate_repo_overworld.py` (`3,800+` lines / 151 KB) are large single-file scripts. Extract HTML/CSS/JS templates into sibling modules only when next modified heavily.
3. **B-3 — AST SQL Lineage Upgrade (Databricks Readiness):** `parse_sql_dependencies.py` uses regex CTE parsing. Add optional `sqlglot` AST parsing with Spark SQL / Databricks SQL dialect support when connecting to real Gold-layer SQL views.
4. **B-4 — Harden `crossfilter_demo` Reference Pattern for Databricks Gold Layer:** Document a companion "Power BI + Databricks Gold-layer" reference architecture showing Direct Lake / Databricks SQL Warehouse → Semantic Model (TMDL) → Existing Power BI Permissions (RLS/App/Workspace), keeping zero credentials in git.
5. **B-5 — Repo-Wide Copy & Count Drift Check:** Auto-verify `README.md` aisle/product counts, `PRD_BRD.md` assertion counts (`94` vs `101`), and `index.html` door count in one deterministic script.
6. **B-6 — Clean Up Merged Branch & Open Issue Triage:** Delete merged remote branch `origin/feat/rocks-at-trains` (merged in PR #9) and review open issue `#4` (`hw-loop: Controller Hub`, already delivered in `6093c4b` — close or re-scope to its Blue Team slider/haptic items).
7. **B-7 — Remove `Template_background_horiz.base64.txt` Duplication Risk:** Note in `embed-base64-background` docs that PNG → `.base64.txt` → theme JSON are derived artifacts so edits start from the source PNG.
8. **B-8 — Shared Python Helper for `?mode=ro` & Fixture Guards:** Extract `connect_readonly()` and `guard_fixture_write()` into a tiny shared helper once a third PBIP script needs them, avoiding drift across scripts.
