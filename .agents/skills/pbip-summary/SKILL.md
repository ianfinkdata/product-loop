---
name: pbip-summary
description: >-
  Produces concise, token-efficient summaries of Power BI PBIP projects by
  inventorying report pages, visuals, model tables, measures, relationships,
  themes, and data-source patterns without dumping full JSON or TMDL files.
license: MIT
---

# PBIP Project Summarizer

Use this skill when someone asks what a `.pbip` project contains, wants a
high-level review of a Power BI report and semantic model, or needs a compact
project snapshot before a more focused investigation.

## Efficient Summary and Retrieval Workflow

1. **Check the repository catalog in `summaries/` first (if generated locally):**
   - `summaries/INDEX.md` and `summaries/inventory.json` are generated on demand by `--sync` (not currently checked into `product-loop`).
   - If present locally, read `summaries/INDEX.md` for a human-readable overview and `summaries/inventory.json` for structured metadata and `source_sha256` fingerprints.
   - For a specific project, use its current `<pbip-file-name>_*.md` in
     `summaries/` to answer review or retrieval questions. Superseded dated
     summaries are kept in `summaries/archive/`.
     Do not rescan the PBIP just to restate an archived summary. If the user asks
     for a fresh review, or no matching summary exists, continue to the
     inventory step.
2. **Detect drift or refresh a project summary:**
   - Repository-wide scans skip inspecting the `legacy/` directory. Existing
     legacy summaries remain in the catalog using cached inventory data, but
     are not checked or refreshed.
   - Check repository-wide status (`new`, `changed`, `unchanged`) without writing files:

     ```bash
     python3 .agents/skills/pbip-summary/scripts/summarize_pbip.py --status
     ```

   - Incrementally generate dated summaries for `new` or `changed` projects and
     refresh `summaries/INDEX.md` + `summaries/inventory.json`:

     ```bash
     python3 .agents/skills/pbip-summary/scripts/summarize_pbip.py --sync
     ```

   - Or target a single `.pbip` file, project directory, `.Report` folder, or
     `.SemanticModel` folder:

     ```bash
     python3 .agents/skills/pbip-summary/scripts/summarize_pbip.py path/to/project.pbip
     ```

   By default, single-project mode reuses and prints the current matching
   summary. If none exists, it writes a new Markdown summary to
   `summaries/<pbip-file-name>_YYYYMMDD_HHMMSS.md` using local time. Use
   `--refresh` to force a new dated summary; the superseded summary is moved to
   `summaries/archive/`. Use `--output PATH` to choose a specific output path.
3. Read the compact output first. It includes page order and active page,
   visual counts and projected fields, model table/measure counts, a bounded
   sample of measure names, relationships, theme names, and sanitized source
   indicators. It intentionally omits raw visual JSON, DAX bodies, data rows,
   GUIDs, and absolute connection paths.
4. Give the user a short narrative: report purpose and page progression,
   semantic-model role, notable interactions or calculations, and any material
   source or portability caveats. Distinguish what the metadata proves from
   what is only inferred.
5. Only for questions the inventory cannot answer, inspect the specific page,
   visual, measure, relationship, or partition files involved. Avoid rereading
   every visual or dumping the entire model when one focused read will do.
6. Do not modify or regenerate checked-in PBIP fixtures during a summary.

For extra detail, increase list limits with `--max-fields` or `--max-measures`.
Use `--help` for accepted inputs and options. When a project changes and the
archive may be stale, use `--refresh` rather than silently treating it as
current.

## Scheduled GitHub Actions Automation

- **Workflow:** Scheduled automation workflow (`.github/workflows/pbip-summary-inventory.yml`) is **not currently checked into `product-loop`**; invoke `summarize_pbip.py` and `generate_weekly_digest.py` locally on demand unless scheduled CI is enabled.
- **Weekly commit digest:** `generate_weekly_digest.py` checks the prior seven
  days of committed changes, includes `.pbip` files and `*.SemanticModel`
  contents, and excludes `legacy/` and all `*.Report` contents. When it finds
  in-scope commits, it writes
  `summaries/weekly/weekly_pbip_changes_YYYYMMDD.md` with deterministic
  commit-subject summaries, TMDL description-change flags, and focused SQL or
  Power Query M diffs. Report-only changes do not create a digest or trigger an
  inventory sync; `force_refresh` remains an explicit override.
- **Change Detection:** `summarize_pbip.py` classifies each discovered PBIP or
  standalone `.SemanticModel` as `new`, `changed`, or `unchanged` by comparing
  its LF-normalized `source_sha256` against embedded
  `<!-- pbip-summary-meta: ... -->` tags and `summaries/inventory.json` (with
  a git commit-timestamp fallback for pre-existing summaries).
- **Permissions & Token Constraints:** The workflow requests `contents: write`,
  `issues: write`, and `pull-requests: write`. If repository settings have
  `can_approve_pull_request_reviews` disabled, `GITHUB_TOKEN` still pushes the
  `automation/pbip-summary-inventory` branch and updates the tracking issue,
  falling back to a direct compare URL unless **Allow GitHub Actions to create
  and approve pull requests** is enabled in **Settings → Actions → General** or
  a `PBIP_SUMMARY_TOKEN` secret is configured.
- **Deduplication & Failure Reporting:** Reruns reuse the
  `automation/pbip-summary-inventory` branch, update any open PR for that
  branch, and update a single tracking issue tagged with
  `<!-- pbip-summary-automation-issue -->`. Workflow failures post the failed
  run URL via `<!-- pbip-summary-automation-failure -->`.
