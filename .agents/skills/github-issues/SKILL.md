---
name: github-issues
description: Use when managing, creating, querying, or commenting on GitHub Issues via gh CLI — phrases like "check github issues", "view github issue", "create github issue", "list open issues", "close github issue", "comment on issue", "github issues", "gh issue", "transition open thread".
---

# GitHub Issues Manager & Transition Skill

This skill provides commands to list, view, create, comment on, and close GitHub Issues using the `gh` CLI while enforcing repository standards and transition guardrails.

---

## Guardrails & Boundaries

1. **No Net-New Backlog in `docs/index.html`**: All new tasks, bugs, or feature discoveries MUST be created as GitHub Issues (`gh issue create`). Never add new items to `docs/index.html` `<ul class="threads">`.
2. **Comment Length**: All comments and closing rationales must be **strictly shorter than 6 sentences**, direct, and conversational.
3. **No Auth Token Leaks**: Never pass personal access tokens in CLI arguments or chat prompts. Always rely on existing ambient machine auth (`gh auth status`).

---

## Commands Reference

### 1. List Open Issues
```bash
gh issue list --repo ianfinkdata/ubuntu2604 --state open
```

### 2. View Issue Details
*(Uses `--json` fields to bypass GraphQL classic project deprecation warnings)*
```bash
gh issue view <issue-number> --repo ianfinkdata/ubuntu2604 \
  --json number,title,state,body,labels,comments,author,updatedAt,closedAt
```

### 3. Create New Issue
```bash
gh issue create \
  --repo ianfinkdata/ubuntu2604 \
  --title "<concise-title>" \
  --label "<category>,<priority>,<type>" \
  --body "<short-description-under-6-sentences>"
```
*Labels:*
- **Priority**: `p0`, `p1`, `p2`, `p3`
- **Category**: `launch`, `remote-access`, `repo-memory`, `desktop-ux`, `software`, `infra`, `bootstrap`, `misc`, `sqrl`
- **Type**: `bug`, `enhancement`, `task`

### 4. Comment on an Issue (<6 sentences)
```bash
gh issue comment <issue-number> --repo ianfinkdata/ubuntu2604 \
  --body "<progress-comment-shorter-than-6-sentences>"
```

### 5. Close an Issue with Resolution (<6 sentences)
```bash
gh issue close <issue-number> --repo ianfinkdata/ubuntu2604 \
  --comment "<resolution-reason-shorter-than-6-sentences>"
```

---

## Managing Backlog & Workspace Memory

When closing an issue or recording a milestone:
1. Update or close the GitHub Issue via `gh issue close <number> --comment "<resolution>"`.
2. For durable architectural milestones or carryover tasks, update `memory.md`.
3. To snapshot historical memory blocks, run `scripts/archive_pipeline.py`.
