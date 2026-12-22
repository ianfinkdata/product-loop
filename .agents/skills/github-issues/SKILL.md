---
name: github-issues
description: Use when managing, creating, querying, or commenting on GitHub Issues via gh CLI — phrases like "check github issues", "view github issue", "create github issue", "list open issues", "close github issue", "comment on issue", "github issues", "gh issue", "transition open thread".
---

# GitHub Issues Manager & Transition Skill

This skill provides commands to list, view, create, comment on, and close GitHub Issues using the `gh` CLI while enforcing repository standards and transition guardrails.

---

## Guardrails & Boundaries

1. **No Net-New Backlog in Static Docs**: All new tasks, bugs, or feature discoveries MUST be created as GitHub Issues (`gh issue create`). Use the target repository explicitly (`--repo ianfinkdata/product-loop` here, or the relevant `<owner>/<repo>`).
2. **Comment Length**: All comments and closing rationales must be **strictly shorter than 6 sentences**, direct, and conversational.
3. **No Auth Token Leaks**: Never pass personal access tokens in CLI arguments or chat prompts. Always rely on existing ambient machine auth (`gh auth status`).

---

## Commands Reference

### 1. List Open Issues
```bash
gh issue list --repo ianfinkdata/product-loop --state open
```

### 2. View Issue Details
*(Uses `--json` fields to bypass GraphQL classic project deprecation warnings)*
```bash
gh issue view <issue-number> --repo ianfinkdata/product-loop \
  --json number,title,state,body,labels,comments,author,updatedAt,closedAt
```

### 3. Create New Issue
```bash
gh issue create \
  --repo ianfinkdata/product-loop \
  --title "<concise-title>" \
  --label "<category>,<priority>,<type>" \
  --body "<short-description-under-6-sentences>"
```
*Labels:*
- Match the target repository's active labels (check via `gh label list --repo <owner>/<repo>`).

### 4. Comment on an Issue (<6 sentences)
```bash
gh issue comment <issue-number> --repo ianfinkdata/product-loop \
  --body "<progress-comment-shorter-than-6-sentences>"
```

### 5. Close an Issue with Resolution (<6 sentences)
```bash
gh issue close <issue-number> --repo ianfinkdata/product-loop \
  --comment "<resolution-reason-shorter-than-6-sentences>"
```

---

## Managing Backlog & Discovery Records

When closing an issue or recording a milestone:
1. Update or close the GitHub Issue via `gh issue close <number> --repo <owner>/<repo> --comment "<resolution>"`.
2. Update the relevant product's `discovery/PRD_BRD.md` (and Red → Yellow → Blue gate table) when scope or gate status changes.
