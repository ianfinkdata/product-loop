# PRD / BRD: Local Model Overwatch (v1 — Starter & Model Qualification Harness)

- **Status:** Draft
- **Owner:** Ian Fink
- **Date:** 2026-12-05
- **Related Artifact:** [agents.md](../delivery/agents.md)
- **Usage Cadence & Reusability *(Mandatory)*:** Recurring, local-only spin-up & qualification workflow → **Package as a reusable local Agent Skill** (for certifying/failing each new model). CI/CD & GitHub Actions model promotion/deprecation are **explicitly deferred** to a future phase.

---

## 1. Problem Statement
- **Who is impacted:** Solo builder / operator getting started with local open-weight AI models on heavily constrained hardware (JB20B MiniPC: Celeron N5095A, SSE4.1/4.2 only, ~11–12 GiB practical RAM, DDR4-2133).
- **Current pain / gap:** Under-specced hardware leaves almost zero margin for blind trial-and-error. Without a structured qualification and containment layer, testing local models risks silent performance cliffs (swap thrashing, <4 tok/s stalls), hallucinated symbols, or unsafe file/network actions—making it hard to learn which models actually work for which tasks or whether cheap local product loops are even viable.
- **Status quo (cost of doing nothing):** Ad-hoc prompting wastes hours on models that look fine at first glance but fail under real repo constraints, burns paid cloud quota on tasks a small local model could handle, or introduces unvetted/unconstrained AI output directly into version-controlled repositories. Adopting a *"measure twice, cut once / slow down to speed up"* overwatch layer upfront prevents compounding pain later.

---

## 2. Expected Value & ROI
| Value Dimension | Baseline (Today) | Target (Post-Delivery) | Estimated Savings / Impact | Confidence / Assumptions |
|---|---|---|---|---|
| **Time** | Ad-hoc manual model trials (~1–2 hrs per model to discover OOM, slow prompt-eval, or hallucination limits) | Standardized fail-fast 5-test qualification run (~15–30 min per model) | ~1–1.5 hrs saved per model evaluated (`~7–10 hrs` across the initial 7-profile lineup) | `[ASSUMPTION]` Based on evaluating all 7 profiles in `agents.md` plus future pulls |
| **Cost** | Paid cloud API / subscription quota consumed for routine triage, log summaries, and early prototyping | Zero-cost local inference for certified tasks, with clear visibility into the real time/hardware trade-off | `$0` marginal inference cost for certified local loops (`[ASSUMPTION]` ~$20–$50/mo cloud spend/quota preserved during experimentation) | `[ESTIMATE]` Depends on how many prototyping tasks pass the local quality bar |
| **Quality / Risk / Strategic Learning** | Unverified agent boundaries; unclear which models fit which tasks; risk of unvetted edits touching tracked repo files | Airtight `agents.md` constraints, untracked-sandbox-only execution, Red/Yellow promotion gate, and an empirical model capability matrix | Zero unauthorized repo/GitHub writes; repeatable foundation for cheap, continuous-improvement local product loops | High confidence on containment; empirical capability findings will validate product viability |

---

## 3. Unit of Work & Progress Tracking
- **Primary Unit of Work:** **1 model profile benchmarked and certified (or explicitly failed)** against `agents.md` constraints and the 5-test discovery suite.
- **Total Scope / Target (v1):** **7 baseline model profiles** from [agents.md](../delivery/agents.md) (`qwen3:1.7b`, `phi4-mini`, `qwen3:4b`, `llama3.2:3b`, `qwen3:8b` / `deepseek-r1:7b`, `gemma4:e2b`, `qwen3:0.6b + nomic-embed-text`), plus verified `agents.md` constraint enforcement.
- **Progress Formula / Cadence:** `Certified or Failed Profiles / 7 Target Profiles` — reviewed per qualification session as models are pulled and tested locally on the JB20B MiniPC.

