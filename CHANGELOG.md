# Changelog

All notable changes are documented here. Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project adheres to [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html). Pre-1.0 releases (alpha / beta / rc) may include breaking changes between iterations; the public API is considered stable starting at `1.0.0`.

## [Unreleased]

### Fixed

- **Classifier and `api` gateway now accept paths with the documented `/v4` prefix.** The classifier table is keyed on un-prefixed paths (matching the internal `_request` callers, which rely on `API_BASE` already ending in `/v4`). Before this fix, a user (or AI) who typed a path copied verbatim from `techdocs.akamai.com/linode-api/` — e.g. `linode-api-skill classify POST /v4/linode/instances` or `linode-api-skill api POST /v4/linode/instances` — would (a) see the call mis-classified as plain `mutating` instead of `billable`, and (b) for the `api` gateway, get a 404 because the URL would resolve to `https://api.linode.com/v4/v4/...`. Both surfaces now strip the `/v4` prefix at the boundary via a shared `_strip_v4` helper. Internal named commands were unaffected because they pass un-prefixed paths. Caught by an installer smoke test.
- **Classifier table — wrong endpoint paths.** Three entries used paths Linode never serves, so requests to the *real* paths fell through to the default classifier and missed their intended classification. Surfaced during live end-to-end testing. Now corrected:
  - `("POST", "/firewalls")` removed from `_BILLABLE_EXACT`. The canonical path is `/networking/firewalls`, and Linode Cloud Firewalls are free, so this is now explicitly `mutating` via `_MUTATING_EXACT`.
  - `("POST", "/networking/ips/assign")` and `("POST", "/networking/ips/share")` removed from `_BILLABLE_EXACT`. The canonical paths are `/networking/ipv4/assign` and `/networking/ipv4/share`, and these reassign existing IPs rather than allocating new ones, so they are now explicitly `mutating`. Allocating a *new* extra IPv4 (`POST /networking/ips`, billable) and IPv6 range (`POST /networking/ipv6/ranges`, billable) remain in the billable table.

### Added

- **`linode-api-skill types --search <substring>`** — case-insensitive filter on plan id/label, mirroring `linode-api-skill images --search`. Inconsistency surfaced during live testing.

### Skill

- **`SKILL.md` — new "Operations that require the Linode to be powered off first" section** listing disk resize, disk add, and IPv4 reassignment/share. Includes guidance on the post-warm-resize busy window and how to poll `/account/events` instead of retrying tightly.
- **`SKILL.md` — new IP swap recipe** under "Workflow recipes". Walks through shutdown → capture IPs → dry-run assign → execute → verify, and flags the `/networking/ipv4/...` vs. `/networking/ips/...` path distinction explicitly.

### Added — GitHub repo metadata

- **`.github/workflows/ci.yml`** — CI matrix on push / PR / manual dispatch:
  - 3 OS (`ubuntu-latest`, `macos-latest`, `windows-latest`) × Python 3.8–3.12 (macOS skips 3.8/3.9 because hosted runner images no longer ship them reliably; the project still supports those versions and Ubuntu covers them).
  - Steps: byte-compile `bin/linode-api-skill`, run `python -m unittest discover tests`, smoke `linode-api-skill classify` on a read-tier and a destructive-tier path.
  - Separate `shellcheck install.sh` job on Ubuntu (shellcheck ships in the runner image).
- **`.github/ISSUE_TEMPLATE/`** — `bug_report.md`, `feature_request.md`, and `config.yml` (disables blank issues; surfaces contact links to the private security advisory page, `SECURITY.md`, and Discussions).
- **`.github/DISCUSSION_TEMPLATE/`** — Q&A, Ideas, and Show & tell forms with version / platform fields and a redacted-tokens reminder.
- **`.github/FUNDING.yml`** — GitHub Sponsors (`github: [aditya-m-bharadwaj]`); other funding-platform keys commented out as documentation.

