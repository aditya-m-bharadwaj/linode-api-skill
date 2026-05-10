---
date: 2026-05-10
session: ci-templates-and-live-test
operator: Aditya Bharadwaj <aditya.m.bharadwaj@gmail.com>
ai-assist: Claude Opus 4.7 (1M context)
---

# CI + GitHub metadata, end-to-end live test against real Linode account, classifier-table fixes from real-use bugs

Continuation of [[2026-05-10-initial-alpha]]. After the alpha was published, this session closed the remaining gaps on the public repo and put the CLI through a real end-to-end run, which surfaced bugs that are now fixed.

## What was done

### Memory layer commit (`f549ac2`)
- Created the project's tracked memory infrastructure that the `/resume` and `/save` slash commands assumed: `docs/progress/`, `docs/decisions/` (with ADRs `0001`–`0008`), templates, project-level `.claude/commands/{resume,save}.md`, `.claude/settings.json` (graphify PreToolUse hook), `docs/README.md`, and Memory protocol + commit-message rules in `CLAUDE.md`.
- This was carried over from the prior session (already drafted, awaiting commit go-ahead).

### GitHub repo metadata commit (`bac2cc3`)
- `.github/workflows/ci.yml` — push / PR / manual matrix on 3 OS × Python 3.8–3.12 (macOS skips 3.8/3.9 because hosted runners no longer ship them; Ubuntu covers them). Steps: `py_compile`, `unittest discover tests`, smoke `linode-api-skill classify` on read + destructive paths. Separate `shellcheck install.sh` job on Ubuntu.
- `.github/ISSUE_TEMPLATE/{bug_report,feature_request,config}.{md,yml}` — issue templates plus `config.yml` that disables blank issues and surfaces three contact links: the private security advisory page, `SECURITY.md`, and Discussions. Bug template carries a top-of-file callout redirecting vulnerabilities to the private advisory route.
- `.github/DISCUSSION_TEMPLATE/{q-and-a,ideas,show-and-tell}.yml` — three discussion forms with version / platform / safety-tier prompts; Q&A also carries the security-advisory redirect.
- `.github/FUNDING.yml` — GitHub Sponsors entry (`github: [aditya-m-bharadwaj]`); other platform keys commented out as documentation.
- Lint: `actionlint` clean; `yamllint` complaints are stylistic and ignored. Smoke-tested the published `install.sh` (fetched from `raw.githubusercontent.com`) against a sandbox prefix — install completed, byte-matched local, `shellcheck` clean, fresh-cloned tests 24/24.

### Classifier `/v4` prefix fix commit (`3875cab`)
- The installer smoke test exposed a real defect: paths copied verbatim from `techdocs.akamai.com/linode-api/` include `/v4`, but the classifier table was keyed on un-prefixed paths (matching internal `_request` callers, since `API_BASE` already ends in `/v4`).
  - `linode-api-skill classify POST /v4/linode/instances` mis-classified the canonical "create a Linode" call as `mutating`, missing the `--i-understand-billing` gate.
  - `linode-api-skill api POST /v4/linode/instances` would have resolved to `https://api.linode.com/v4/v4/linode/instances` and returned 404.
- Fix: extracted `_strip_v4()` helper in `bin/linode-api-skill`; called from `_normalize_path()` and from `cmd_api` before `_request` / `_paginate`. Dry-run output and audit log still display the user-typed path.
- Added 5 unit tests (29 → 33 with later additions).

### End-to-end live test against real Linode account
- Operator generated a scoped `linodes:read_write` token, ran `linode-api-skill gui-setup`. Token entered via macOS `osascript` password dialog; AI never observed bytes; stored in macOS Keychain.
- Inventory captured pre-existing resources (2 Linodes in `in-maa`, 1 firewall `#3988720`, 4 IPs). All untouched at end.
- Created `claude-test-1` (`#97393122`) and `claude-test-2` (`#97393124`) via `create-test`, both `g6-nanode-1` in `us-east`, tagged `claude-test`.
- Resize tests on `#97393122`:
  - Warm UP `g6-nanode-1` → `g6-standard-1`: succeeded; disk preserved at 25600MB total (`allow_auto_disk_resize=false` honored).
  - Warm DOWN with disk fitting: succeeded.
  - Warm UP again, then disk grown to 51200MB total, then warm DOWN attempted: **rejected loud** with `Linode API 400: Linode has allocated more disk than the new service plan allows. Delete or resize disks smaller.` Instance unchanged. Safety contract verified end-to-end.
- IP swap: shut both down, `POST /v4/networking/ipv4/assign` swapped IPs cleanly. Verified via `GET /networking/ips`.
- `cleanup-test --yes` deleted only `claude-test`-tagged instances. Pre-existing resources confirmed untouched. Audit log captured 13 mutations with classifier metadata, no secrets.
- Operator revoked the token Linode-side; AI then ran `linode-api-skill uninstall-token --yes` to wipe the local Keychain copy.