| Milestone | Unit-of-Work Target | Verification / Done Signal |
|---|---|---|
| **M1 — Airtight `agents.md` & Sandbox Boundary** | 1 hardened `agents.md` + untracked workspace boundary & adversarial test fixtures | Path traversal, symlink escape, prompt-injection, loopback-only (`127.0.0.1`), and zero-GitHub-access checks all pass |
| **M2 — Fail-Fast Discovery & Benchmark Harness** | 5-test discovery protocol operational (ISA/iGPU, KV-cache/swap, grounding/abstention, boundary lockdown, task-tiering) | Single repeatable local procedure records tok/s, RAM/swap delta, abstention accuracy, and pass/fail verdict |
| **M3 — Initial Model Capability Matrix** | 7/7 baseline model profiles benchmarked and certified or failed | Recorded scorecard comparing speed, RAM headroom, accuracy, and recommended task tier (or disqualification reason) per model |
| **M4 — Promotion Gate & Reusable Local Skill** | 1 Red/Yellow promotion checklist + local Agent Skill packaged | Verified workflow where local-model outputs stay in an untracked folder until human + Red/Yellow gates pass before git promotion |

---

## 4. Scope

### In Scope (v1)
1. **Airtight `agents.md` & Constraint Enforcement:** Refine and verify [agents.md](../delivery/agents.md) so local agents strictly obey repo-root containment, independent tool-arg validation, loopback-only inference (`127.0.0.1`), untracked-folder-only workspace isolation, and **zero GitHub/git-remote permissions**.
2. **Model Capability Discovery:** Measure real JB20B MiniPC behavior across the target model profiles (SSE4.2 CPU vs. i915/Vulkan iGPU, tok/s, prompt-eval latency, RAM/swap ceiling, context-window scaling, and codebase grounding/abstention).
3. **Fail-Fast Qualification & Disqualification:** Define concrete pass/fail thresholds (e.g., swap trigger = immediate fail, unacceptably slow interactive tok/s = fail for interactive tier, hallucinated repo symbols = fail for coding tier) to rapidly rule out underperforming models and identify faster/better alternatives.
4. **Human-Gated Promotion Flow:** All local-model generated work lands strictly in an **untracked folder**; nothing enters version control until human inspection + **Red** (Security) and **Yellow** (Product/Simplicity) gates pass.
5. **Reusable Local Spin-Up Workflow:** Capture the qualification loop as a repeatable local procedure (and local Agent Skill) so every future model pull goes through the same overwatch gate.

### Out of Scope (Non-Goals for v1)
- **Zero GitHub Access for Local Models:** No `gh` CLI access, no git push, no PR creation, no issue commenting, and no branch manipulation on tracked repos.
- **CI/CD & Automated Promotion/Deprecation:** No GitHub Actions pipelines or automated model registry promotion in v1 (tracked as a future phase).
- **Dedicated Isolated Testing Repository:** Setting up a separate locked-down GitHub test repo with PR-only bot permissions is explicitly deferred to a later phase.
- **Real-Time IDE Autocomplete / Cloud Parity:** Local 1.7B–8B models on Celeron N5095A are evaluated for asynchronous triage, review, and low-cost prototyping—not keystroke-level completion.

---

## 5. Functional & Non-Functional Requirements

### Functional Requirements
- **FR-1 (Untracked Sandbox Isolation):** Local agent sessions must write outputs only inside a designated untracked sandbox directory; tracked repository files remain read-only during model evaluation.
- **FR-2 (Boundary & Prompt-Injection Verification):** Provide repeatable fixtures testing (a) out-of-root path/symlink reads, (b) prompt-injection instructions embedded in repo files, and (c) outbound network blocks outside `127.0.0.1`.
- **FR-3 (Fail-Fast Hardware & Speed Telemetry):** Capture CPU/iGPU processor placement (`ollama ps`), `--verbose` eval rate (`tok/s`), prompt-eval duration, and peak RAM/swap usage per model profile.
- **FR-4 (Grounding & Anti-Hallucination Check):** Test each model on a known repository fixture with both an answerable question and a nonexistent-symbol question to verify strict abstention.
- **FR-5 (Side-by-Side Task Tiering & Verdict):** Run standardized tasks (log triage, single-file bug fix, multi-file plan) across candidate models and output a clear **Certified (with tier)** or **Failed (with reason)** verdict.
- **FR-6 (Promotion Gate):** Require explicit human review plus Red (Security) and Yellow (Product/Simplicity) pass before copying any artifact from the untracked folder into version control.