### Added — project memory layer

- **`docs/`** is now the project's in-repo *tracked* memory layer:
  - `docs/progress/` — session-by-session progress notes (one file per session).
  - `docs/decisions/` — ADR-style decision records, numbered monotonically.
  - Templates (`docs/progress/TEMPLATE.md`, `docs/decisions/TEMPLATE.md`) for new entries.
- Initial seed content:
  - Progress note `2026-05-10-initial-alpha.md` capturing the alpha-shipping session.
  - ADRs `0001`–`0008` covering: stdlib-only Python, the six-tier safety classifier, cross-platform token storage, AI-safe token entry via GUI dialog, the Prompted-By + Co-Authored-By trailer convention, the single-file CLI choice, SemVer with `-alpha.N`, and the warm + auto-disk-resize-OFF resize defaults.

### Added — graphify integration

- **Live code graph** at `graphify-out/` (in repo root, gitignored). Built with `graphify update .` (pure AST, no LLM cost). First pass: 219 nodes, 200 edges, 21 communities.
- **Post-commit + post-checkout git hooks** that auto-rebuild the graph, installed by `graphify hook install`.
- **PreToolUse Claude hook** at `.claude/settings.json` that reminds the AI to consult `graphify-out/GRAPH_REPORT.md` before reaching for `grep`/`find`. Installed by `graphify claude install`.
- **`## graphify` section** appended to `CLAUDE.md` documenting how to query the graph (`graphify query`, `graphify path`, `graphify explain`).

### Added — centralized Obsidian vault integration

- The operator's centralized vault at `~/.claude/vault/` now hosts (per-operator, not tracked):
  - `~/.claude/vault/graphify/linode-api-skill/` — copy of the latest graphify snapshot, accessible via the operator's Obsidian + MCP workflow.
  - `~/.claude/vault/zettel/concepts/` — cross-project concept notes (operator-side, outlive any one project).
- ADRs and progress notes still live **only** in `docs/` — they are not mirrored to the centralized vault.
- Obsidian + MCP setup instructions in `docs/README.md` (open `~/.claude/vault/` as your single cross-project workspace; install the `iansinnott/obsidian-claude-code-mcp` plugin; wire the MCP server in `~/.claude/settings.json`).

### Added — project-level slash commands

- **`.claude/commands/resume.md`** — project-specific `/resume` that knows about this project's `docs/progress/`, `graphify-out/GRAPH_REPORT.md`, and `docs/decisions/` layout. Overrides the user-level command for this project; ships with the repo.
- **`.claude/commands/save.md`** — project-specific `/save` that writes to `docs/progress/`, optionally creates an ADR for material decisions, and routes reusable concept notes to the centralized vault rather than `docs/`.

### Added — Memory protocol section in `CLAUDE.md`

- Binding for any AI agent working in this repo. Defines what `/resume` reads, what `/save` writes, and the split between in-repo `docs/` (canonical, tracked), in-repo `graphify-out/` (live, auto-regenerated, gitignored), and the centralized vault at `~/.claude/vault/` (operator-side, cross-project).
- Note: the earlier "do not mirror to common vault" rule has been **softened**, not removed. ADRs and progress notes still stay project-local; graphify snapshots and concept notes legitimately live in the centralized vault.

### Added — supporting changes

- `docs/README.md` — human-facing index of the memory layer; explains the `docs/` ↔ `graphify-out/` ↔ `~/.claude/vault/` split and gives the Obsidian/MCP setup recipe.
- `.gitignore` entries: `*.code-workspace`, `docs/.obsidian/` (per-operator vault config), `graphify-out/` (graphify intermediates).
- README "Repository layout" + "Project memory" sections explaining the structure to first-time readers.

## [0.1.0-alpha.1] — 2026-05-10 — initial public alpha

