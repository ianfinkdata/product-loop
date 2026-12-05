# Initial Prototype Spec: PBIP Overworld (v1)

## Prototype Note
- **Question / decision:** Can a single offline, double-clickable HTML page combine an 8-bit side-view platformer hub, a toggleable Mind-Map, early-PC shareware-style locked doors, and a plain-English command bar to make `product-loop` immediately understandable to non-technical and technical users alike?
- **Intended audience:** Non-technical product/business partners (default), BI analysts, analytics engineers, and prompt-first explorers.
- **Artifact and fidelity:** Low-fidelity interactive HTML prototype (`discovery/prototypes/repo-overworld/pbip_overworld.html`, to be built after plan sign-off) with a bare-bones stick-figure avatar (no sprite animation), crisp retro framing, and **real** repository content for Doors 0–1 plus **real** counts for shareware-locked Doors 2–5.
- **Data and sources:** Read-only snapshot harvested from `product-loop` (`README.md`, `PBIP_Tools/`, `PBIP_Files/`, `scripts/`, `summaries/INDEX.md`, `data/`, `discovery/`, and `.agents/skills/`). No synthetic data needed; no checked-in fixtures or templates modified.
- **Assumptions and limitations:**
  - Single-file offline HTML (`file://`) cannot read live disk files dynamically; refreshing repo snapshots requires re-running the standard-library generator script.
  - Prompt control uses a built-in deterministic plain-English parser (zero AI API keys or external servers), so unusual phrasing falls back to friendly suggestions rather than open-ended conversation.
  - Doors 2–5 are intentionally locked shareware teasers in v1; only Door 0 (Tutorial / `README.md`) and Door 1 (`PBIP_Tools/`) open full interactive content.
- **Feedback and findings:** *Pending owner review of spec and post-build persona playtests (see Section 8 Scorecard).*
- **Recommendation / next step:** Review and confirm the two open questions in the [PRD/BRD](../../requirements/repo-overworld-prd-brd.md) (title + Door 1 choice), then build M1–M4 per [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md).
- **Status:** `exploratory` (spec ready for review)

---

## 1. Game Start Screen = Overworld Splash Experience

When the user opens `pbip_overworld.html`, the screen opens directly onto the 8-bit Overworld stage dimmed behind a crisp retro **Start Screen Overlay** (styled after classic early-90s PC shareware splash screens):

- **Title Banner:** `PBIP OVERWORLD — EPISODE I: THE TOOLBOX` (working title) with a 1-sentence plain-English hook: *"Explore how Power BI reports and data lineage work in plain English—walk through open doors, unlock skills, and peek at upcoming shareware episodes."*
- **Three Ways to Play (Visual Legend):**
  1. **Click Anywhere:** Click doors, map nodes, or buttons with your mouse.
  2. **Keyboard Platformer:** `←` `→` (or `A` / `D`) to walk, `Space` / `↑` / `W` to jump, `Enter` / `E` to open a door, `M` for Mind-Map, `K` for Skill Book.
  3. **Prompt Bar:** Type plain English at the bottom anytime—e.g. `"navigate to door 1"`, `"open tutorial"`, `"show map"`, or `"what have I unlocked?"`.
- **Shareware Edition Badge:** Shows `SHAREWARE PROTOTYPE v1.0 — 2 of 6 Doors Unlocked (Tutorial + PBIP Tools)`.
- **Primary Action:** `[ Press ENTER or Click to Enter Overworld ]` (or typing `"start"` in the prompt bar) dismisses the splash screen cleanly, placing the stick-figure avatar at the Tutorial spawn point. Players can reopen this splash/help card anytime via the `? Help` button or `"help"` prompt.

---

## 2. 2D Side-View Overworld & Door Layout

The Overworld is a single, clean 2D horizontal side-view room (sized to fit comfortably on a laptop screen with optional gentle scrolling) featuring a ground floor, two simple elevated platforms for light jumping fun, and **6 clearly numbered doors**.

```text
+------------------------------------------------------------------------------------+
| [PBIP OVERWORLD]   Episode I: PBIP Tools   | Unlocked: 0/4 Skills | [Map (M)] [?]  |
+------------------------------------------------------------------------------------+
|                                                                                    |
|                        +-------+               +-------+                           |
|                        | D1    |               | D3    |                           |
|          +-------+     | TOOLS |               |SCRIPTS|     +-------+             |
|          | D0    |     +-------+   +-------+   +-------+     | D4    |   +-------+ |
|    o     | TUTOR |                 | D2    |                 | DATA/ |   | D5    | |
|   /|\    |README |                 | FILES |                 | SUMM  |   | DISCO | |
|   / \    | [OPEN]|     [OPEN]      | [LOCK]|     [LOCK]      | [LOCK]|   | [LOCK]| |
|====================================================================================|
| [ Prompt > navigate to door 1                                            ] [ Run ] |
+------------------------------------------------------------------------------------+
```

### Door Roster (v1 Grounded in Real `product-loop` Contents)

