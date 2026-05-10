---
id: 0005
title: Commit-trailer convention — Prompted-By + Co-Authored-By
status: accepted
date: 2026-05-10
deciders: Aditya Bharadwaj <aditya.m.bharadwaj@gmail.com>
ai-assist: Claude Opus 4.7 (1M context)
---

# 0005 — Commit-trailer convention: `Prompted-By` + `Co-Authored-By`

## Context

This project is AI-authored: the human operator specifies requirements and reviews; the model writes the code. Standard `Co-Authored-By:` semantics ("we co-wrote this") don't quite fit either party — neither one alone, both combined.

We want commit messages that honestly reflect this division of labor and that show up correctly in GitHub's contribution graph.

## Decision

For any commit whose substantive content was produced through AI prompting, the commit message ends with two trailer lines:

```
Prompted-By: <human name> <human email>
Co-Authored-By: <model name and version> <noreply email>
```

- **`Prompted-By:`** — the human who directed the work. Not a GitHub-recognized trailer for graphing, but accurately reflects the role.
- **`Co-Authored-By:`** — the model that wrote the code. GitHub recognizes this trailer and graphs it on the linked email.
- If the operator's git-config email differs from the GitHub-recognized email, add a second `Co-Authored-By:` for the operator with their GitHub-linked address. (Operators whose git-config already matches their GitHub email don't need this.)
- Don't add the trailers to commits the AI didn't materially shape (hand-typed fixes). Conversely, do add them on small AI-produced commits — honest provenance both directions.

The convention is documented in `CONTRIBUTING.md` (with worked examples) and made binding for AI agents via `CLAUDE.md`. Future AI sessions also have it as a feedback memory at `~/.claude/projects/.../memory/feedback_ai_assisted_commit_attribution.md` so it persists across sessions on this repo.

## Consequences

- **Positive**: provenance is machine-readable. `git log --format='%(trailers)'` reveals AI involvement at the commit level.
- **Positive**: GitHub's contribution graph still credits the human (commit author = the operator who runs `git commit`); the additional `Co-Authored-By: Claude` line surfaces the model in PR UI.
- **Positive**: avoids the "all the work secretly came from an LLM" anti-pattern — and the opposite anti-pattern of always-credit-the-AI flattery.
- **Negative**: `Prompted-By` is not a standard trailer; some tooling won't know what to do with it. We accept that — its purpose is human readability, not machine integration.
- **Negative**: requires discipline. Drive-by hand fixes shouldn't carry the trailers; AI-shaped commits should. The line is judgment.

## Alternatives considered

- **Use only `Co-Authored-By: Claude`.** Rejected — doesn't capture the human's directing role; might confuse readers who think the human typed the diff.
- **Use only `Prompted-By: Aditya`.** Rejected — loses GitHub graph credit for the model, and arguably misrepresents Claude's role (which was authoring, not co-authoring).
- **Custom trailer like `AI-Tool: Claude`.** Rejected — non-discoverable; nobody will recognize it.
- **No trailers at all.** Rejected — provenance matters, especially in an AI-authored project that we want others to feel safe contributing to.

## Notes

The convention applies project-wide. Examples and the full format spec live in `CONTRIBUTING.md` § "Commit message format". The first commit (`a51ae9b`) follows it.