First public alpha. Cross-platform CLI for the entire [Linode API](https://techdocs.akamai.com/linode-api/), plus a [Claude](https://claude.com/claude-code) skill that drives it under explicit AI-safety constraints. The token never enters AI context; every mutation passes through a six-tier safety classifier; every mutation is recorded in a local audit log.

### CLI

- **Single-file Python, stdlib only.** `bin/linode-api-skill`, ~1300 lines, runs on Python 3.8+.
- **Named commands** for the common cases: `whoami`, `list`, `status`, `types`, `regions`, `images`, `resize`, `boot`, `shutdown`, `reboot`, `wait`, `create-test`, `delete`, `cleanup-test`, `audit-log`, `classify`.
- **Generic `api` gateway** — `linode-api-skill api <METHOD> <path> [flags]` — covers every endpoint under `/v4` not addressed by a named command. Supports `--query`, `--filter` (Linode `X-Filter` header), `--data`, `--body @file`, `--paginate`, and `--dry-run`.
- **Resize defaults**: warm migration + `allow_auto_disk_resize=false`. Down-sizes fail loud rather than silently shrink disks. `--cold` and `--auto-disk-resize` are opt-in.
- **`create-test`** auto-tags `claude-test` and saves a generated 32-char root password to `~/.linode-api-skill/secrets/<id>.txt` (mode `0600`). `cleanup-test` only operates on instances carrying that tag.
- **`delete`** requires `--confirm-label <exact-label>` matching the instance's current label.

### Safety classifier

- **Six tiers**: `read`, `mutating`, `destructive`, `billable`, `financial`, `privilege`. Each tier requires explicit operator-supplied flags before the CLI will send the request.
- **Required-flag matrix**: `read` → none; `mutating` → `--yes`; `destructive` → `--yes --confirm-id <last-path-segment>`; `billable` → `--yes --i-understand-billing`; `financial` → `--yes --allow-financial`; `privilege` → `--yes --allow-privilege`.
- **Default fallback** for unlisted endpoints is the *strictest applicable*: GET → read; DELETE → destructive; anything else → mutating. Unlisted endpoints are never silently treated as `read`.
- **`linode-api-skill classify <METHOD> <path>`** prints how any path is gated (without sending the request).

### Token storage (cross-platform)

- **macOS**: Keychain via `security` (service `linode-api-skill`).
- **Linux**: Secret Service via `secret-tool` (libsecret) when present; falls through to file storage otherwise.
- **Windows / fallback**: file at `~/.linode-api-skill/token`, mode `0600` (Unix) or `icacls`-locked-down ACL (Windows).
- **Refuses** to read the file fallback if its POSIX mode is broader than `0600`.
- **Verification before storage**: `setup` and `gui-setup` validate the new token by calling `/profile` *before* writing it to the keystore. A bad token never replaces a working one.
- **`--file`** flag forces file storage and evicts any pre-existing keychain copy so the file is the single source of truth.

### AI-safe token entry

- **`linode-api-skill setup`** — terminal-based, hidden `getpass` prompt. Requires a TTY; AI agents cannot run this.
- **`linode-api-skill gui-setup`** — pops a native OS password dialog (osascript on macOS, zenity / kdialog on Linux, PowerShell `Get-Credential` on Windows). The dialog is rendered by the desktop's WindowServer / compositor, completely out-of-band from any pipe an AI agent can read. The user's keystrokes go to the dialog process; that process returns the token via its own stdout, which is captured into the `linode-api-skill` Python process's memory and never re-printed. **AI-runnable** for both add and rotate flows. Falls through to a clear error when no display is available (SSH session, headless server, etc.).
- **`linode-api-skill rotate-token`** — alias for `setup`, more discoverable for rotation.
- **`linode-api-skill uninstall-token --yes`** — wipes the local copy from every backend the platform supports. AI-runnable (no secret involved).
- **`linode-api-skill whoami`** — verifies auth; prints username/uid only.

### Audit trail

- Append-only JSON log at `~/.linode-api-skill/audit.log` (mode `0600`). One line per mutation: timestamp, user, action, target, parameter metadata (labels, types, regions, body *keys* for generic `api` calls — never the token, never request body values, never generated root passwords).

### AI safeguards (Claude skill + harness deny rules)

- **`.claude/skills/linode-api-skill/SKILL.md`** — full safety matrix, per-resource confirmation playbooks, and a "Token management" section that lets Claude direct add/rotate/remove workflows without seeing, typing, or storing the token.
- **`docs/settings.local.json.template`** — copy to `.claude/settings.local.json` to mechanically deny the AI from running `security`, `secret-tool`, `cmdkey`, `printenv LINODE_TOKEN`, `curl https://api.linode.com/...`, and reads of `~/.linode-api-skill/secrets/` or `~/.linode-api-skill/token`. AI-safe commands (`whoami`, `gui-setup`, `uninstall-token --yes`, the read-only listings, `classify`, all `--dry-run` invocations) are pre-allowed so the user isn't prompt-spammed.

### Path / argument hardening

- `_validate_path` rejects malformed paths (`PATH_RE`) and explicit `..` / `.` traversal segments. URL-encoded `%`-sequences are rejected at the regex level so the classifier's normalized view matches the URL the server sees.
- `--header`-style overrides cannot replace the `Authorization` header (filtered case-insensitively in `_request`).
- `--body @file` refuses paths that resolve inside `~/.linode-api-skill/`, so a misuse can't ship the token or a generated root password as a request body.
- Mutually exclusive `--data` / `--body`. Method whitelist (`GET`/`POST`/`PUT`/`DELETE`/`PATCH`).

### Install scripts

- **`install.sh`** (POSIX) and **`install.ps1`** (Windows): verify Python 3.8+, place a `linode-api-skill` symlink (Unix) or `.cmd` shim (Windows) on `PATH`, optionally install the Claude skill, optionally run `linode-api-skill setup` immediately. Token never enters the install script's variables, argv, or environment.
- Under `curl … | sh`, the Unix installer re-attaches stdin to `/dev/tty` so the hidden `getpass` prompt still works when invoked through a pipe.
- One-liner bootstraps documented in the README, pointing at <https://github.com/aditya-m-bharadwaj/linode-api-skill>.

### Documentation

- **README.md** — install, token management, classifier reference, common workflows, file map, uninstall.
- **AUTHORS.md** — AI-authorship attribution (Claude Opus 4.7) and a disclaimer specific to single-session AI-generated code; recommends auditing `bin/linode-api-skill` and using `--dry-run` before trusting mutations.
- **SECURITY.md** — threat model (defended vs. not-defended), hardening recommendations, vulnerability reporting.
- **CONTRIBUTING.md** — stdlib-only rule, classifier-extension procedure, test pattern guidance.
- **CLAUDE.md** — project-level hard rules for any AI agent working in the repo.

### Known limitations (alpha)

- The classifier table is hand-curated against the Linode API docs as of the date in this entry. Endpoints added later will fall through to method-based defaults (DELETE → destructive, other writes → mutating, GET → read), which is safe but possibly stricter than necessary. PRs to extend the table are welcome.
- 24 offline unit tests cover the classifier and path validation, but there is no integration test suite hitting the real Linode API. Single-session AI-generated code; a pre-1.0 audit by humans is recommended before you trust this with a production Linode account. See `AUTHORS.md`.
- macOS Keychain `security` CLI requires the token in argv during `add-generic-password`. Same-user `ps` can observe it for the lifetime of one subprocess call. Same-user attackers already have keychain access; this is documented as not-defended in `SECURITY.md`.
- `gui-setup` was developed and smoke-tested on macOS only; the Linux (`zenity`/`kdialog`) and Windows (`Get-Credential`) code paths fall through to a clear error when no dialog tool is available, but the live dialog flow needs validation by Linux/Windows users in the alpha period.