| Door | Name & Badge | Repo Source | v1 State | What Happens When Entered |
|---|---|---|---|---|
| **Door 0** | **Tutorial Hall** (`[OPEN]`) | `README.md` | **Unlocked** | Opens a 3-step plain-English tour ("Why this repo exists", "How data flows from SQL to visuals", "How to explore this game") + awards the **"Overworld Navigator"** starter badge. |
| **Door 1** | **PBIP Tools Arcade** (`[OPEN]`) | `PBIP_Tools/` | **Unlocked (v1 Showcase)** | Opens plain-English cards for all **6 browser tools** (`pbip_template_gallery.html`, `pbir_layout_editor.html`, `pbir_mobile_layout_editor.html`, `pbir_theme_generator.html`, `pbir_mobile_theme_generator.html`, `visual_template_mockup.html`) + **4 JSON templates** in `PBIP_Tools/templates/`. Each card includes a direct relative link (`../../../PBIP_Tools/...`) and an optional `"Under the Hood"` toggle. Unlocks 3 skills: `pbir-mockup-generator`, `pbir-template-engine`, `embed-base64-background`. |
| **Door 2** | **PBIP Project Vault** (`[LOCKED — EPISODE II]`) | `PBIP_Files/` | **Shareware Gated** | Shows an authentic shareware teaser modal with **real counts** (2 active projects: `crossfilter_sales`, `visual_template`; 4 legacy projects) and silhouettes of locked skills (`pbip-summary`, `tmdl-model-expander`). Explains where the real files live on disk if the user wants to peek directly. |
| **Door 3** | **Lineage Workshop** (`[LOCKED — EPISODE III]`) | `scripts/` | **Shareware Gated** | Shows shareware teaser with **real count** (12 utility scripts covering SQL extraction, dependency parsing, report lineage, and gallery generation) and plain-English preview of the SQL → M → Model → Visual trail. |
| **Door 4** | **Summary & Data Library** (`[LOCKED — EPISODE IV]`) | `summaries/` & `data/` | **Shareware Gated** | Shows shareware teaser with **real totals** from `summaries/INDEX.md` (6 projects, 51 tables, 262 columns, 87 measures, 21 relationships, 12 report pages) + 2 SQLite databases (`calendar.db`, `cross_filter_sample.db`), teasing locked skills `chat-to-query` and `db-lofi-eda`. |
| **Door 5** | **Discovery & Blueprints** (`[LOCKED — EPISODE V]`) | `discovery/` | **Shareware Gated** | Shows shareware teaser explaining how business/product requirements, prototypes, and reference links are organized—noting *"You are reading one of these prototypes right now!"* |

---

## 3. Stick-Figure Avatar & Simple Platformer Mechanics

- **Visual Style:** Clean vector/canvas stick figure (circle head, line torso, simple limbs—**zero sprite sheets or frame animations** required in v1). Keeps focus 100% on content clarity while still feeling playful.
- **Movement Rules:**
  - Smooth left/right movement across the floor and onto low decorative step platforms.
  - Simple upward jump (`Space` / `↑` / `W`) with forgiving gravity—no bottomless pits, no timers, no enemies, and no way to get stuck.
  - Walking near a door highlights its frame and displays a subtle floating prompt pill: `Press ENTER / E or Click to Open Door 1`.
  - When a user triggers navigation via **Mind-Map click** or **Prompt command** (e.g., `"navigate to door 1"`), the stick figure smoothly glides (or steps directly) over to that door's coordinates so spatial state always matches what is on screen.

---

## 4. Toggleable Mind-Map Overlay (`M`)

Pressing `M`, clicking `[Map (M)]`, or typing `"show map"` opens a clean Mind-Map panel overlaying the stage:

- **Structure:** Central hub node (`product-loop`) branching into the 6 Door nodes (Doors 0–5), with child leaf nodes showing the 6 `PBIP_Tools` items under Door 1 and the 7 repo skills positioned under their respective doors.
- **Visual State Legend:**
  - **Solid Bright Node:** Unlocked & Explored
  - **Outlined Ready Node:** Unlocked & Unvisited
  - **Padlock Dashed Node:** Shareware Locked (Episode II–V teaser)
- **Interactive Navigation:** Clicking any node (or selecting via keyboard arrows + `Enter`) closes the overlay, moves the stick figure to that door, and opens its Door Drawer (or Shareware Teaser).

---

## 5. Skill Book & Soft Unlock System

Clicking `[Skills (K)]`, pressing `K`, or typing `"what have I unlocked?"` opens the **Skill Book**:

- **v1 Unlockable Badges & Skills (4 total in v1):**
  1. **Overworld Navigator** *(Starter Badge)* — Unlocked by visiting Door 0 (`README.md` Tutorial Hall).
  2. **`pbir-mockup-generator`** — Unlocked by exploring Door 1 and viewing the visual mockup / layout tools.
  3. **`pbir-template-engine`** — Unlocked by exploring Door 1's template gallery / template concepts.
  4. **`embed-base64-background`** — Unlocked by exploring Door 1's theme generator tools.