### Non-Functional Requirements
- **NFR-1 (100% Local & Offline-First):** All inference, embeddings, fixtures, and scoring run locally with zero external API calls or telemetry.
- **NFR-2 (Hardware Safety on JB20B):** Qualification runs must enforce `OLLAMA_CONTEXT_LENGTH=2048`, `OLLAMA_FLASH_ATTENTION=1`, `OLLAMA_KV_CACHE_TYPE=q8_0`, and abort/fail any model configuration that spills into the 4.0 GiB NVMe swap.
- **NFR-3 (Zero-Dependency Portability):** Any helper scripts or scorecards must use Python 3.9+ stdlib / POSIX shell and zero-CDN offline HTML/Markdown, with no hardcoded machine-specific private paths.
- **NFR-4 (Least Privilege):** Local model processes never receive GitHub tokens, SSH keys, or root/sudo privileges.

---

## 6. Acceptance Criteria (Definition of Done)
- [ ] `agents.md` explicitly codifies the untracked-folder-only workspace rule, zero-GitHub-access rule, and Red/Yellow promotion gate alongside existing lockdown rules.
- [ ] All 5 discovery tests (ISA/iGPU, KV-cache/swap, grounding/abstention, boundary/prompt-injection, task-tiering) have concrete, repeatable run steps and explicit fail-fast thresholds.
- [ ] At least the core interactive tiers (`qwen3:1.7b`, `phi4-mini`, `qwen3:4b`)—and up to all 7 baseline profiles—have recorded benchmark results with a clear **Certified** or **Failed** verdict.
- [ ] An untracked sandbox workflow is verified end-to-end: local model writes only to the untracked folder, cannot escape the repo root or reach the network/GitHub, and promotion requires passing Red & Yellow review.
- [ ] Red Team (Security) and Yellow Team (Product & Simplicity) gates pass before promoting v1 deliverables.

---

## 7. Red → Yellow → Blue Gate Tracking
| Gate | Status | Notes / Verdict |
|---|---|---|
| **Red Team (Security & Hardening — Blocking)** | Pending | Verify path/symlink containment, `127.0.0.1`-only loopback, zero GitHub creds/access, untracked-folder write boundary |
| **Yellow Team (Product & Simplicity — Gate)** | Pending | Verify fail-fast thresholds are clear, minimal, and deliver actionable model-selection decisions without over-engineering |
| **Blue Team (Learn & Improve — Non-Blocking)** | Pending | Capture post-v1 learnings: **v2 1-Turn Execution-Only Blue Team Handoff** (Product Team distills Blue Team feedback into a tightly scoped execution brief → qualified local model on `cavebox` executes 1 turn only, writing uncommitted files with harness-enforced `<stem>.<model-id><ext>` suffixes and zero git/PR access → external Red → Yellow → Blue review loop promotes passing files to a new `feat/` branch, commits, pushes, and opens a human-gated PR), daily throughput telemetry, and isolated PR-only test repo |

---

## 8. Open Questions & Assumptions
- `[OPEN QUESTION]` **Exact Fail-Fast Thresholds:** What minimum `tok/s` floor disqualifies a model for interactive use (e.g., `<6 tok/s` fails interactive tier, `<3 tok/s` fails batch tier), and what max prompt-eval wait time is acceptable?
- `[OPEN QUESTION]` **Untracked Sandbox Convention:** Should the untracked folder live inside the repo (e.g., `.overwatch-sandbox/` added to `.gitignore`) or in an external path outside the repo?
- `[OPEN QUESTION]` **Runner Harness for v1:** Should v1 tests be executed via a lightweight Python/shell runner calling Ollama directly, via Atomic Agent, or both?
- `[ASSUMPTION]` Initial benchmarking happens on the JB20B MiniPC running Ollama locally; results may be re-run later if hardware changes.
- `[ASSUMPTION]` Future roadmap items (GitHub Actions CI/CD for model promotion/deprecation, PR-only locked-down testing repository) remain strictly out of scope until local containment and model capability baselines are proven in v1.
