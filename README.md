# Linode-API Skill

> **Status: v0.1.0-alpha.1 — initial public alpha.** Expect rough edges and breaking changes before v1.0. Audit `bin/linode-api-skill` and use `--dry-run` before pointing this at a production Linode account. See [AUTHORS.md](AUTHORS.md) and [SECURITY.md](SECURITY.md).

A safe, cross-platform CLI (`linode-api-skill`) for the entire [Linode API](https://techdocs.akamai.com/linode-api/) plus a matching [Claude](https://claude.com/claude-code) skill that drives it.

The design goal is **secrets stay out of AI context** and **mutations require explicit, classified consent**. An AI agent can use this tool to do real work on your Linode account without ever touching your token, accidentally spending money, or deleting the wrong instance.

> **AI-authored.** This tool was designed, written, and documented by **Claude** (Anthropic, Claude Opus 4.7) under direction from a human operator. See [AUTHORS.md](AUTHORS.md) for the full attribution and an AI-disclaimer you should read before trusting this with a production Linode account.

## Highlights

- **Stdlib-only Python.** Zero pip dependencies. Runs on macOS, Linux, and Windows with Python 3.8+.
- **OS-native token storage.** macOS Keychain → Linux Secret Service (libsecret) → file fallback at `~/.linode-api-skill/token` (mode `0600`).
- **Full API coverage.** Named ergonomic commands for the common cases (resize, boot, shutdown, create test instance, delete, cleanup) and a generic `api` gateway that can call anything else under `/v4`.
- **Safety classifier with six tiers.** `read`, `mutating`, `destructive`, `billable`, `financial`, `privilege`. Each tier requires explicit operator-supplied flags before the CLI will send the request.
- **Audit log.** Every mutation appends one JSON line to `~/.linode-api-skill/audit.log`.
- **AI safeguards.** Bundled Claude skill at [.claude/skills/linode-api-skill/SKILL.md](.claude/skills/linode-api-skill/SKILL.md), and a harness deny-list template at [docs/settings.local.json.template](docs/settings.local.json.template) so the AI is mechanically prevented from reading the token, calling the API directly, or running mutations without confirmation.
- **MIT licensed.** Use it however you want.

## Install

### One-liner (Unix; replace the URL once you've published the repo)

```sh
curl -fsSL https://raw.githubusercontent.com/aditya-m-bharadwaj/linode-api-skill/main/install.sh | sh
```

### One-liner (Windows PowerShell)

```powershell
iwr -useb https://raw.githubusercontent.com/aditya-m-bharadwaj/linode-api-skill/main/install.ps1 | iex
```

### From a local checkout

```sh
git clone <repo-url> linode-api-skill
cd linode-api-skill
./install.sh                  # macOS / Linux
# or, on Windows:
.\install.ps1
```

The installer will:
1. Verify Python 3.8+,
2. Place a `linode-api-skill` symlink (Unix) or `.cmd` shim (Windows) into `~/.local/bin`,
3. **Prompt** to install the Claude skill into `~/.claude/skills/linode-api-skill/SKILL.md` (skipped if you decline or are running non-interactively without `INSTALL_SKILL=1`).
4. **Prompt** to run `linode-api-skill setup` so you can paste your token immediately. Under `curl … | sh` the installer re-attaches stdin to `/dev/tty` so the hidden prompt still works.

If `~/.local/bin` isn't on your `PATH`, the installer prints exactly what to add to your shell rc.

### Then, once installed

The installer offers to run `linode-api-skill setup` at the end. Say yes and paste your token — input is hidden, and the token goes straight into the OS keystore (not into shell history, not into a file the AI can read). If you said no, you can run it yourself anytime:

```sh
linode-api-skill setup              # paste your token; stored in OS keystore
linode-api-skill whoami             # verify auth
```

Generate a token with the minimum scopes you need at <https://cloud.linode.com/profile/tokens>. For most read + power-state work, `linodes:read_write` is enough.

> The `setup` command requires a TTY — an AI agent **cannot** run it for you, by design. Token entry must happen in your terminal, with you typing into a hidden prompt.

## Token management

Two paths, same backing store. Pick whichever fits the moment.

| What you want | Command | Where you type the token | AI-runnable? |
| --- | --- | --- | --- |
| **Add** a token (first time) | `linode-api-skill gui-setup` | Native desktop password dialog | **Yes** |
| **Add** a token (first time) | `linode-api-skill setup` | Hidden terminal prompt | No — needs TTY |
| **Rotate / change** the token | `linode-api-skill gui-setup` | Native desktop password dialog | **Yes** |
| **Rotate / change** the token | `linode-api-skill setup` (alias `rotate-token`) | Hidden terminal prompt | No — needs TTY |
| **Remove** the token | `linode-api-skill uninstall-token --yes` | n/a (no secret involved) | **Yes** |
| **Verify** auth (no token printed) | `linode-api-skill whoami` | n/a | **Yes** |

`gui-setup` is the path designed for vibe-coding with an AI. The AI runs the command; a native password dialog pops up on your desktop (osascript on macOS, zenity/kdialog on Linux, `Get-Credential` on Windows); you paste your token into the dialog; the CLI validates and stores it; the AI only ever sees `Authenticated as: <username>`. **No bytes of the token cross the AI's terminal context.**

If you don't have a desktop session (e.g. SSH'd into a headless server) `gui-setup` errors out cleanly and tells you to use `setup` in the terminal instead.