- **Locked Shareware Silhouettes (4 future skills):** `pbip-summary`, `tmdl-model-expander`, `chat-to-query`, `db-lofi-eda` appear as mysterious greyed-out cards labeled *"Unlocks in Episode II / Episode IV"*.
- **Plain-English Skill Cards:** Every unlocked skill shows (a) *What it does in plain English*, (b) *When you'd use it*, and (c) an optional *Under the Hood* path pointer to `.agents/skills/<name>/SKILL.md`.
- **Persistence & Safety:** Progress saves automatically in `localStorage` (with graceful in-memory fallback if blocked), includes **Export Progress (JSON)**, **Import Progress**, and **Reset Progress** buttons, and **never** blocks access to actual repository files on disk.

---

## 6. Three-Way Control Parity & Offline Command Parser

Every meaningful action in the game works identically across all three input styles:

| Action | Mouse / Click | Full Keyboard | Offline Plain-English Prompt Examples |
|---|---|---|---|
| **Enter / Dismiss Splash** | Click `Enter Overworld` | `Enter` or `Space` | `"start"`, `"begin"`, `"enter overworld"` |
| **Walk Left / Right** | Optional on-screen step buttons | `←` / `→` or `A` / `D` | `"walk left"`, `"walk right"` |
| **Jump** | Optional on-screen Jump button | `↑` / `W` / `Space` | `"jump"` |
| **Go to Specific Door** | Click any Door on stage | Walk to door + `Enter`/`E` (or `0`–`5` quick-jump) | `"navigate to door 1"`, `"go to tools"`, `"open tutorial"`, `"door 2"` |
| **Open Specific Tool (in Door 1)** | Click tool card link | `Tab` / `Arrow` + `Enter` | `"open theme generator"`, `"launch template gallery"`, `"open layout editor"` |
| **Toggle Mind-Map** | Click `[Map (M)]` | `M` | `"show map"`, `"open mind map"`, `"where am I?"` |
| **Toggle Skill Book** | Click `[Skills (K)]` | `K` | `"what have I unlocked?"`, `"show skills"`, `"progress"` |
| **Toggle Technical Details** | Click `Under the Hood` | `U` (inside drawer) | `"show technical details"`, `"under the hood"` |
| **Close Drawer / Help / Reset** | Click `Close` / `?` / `Reset` | `Esc` / `?` | `"close"`, `"back"`, `"help"`, `"commands"`, `"reset progress"` |

### Offline Command Parser Behavior
- **100% Local & Deterministic:** Runs inside browser JavaScript by normalizing lowercase text, stripping filler words (`"please"`, `"can you"`, `"take me to"`), and matching intent keywords + door/tool aliases (e.g., `"readme"`, `"tutorial"`, `"door 0"`, `"tools"`, `"pbip tools"`, `"arcade"`, `"vault"`, `"scripts"`, `"data"`, `"discovery"`).
- **Focus Safety:** Pressing `/` focuses the prompt bar immediately. While the cursor is inside the prompt bar, `A`/`D`/`W`/`M`/`K` type normally as text and **never** move the stick figure or toggle overlays. Pressing `Esc` returns focus to the Overworld stage.
- **Command History & Friendly Recovery:** `↑` / `↓` inside the prompt bar cycles previous commands. If a user types something unrecognized (e.g., `"show me power bi files"`), the status log replies gently without failing: *"I'm an offline command bar—not a full AI yet! Try `'go to door 2'` (PBIP Files) or type `'help'` to see everything I understand."*

---

## 7. Persona Playtest Scripts & Observation Scorecard

Run these quick 5-minute test scripts once v1 is built to validate and refine the personas in the [PRD/BRD](../../requirements/repo-overworld-prd-brd.md):

1. **Maya (Non-Technical Default — 5 min):** Open `pbip_overworld.html` cold with zero verbal coaching. Ask her to: (a) read the splash screen, (b) visit Tutorial Hall, (c) find a tool that helps preview Power BI reports, and (d) explain what a "Shareware Locked" door means. *Watch for any acronym that makes her pause.*
2. **Devon (BI Analyst — 5 min):** Ask Devon to locate the mobile layout editor and theme generator using the Mind-Map, open one real tool, and tell whether the plain-English card matched what opened.
3. **Alex (Keyboard-First — 5 min):** Unplug/ignore the mouse. Navigate to Door 0, Door 1, Door 3, open the Mind-Map, open the Skill Book, and inspect "Under the Hood" strictly via keyboard. *Watch for any focus trap.*
4. **Sam (Prompt-First — 5 min):** Ignore stage movement keys entirely. Complete the tutorial, visit Door 1, inspect Door 4's teaser, check unlocked skills, and open the Mind-Map using only typed plain-English prompts. *Record every phrasing the parser missed so aliases can be expanded.*

### Playtest Observation Scorecard (Copy/Fill per Session)

| Date | Tester / Persona | Control Mode Used | Time to Complete | Confusion or Missed Prompts | Actionable Copy / UX / Persona Update |
|---|---|---|---|---|---|
| *YYYY-MM-DD* | *e.g., Maya* | *Click + Prompt* | *e.g., 3m 10s* | *Record exact friction here* | *Update aliases, plain-English text, or persona doc* |