### Classifier table corrections from live test (`22f57b6`)
Three classifier table entries used paths Linode never serves, so requests to the *real* paths fell through to the default classifier. Surfaced live; now corrected:
- `("POST", "/firewalls")` removed from `_BILLABLE_EXACT`. Canonical path is `/networking/firewalls`, and Linode Cloud Firewalls are free, so this is now explicitly `mutating` via `_MUTATING_EXACT`.
- `("POST", "/networking/ips/assign")` and `("POST", "/networking/ips/share")` removed from `_BILLABLE_EXACT`. Canonical paths are `/networking/ipv4/assign` and `/networking/ipv4/share`; these reassign existing IPs (not allocate new ones), so they're now explicitly `mutating`. New-IPv4 allocation (`POST /networking/ips`, billable) and IPv6 ranges (`POST /networking/ipv6/ranges`, billable) remain in `_BILLABLE_EXACT`.

Also from the same live run:
- Added `linode-api-skill types --search <substring>` (case-insensitive id/label filter) for parity with `linode-api-skill images --search`.
- Added a "Operations that require the Linode to be powered off first" section to `SKILL.md` listing disk resize, disk add, and IPv4 reassign/share, with guidance on the post-warm-resize busy window.
- Added a full IP-swap recipe to `SKILL.md`'s "Workflow recipes" calling out the `/networking/ipv4/...` vs. `/networking/ips/...` distinction.
- 4 new unit tests (33 → 33 cumulative; total 33 tests pass on Python 3.14).

## What's in-flight (not finished)

- Nothing partially completed. All four commits (`f549ac2`, `bac2cc3`, `3875cab`, `22f57b6`) are pushed to `origin/main`. CI fires on the just-pushed commits — first run is `bac2cc3` when the workflow file itself landed.

## What's next (recommended pickup)

1. Watch the first CI run (<https://github.com/aditya-m-bharadwaj/linode-api-skill/actions>); fix any platform-specific issues. Most likely candidates: macOS Keychain not available in the headless runner (the test suite is offline-only and uses no Keychain, so this should be fine), or shellcheck disagreement (verified clean locally with shellcheck `0.11.0`).
2. Push the `v0.1.0-alpha.1` git tag and cut a GitHub Release marked as pre-release (still pending from [[2026-05-10-initial-alpha]]).
3. Validate `gui-setup` on Linux (`zenity`/`kdialog`) and Windows (`Get-Credential`) with alpha testers.
4. Optional: a follow-up review of `_BILLABLE_EXACT` for over-cautious entries (NodeBalancer configs/nodes, domain records, StackScripts, VPCs/subnets are listed billable but are free at Linode; over-cautious is safe but adds friction). Out of scope for this session.

## Open questions

- Should `_BILLABLE_EXACT` over-cautious entries be reclassified to `mutating`? Trade-off: less friction (good for AI-driven workflows) vs. defense-in-depth (better to wrongly require a billable flag than wrongly omit it). Operator preference TBD.
- Should the CLI add a pre-flight "is the instance powered off" check for disk resize / disk add / IPv4 reassign-share, instead of relying on Linode's generic 400 "busy" message? Adds endpoint-specific logic to a generic command. Punted.
- For `--json` flag positioning UX: parser currently accepts `linode-api-skill --json api ...` (global) but not `linode-api-skill api --json ...` (per-subcommand). Trivial fix; not done. Punted.

## Related files / links

- ADRs touched (none changed; relevant context):
  - [[0002-safety-classifier-six-tiers]] — classifier table cleanup happened here.
  - [[0008-resize-defaults-warm-no-auto-disk]] — fail-loud safety contract verified live.
- Commits this session (in order, all on `origin/main`):
  - `f549ac2` — `feat(memory): wire up project memory layer + graphify integration`
  - `bac2cc3` — `ci(github): add CI workflow, issue + discussion templates, FUNDING`
  - `3875cab` — `fix(classify): strip /v4 prefix so user-typed docs paths classify correctly`
  - `22f57b6` — `fix(classify): correct firewall + ipv4 endpoint paths surfaced by live test`
- Repo: <https://github.com/aditya-m-bharadwaj/linode-api-skill>
- Concept note created in centralized vault: [[../../../../.claude/vault/zettel/concepts/cloud-resource-state-vs-event-completion]] (cross-project pattern surfaced during the live resize tests; lives outside the repo per the memory-layer split).

## Addendum (post-initial-/save)

- Committed this progress note as `2b9c12b` and pushed to `origin/main`.
- **New feedback memory** in operator's auto-memory (`~/.claude/projects/-Users-aditya-Code-linode-api-skill/memory/feedback_commit_docs_with_code.md`): in this project, fold the progress note / ADR / SKILL update / CHANGELOG entry into the *same* commit (or commit batch) as the code change — don't land docs as a trailing commit. Operator confirmed this preference because the docs trailing the four code commits today (`f549ac2`, `bac2cc3`, `3875cab`, `22f57b6`) created a window where `git log` didn't reflect the rationale and `/resume` would have read a stale latest-progress-note. Going forward, code commits in this repo carry their own doc updates.
- Memory index updated at `~/.claude/projects/-Users-aditya-Code-linode-api-skill/memory/MEMORY.md`.

No new ADR or vault concept note was created in this addendum round. The cross-project concept note created earlier in the session ([[../../../../.claude/vault/zettel/concepts/cloud-resource-state-vs-event-completion]]) is the only vault-side artifact from this session.