For unattended rotation in scripts: `linode-api-skill setup --replace` skips the "replace existing?" prompt. (You still type the new token into a hidden prompt — the script never sees it.)

### Why this is safe for an AI-driven workflow

- **`gui-setup`**: The dialog is rendered by the OS desktop, completely out-of-band from any pipe an AI agent can observe. The user's keystrokes go to the dialog process; that process returns the token via its own stdout, which is captured into the `linode-api-skill` Python process's memory by `subprocess.run(..., capture_output=True)` and never re-printed. The CLI writes the token directly to the OS keystore and prints only metadata (`Authenticated as: <username>`).
- **`setup`**: Token is read by Python's `getpass` (input hidden, no shell history, no argv exposure). Goes straight to the OS keystore.
- **Install scripts**: never touch the token. They `exec` the binary, which runs token entry in its own process. Under `curl … | sh`, the script re-attaches stdin to `/dev/tty` so the hidden prompt still works.
- **Keystore reads are denied to the AI** by the optional harness rules in [docs/settings.local.json.template](docs/settings.local.json.template) — `security`, `secret-tool`, `cmdkey`, `printenv LINODE_TOKEN`, and reads of `~/.linode-api-skill/secrets/` are all blocked.
- **`whoami` and `uninstall-token`** are AI-safe by construction: they do not print or expose the token.

## The safety classifier

Every Linode API endpoint is one of:

| Tier | Examples | Required flags |
| --- | --- | --- |
| `read` | `GET /linode/instances`, `GET /account` | (none) |
| `mutating` | `POST /linode/instances/{id}/boot`, `PUT` on a config | `--yes` |
| `destructive` | Any `DELETE` | `--yes --confirm-id <last-segment-of-path>` |
| `billable` | `POST /linode/instances`, `POST /lke/clusters`, `POST /nodebalancers`, `POST /volumes`, `POST /databases/{engine}/instances`, `POST /object-storage/buckets`, etc. | `--yes --i-understand-billing` |
| `financial` | Anything under `/account/payments`, `/account/payment-methods`, `/account/promo-codes`, `/account/service-transfers`, `/account/invoices` | `--yes --allow-financial` |
| `privilege` | Anything under `/account/users`, `/account/oauth-clients`, `/profile/tokens`, `/profile/apps` | `--yes --allow-privilege` |

If an endpoint isn't in the classifier table, the default is the strictest applicable: `DELETE` → `destructive`, anything else mutating → `mutating`. New endpoints will never be silently treated as `read`.

Inspect any path's classification:

```sh
linode-api-skill classify POST /linode/instances
linode-api-skill classify DELETE /lke/clusters/777
linode-api-skill classify POST /account/payments
```

## Usage

### Named commands

```sh
linode-api-skill list                                       # list instances
linode-api-skill status my-prod                             # one instance
linode-api-skill types | head -10                           # types + monthly prices
linode-api-skill regions
linode-api-skill images --search debian

# Power state
linode-api-skill boot     my-prod --yes
linode-api-skill shutdown my-prod --yes
linode-api-skill reboot   my-prod --yes

# Resize: warm migration + auto-disk-resize OFF by default (safe down-sizes)
linode-api-skill resize my-prod --type g6-standard-4 --yes --dry-run
linode-api-skill resize my-prod --type g6-standard-4 --yes

# Temporary test instance, auto-tagged claude-test
linode-api-skill create-test \
    --label scratch-2026-05-10 --type g6-nanode-1 \
    --region us-east --image linode/debian12 \
    --ssh-key ~/.ssh/id_ed25519.pub \
    --yes --i-understand-billing

# Delete one instance (confirm-label must match exactly)
linode-api-skill delete my-old-box --confirm-label my-old-box --yes

# Delete every claude-test-tagged instance (and only those)
linode-api-skill cleanup-test --yes

# Local audit log
linode-api-skill audit-log --last 20
```

### Generic API gateway

For anything without a named command:

```sh
# Read
linode-api-skill api GET /volumes
linode-api-skill api GET /lke/clusters --paginate
linode-api-skill api GET /domains --filter '{"type":"master"}'
linode-api-skill api GET /account

# Power-state on a non-instance resource
linode-api-skill api POST /lke/clusters/777/recycle --yes

# Destructive
linode-api-skill api DELETE /volumes/4242 --yes --confirm-id 4242

# Billable
linode-api-skill api POST /nodebalancers --body @nb.json --yes --i-understand-billing
linode-api-skill api POST /firewalls --data '{"label":"web","rules":{...}}' --yes --i-understand-billing

# Financial — touches money or payment instruments
linode-api-skill api POST /account/payment-methods --body @pm.json --yes --allow-financial

# Privilege — issues credentials or changes who can access the account
linode-api-skill api POST /profile/tokens \
    --data '{"label":"ci","scopes":"linodes:read_only"}' \
    --yes --allow-privilege
```

