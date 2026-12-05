# Repository Lifecycle Guide — Coalesce, Graduate & Retire

This guide defines how products move into, out of, and alongside **`product-loop`**. Treat `product-loop` as a **Product Studio** (shared discovery, prototyping, and Red → Yellow → Blue governance) rather than a permanent monolith for every artifact forever.

```text
  [Donor / Scratch Repos] ──(1. Coalesce)──► [product-loop (Studio / R&D)]
        │                                       • discovery/ + delivery/
        ▼                                       • shared .agents/skills/
  [3. Retire & Archive]                         • Red → Yellow → Blue gates
                                                      │
                     ┌────────────────────────────────┴────────────────────────────────┐
                     ▼ (2a. Clean-Break Drop)                                          ▼ (2b. Resplit)
        [Private Production / OS Host]                                    [Standalone Public Repo]
         • Clean delivery/ artifact only                                   • Distinct audience / CI / releases
         • No discovery clutter                                            • Linked as reference-only in studio
         • One-way updates from product-loop
```

---

## 1. Coalesce (Bring Work Into the Studio)

Coalesce scattered prototypes or single-purpose tools into `products/<product>/` when:
- Multiple ideas share the same workflow (PRD/BRD → Prototype → Red/Yellow/Blue Audit → Learn).
- The shared `.agents/skills/` and folder conventions are still evolving and benefit from real multi-product stress testing.
- You want one clean portfolio surface (`index.html`) without maintaining parallel templates and checklists.

**Pre-Coalesce Checklist:**
1. **Audit for redundancy:** Check open branches and existing `products/` folders so already-merged or duplicate scripts are not copied twice.
2. **Separate `discovery/` from `delivery/`:** Place PRDs, BRDs, specs, and lo-fi EDAs in `feat/<feature>/discovery/` and living code/tests in `feat/<feature>/delivery/`.
3. **Pass the Red Team Gate before public commit:** Strip private paths, credentials, scratch outputs, and legacy fixtures per [`docs/red-yellow-blue-review-standard.md`](red-yellow-blue-review-standard.md).

---

## 2. Graduate (Clean-Break Promotion or Resplit)

Do not split a product out of `product-loop` prematurely. Graduate only when a product clears **Red Team (`PASS`) + Yellow Team (`ACCEPTABLE`)** and hits a clear trigger below.

### Path A — Clean-Break Drop to a Private Production / OS Host
Use this when a product is ready for daily use in a private personal workspace or OS environment without dragging R&D clutter into it:
1. **One-way delivery:** Keep all feature development, specs, and bugfixes in `product-loop`. Never silently patch the deployed copy in the private host — fix it in `product-loop` (`fix/<slug>/`) and re-drop.
2. **Ship only the runtime artifact:** Copy only the clean `delivery/` output (e.g., standalone HTML, CLI script, or launcher) or install a pinned release tag via bootstrap. Leave `discovery/`, draft specs, and scratch files behind.
3. **Stamp provenance (1 line):** Record the source tag or commit in the deployed launcher/header (e.g., `Source: product-loop@<tag-or-sha>`) so drift is immediately visible.

### Path B — Resplit Into a Standalone Public Repository
Use this when a product outgrows the studio and hits one or more **Graduation Triggers**:
- **Audience / Distribution split:** Users want to clone, install, or play *just* this product without the rest of the studio.
- **CI / Release divergence:** The product needs its own release tags, packaging pipeline (e.g., PyPI, game build), or heavy dependencies.
- **Process stability:** It rarely requires updates to the shared `.agents/skills/` loop.

**How to Resplit Cleanly:**
1. Extract `products/<product>/` via `git subtree split --prefix=products/<product>` (to preserve history) or a clean fresh-history snapshot (to start lean).
2. Remove the duplicated code from `product-loop` and replace it with a **reference-only link** in `README.md` and `index.html` (zero code duplication).

---

## 3. Retire (Sunset a Donor Repository Cleanly)

Once a donor repository's active tools have coalesced into `product-loop`, retire the donor repo so neither humans nor AI agents accidentally edit stale code:

1. **Audit unmerged branches:** Inspect every unmerged branch against `product-loop` to confirm nothing unique and still needed is stranded (and nothing redundant is re-imported).
2. **Delete staging copies:** Remove any temporary staging folders inside the donor repo so `product-loop` is the sole source of truth.
3. **Add Tombstone Banners:** Place a short **RETIRED / ARCHIVED** warning at the top of the donor repo's `README.md` and `AGENTS.md` pointing directly to `product-loop/products/<product>/`. *(The `AGENTS.md` banner is critical so AI agents stop and redirect immediately.)*
4. **Final Sync & Archive:** Push the final retirement commit to all remotes (including any local backup remote), then enable **Archive this repository (Read-Only)** in GitHub Settings.
