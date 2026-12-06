# Lean PRD / BRD — GNOME Keybind Manager (`repo-terminal-shortcuts`)

- **Product:** `gnome-keybind-manager`
- **Feature Lane:** `products/gnome-keybind-manager/feat/repo-terminal-shortcuts/`
- **Tracking Issue:** `ianfinkdata/product-loop#6`
- **Canonical Living Delivery:** `ianfinkdata/ubuntu2604` (`scripts/setup-terminal-shortcut.sh`, `scripts/show-keybinds.sh`, `scripts/show-commands.sh`; Issues #88, #89)
- **Status:** Stage 3/4 — External Showcase (Living Scripts Stay in `ubuntu2604`; No Duplicate Copy Here)

---

## 1. Problem Statement
On Ubuntu 26.04 (GNOME + Ptyxis), binding `Ctrl+Alt+T` (and sibling hotkeys) to land directly inside specific git repositories requires unbinding built-in `media-keys` shortcuts and juggling indexed `gsettings` `custom-keybindings` paths (`custom0/`, `custom1/`, …). Doing this manually via GUI Settings does not scale across machines, risks clobbering existing shortcuts (such as Flameshot), and makes active shortcuts hard to recall.

## 2. Target User & Value
- **User:** Multi-machine Ubuntu / GNOME developers who live in 2–5 core repositories and want deterministic, OS-native keyboard shortcuts.
- **Unit of Work:** One idempotent shortcut sync + live keystroke-triggered cheat sheet (`Super+K`) with zero GUI wrapper overhead.
- **Expected Value:** Eliminates repetitive `cd ~/github/<repo>` friction, establishes a clear two-tier mental model (`Ctrl+Alt+<key>` for repo terminals, `Super+<key>` for apps/files/utilities), and stays 100% reproducible across installs with zero `sudo`.

## 3. Canonical Architecture & Anti-Creep Rule
- **Single Source of Truth:** The living scripts (`scripts/setup-terminal-shortcut.sh`, `scripts/show-keybinds.sh`, and `scripts/show-commands.sh`) stay **exclusively** in `ianfinkdata/ubuntu2604` (wired into `scripts/lib/bootstrap-steps.sh`).
- **No Duplicate Delivery Files:** `product-loop` holds only the discovery, product decisions, and Red → Yellow → Blue review record — never a copy of the scripts — to prevent file creep and stale versions as shortcuts evolve.

## 4. Shipped Capabilities (v1 in `ubuntu2604`)
- **Two-tier shortcut convention:**
  - `Ctrl+Alt+<key>` reserved for repo-scoped Ptyxis terminals (`T` → `ubuntu2604`, `U` → `unreal`, `P` → `product-loop`).
  - `Super+<key>` reserved for launching specific apps, files, utilities, and paired repo command sheets (`Super+K` → live keybinds viewer; `Super+T` → `ubuntu2604` + Ubuntu agnostic commands; `Super+U`/`Super+P` → coming-soon placeholder windows for `unreal` / `product-loop`; preserves existing `Shift+Super+S` Flameshot binding).
- **Idempotent `gsettings` sync:** Unbinds built-in `Ctrl+Alt+T` and `<Super>p` (`switch-monitor`, preserving `XF86Display`), updates managed bindings in place without clobbering unrelated custom shortcuts, and supports `--restore` rollback.
- **Live keybinds cheat sheet (`Super+K`) & commands viewer (`Super+T`):** Queries live GNOME `gsettings`, groups bindings by tier, renders in a placed Ptyxis window (dismisses on any keypress), and supports `--render` for inline stdout.

## 5. Red → Yellow → Blue Review Record

| Lane | Gate Type | Findings & Decisions | Status |
|---|---|---|---|
| **Red Team** | Blocking | Zero `sudo` required; `shlex.quote` applied to paths/commands; zero private paths hardcoded in scripts (`$HOME`-resolved at runtime); preserves unrelated custom keybindings; reversible via `--restore`. | **PASS** |
| **Yellow Team** | Gate | **Shipped OS-native, skipped GUI wrapper.** Because GNOME itself triggers the scripts via keystrokes, a UI app wrapper adds maintenance cost for zero UX gain. **Anti-creep call:** keep living scripts solely in `ubuntu2604` and track only discovery/review artifacts here. | **PASS** |
| **Blue Team** | Non-Blocking | **Future weigh-in (defer until friction appears):** Externalize shortcuts into a declarative `keybinds.json`/`toml` profile with `--dry-run`/`--diff` preview, `--export` snapshot, and mocked-`gsettings` unit tests once shortcut count outgrows direct script edits. | **Logged** |