Every command supports `--dry-run` (prints the would-send request and exits without calling the API) and `--json` (machine-readable output).

## AI safeguards (when using Claude or another agent)

This repo ships a Claude skill at [.claude/skills/linode-api-skill/SKILL.md](.claude/skills/linode-api-skill/SKILL.md). When an AI agent has this skill loaded, it knows to:

1. Always go through `linode-api-skill` — never `curl` the API.
2. Never read the token or `~/.linode-api-skill/secrets/`.
3. Confirm every mutation in chat before running.
4. Use `--dry-run` first when uncertain.

For belt-and-braces, copy the harness deny-list template:

```sh
cp docs/settings.local.json.template .claude/settings.local.json
```

This blocks Claude (and any other harness that honors the file) from running the OS keystore commands, `printenv LINODE_TOKEN`, `curl https://api.linode.com/...`, or reading `~/.linode-api-skill/secrets/` — even if the agent tries.

> **Why does the README tell you to copy this manually?** Because Claude's auto mode deliberately refuses to write `.claude/settings.local.json` itself. That's the whole point: the agent shouldn't be able to relax its own sandbox. You install the rules; the agent can't remove them.

## Threat model

See [SECURITY.md](SECURITY.md) for the full version. Short version: the tool defends against accidental destructive operations and AI-driven mistakes; it does not defend against compromise of the local user account.

## Repository layout

```
.
├── bin/linode-api-skill                          # the CLI (single Python file, stdlib only)
├── tests/                                        # offline classifier + path-validation tests (unittest)
├── install.sh                                    # macOS/Linux installer (POSIX shell)
├── install.ps1                                   # Windows installer (PowerShell)
├── .claude/
│   ├── skills/linode-api-skill/SKILL.md          # Claude skill for AI-driven use
│   ├── commands/{resume,save}.md                 # project-level slash commands
│   └── settings.json                             # PreToolUse hook (registered by `graphify claude install`)
├── docs/                                         # project memory layer — tracked (see below)
│   ├── README.md                                 # how the memory layer works
│   ├── progress/                                 # session-by-session progress notes
│   ├── decisions/                                # ADRs (numbered, append-only)
│   └── settings.local.json.template              # harness deny-list template
├── graphify-out/                                 # live code-structure graph — gitignored, auto-rebuilt
├── README.md
├── AUTHORS.md                                    # AI-authorship attribution + disclaimer
├── CHANGELOG.md
├── CLAUDE.md                                     # project-level hard rules for any AI agent in this repo
├── CONTRIBUTING.md
├── SECURITY.md                                   # threat model, hardening, vuln reporting
├── LICENSE                                       # MIT
└── .gitignore
```

The layout is deliberately flat — one Python file (`bin/linode-api-skill`), one skill, one installer per OS, plus the conventional set of project meta files. There is no `src/` package, no compile step, and no third-party runtime dependencies. `tests/` is offline and stdlib-only; run with `python3 -m unittest discover tests`.

## Project memory

The project memory is split by purpose:

| Layer | Location | Tracked? | Contents |
| --- | --- | --- | --- |
| In-repo canonical | `docs/` | yes | ADRs (`docs/decisions/`), session progress notes (`docs/progress/`) |
| Live code graph | `graphify-out/` (in repo root) | no — auto-regenerated | `GRAPH_REPORT.md`, `graph.json`, `graph.html`. Refreshed by the post-commit git hook (installed by `graphify hook install`) |
| Operator's centralized vault | `~/.claude/vault/` | no — outside the repo | Cross-project graphify snapshots (`graphify/linode-api-skill/`) and concept notes (`zettel/concepts/`) for the operator's Obsidian + MCP workflow |

The `/resume` Claude Code skill reads, in order: the most recent file in `docs/progress/` → `graphify-out/GRAPH_REPORT.md` → the 3 most recent ADRs. The `/save` skill appends new entries at end-of-session. Project-level versions of both commands live in [`.claude/commands/`](.claude/commands/) so they ship with the repo.

To populate `graphify-out/` after a fresh clone:

```sh
graphify update .
```

(Install graphify with `uv tool install graphifyy` or `pipx install graphifyy`.) The post-commit hook keeps it fresh thereafter.

To use Obsidian + MCP, open `~/.claude/vault/` as a single workspace across all your projects. Full setup in [`docs/README.md`](docs/README.md).

## Uninstall

```sh
linode-api-skill uninstall-token --yes              # removes the stored token
rm "$(command -v linode-api-skill)"                 # remove the launcher
rm -rf ~/.local/share/linode-api-skill              # remove the cloned repo
rm -rf ~/.linode-api-skill                          # remove audit log + secrets dir
```

On Windows, delete `%USERPROFILE%\.local\bin\linode-api-skill.cmd`, `%USERPROFILE%\.local\share\linode-api-skill`, and `%USERPROFILE%\.linode-api-skill`.

## License & attribution

MIT. See [LICENSE](LICENSE). For the full author attribution and an AI-authorship disclaimer (please read it before running mutations against a production account), see [AUTHORS.md](AUTHORS.md).
