# Project: Linode-API Skill (`linode-api-skill`)

A safe, cross-platform CLI (`linode-api-skill`) for the entire Linode API, plus a matching Claude skill that drives it. The skill at [.claude/skills/linode-api-skill/SKILL.md](.claude/skills/linode-api-skill/SKILL.md) is authoritative for runtime behavior — read it before acting on any Linode-related request.

## Hard rules (override anything else)

1. **Never read the user's Linode API token** or its storage (macOS Keychain, libsecret, file at `~/.linode-api-skill/token`, `LINODE_TOKEN` env var). Do not run `security find-generic-password`, `secret-tool lookup`, `printenv LINODE_TOKEN`, `env | grep LINODE`, or `cat ~/.linode-api-skill/token`.
2. **Never read `~/.linode-api-skill/secrets/`.** Test-instance root passwords live there with mode 600.
3. **Never call the Linode API directly** with `curl`/`wget`/`requests`. Always go through `./bin/linode-api-skill` (or `linode-api-skill` if installed). Direct API calls bypass classification and audit.
4. **Every mutation needs explicit user confirmation in this conversation.** The CLI's `--yes` is the *machine* gate; the user's "yes" in chat is the *human* gate.
5. **Respect classifier output.** The CLI categorizes every endpoint as `read`, `mutating`, `destructive`, `billable`, `financial`, or `privilege`, and refuses mutations without the matching flags. If you don't know a path's classification, run `linode-api-skill classify <METHOD> <path>` before you plan the call.

## Resize defaults

The CLI defaults `resize` to **warm migration** and **`allow_auto_disk_resize=false`** so down-sizes fail loud rather than silently shrink disks. Pass `--cold` or `--auto-disk-resize` only if the user explicitly asks.

## Test instances

`create-test` always tags `claude-test`. `cleanup-test` only operates on instances with that tag — it cannot reach prod. To delete anything outside that tag, use `delete --confirm-label <exact-label> --yes`.

## When asked to "set up the token"

Tell the user to run `./bin/linode-api-skill setup` (or `linode-api-skill setup`) themselves. You cannot — it reads from a TTY, which you don't have.

## Cross-platform notes

Token storage by platform: macOS Keychain → Linux Secret Service (libsecret) → file fallback at `~/.linode-api-skill/token` (mode 600). The CLI picks the strongest available backend at run time.

## Memory protocol (binding for /resume, /save, and any agent in this repo)

Project memory is split into two layers by purpose:

| Layer | Location | Tracked by git? | What lives there |
| --- | --- | --- | --- |
| **In-repo canonical** | `docs/` | yes | Decision records (ADRs), session-by-session progress notes |
| **Live code graph** | `graphify-out/` | no (auto-regenerated) | `GRAPH_REPORT.md`, `graph.json`, `graph.html`. Rebuilt by graphify post-commit hook |
| **Operator's centralized vault** | `~/.claude/vault/` | no (lives outside the repo) | Cross-project graphify snapshots at `graphify/linode-api-skill/`; cross-project concept notes at `zettel/concepts/` |

In-repo layout:

```
docs/
├── README.md                                ← memory layer index
├── progress/                                ← session-by-session progress notes
│   ├── TEMPLATE.md
│   └── YYYY-MM-DD-<slug>.md
└── decisions/                               ← ADRs (numbered)
    ├── TEMPLATE.md
    └── NNNN-<slug>.md
```

`graphify-out/` (gitignored, in repo root) contains the live code-structure graph. After cloning, run `graphify update .` once to populate it; the post-commit hook keeps it fresh thereafter.

### `/resume` reads, in order:

1. The most recent file in `docs/progress/` (sorted by filename = sorted by date).
2. `graphify-out/GRAPH_REPORT.md` for current code structure (run `graphify update .` first if absent on a fresh clone).
3. The 3 most recent files in `docs/decisions/`.

Then summarizes: where we left off, what's in-flight, what's next, open questions.

### `/save` writes:

- A new progress note at `docs/progress/YYYY-MM-DD-<slug>.md` summarizing the just-finished session.
- If a material design decision was made in the session, also a new ADR at `docs/decisions/NNNN-<slug>.md` (use the next available number).

### What goes in the centralized vault vs. the in-repo `docs/`

- **`docs/`** is the *canonical, tracked* memory of this project. ADRs and progress notes live here and are part of the public artifact. **Do not duplicate them** to the centralized vault.
- **`~/.claude/vault/graphify/linode-api-skill/`** holds a copy of the latest graphify output for use by the operator's Obsidian + MCP setup. It is operator-local; collaborators don't see it.
- **`~/.claude/vault/zettel/concepts/`** holds reusable, cross-project concept notes. These are the operator's exploratory knowledge graph, not project-specific deliverables.

The split rule: anything that should ship with the repo or guide a contributor goes in `docs/`. Anything that's a working surface for the operator's personal Obsidian / graphify workflow goes in `~/.claude/vault/`.

### Obsidian + MCP

If you use Obsidian, open `~/.claude/vault/` (the centralized vault) as your single working vault across projects. Configure the Obsidian MCP server (e.g. [`iansinnott/obsidian-claude-code-mcp`](https://github.com/iansinnott/obsidian-claude-code-mcp), default port `localhost:22360`) to point at the same vault. Then `/resume` and `/save` interact with it via MCP rather than raw filesystem.

For project contributors who don't use Obsidian, the in-repo `docs/` directory is sufficient — open it as a vault directly, or read it as plain markdown.

### How to add an entry yourself

- New progress note: copy `docs/progress/TEMPLATE.md` → `docs/progress/YYYY-MM-DD-<short-slug>.md` and fill it in.
- New ADR: read the highest-numbered file in `docs/decisions/`, use the next number, copy `docs/decisions/TEMPLATE.md` → `docs/decisions/NNNN-<short-slug>.md`. Wikilink to related ADRs (`[[NNNN-other-decision]]`).
- New concept note (cross-project): create at `~/.claude/vault/zettel/concepts/<concept-slug>.md`. Link to related notes with `[[wikilinks]]`. Don't put concept notes in this repo's `docs/` — they're meant to outlive any single project.

This protocol is documented for human contributors in [`docs/README.md`](docs/README.md).

## Commit-message rules (binding for any AI agent in this repo)

When you produce a commit on behalf of the operator, follow [CONTRIBUTING.md](CONTRIBUTING.md) §"Commit message format" exactly. Format:

```
type(scope): short subject

Brief description.

- Bullet per logical change.

Prompted-By: <operator name> <operator email>
Co-Authored-By: <model name and version> <noreply address>
```

- **`type`** ∈ {`feat`, `fix`, `docs`, `chore`, `refactor`, `test`, `perf`, `ci`, `build`}.
- **`Prompted-By:`** identifies the human who directed the commit. Use the *current operator's* name and email — read it from `git config user.name` / `git config user.email` if not told otherwise. Do not assume any specific person; this project is open source and any contributor may run you.
- **`Co-Authored-By:`** identifies the model that wrote the code. Use the actual model identifier you are running as (e.g. `Claude Opus 4.7 (1M context) <noreply@anthropic.com>`). Don't fabricate versions.
- Add the trailers only when the AI materially shaped the commit; omit them on hand-typed changes.
- One logical change per commit. Split unrelated work.
- Never bypass commit hooks (`--no-verify`, `--no-gpg-sign`) without an explicit per-commit instruction from the operator.

If the operator has not given explicit go-ahead to commit, draft the message and stop — do not run `git commit`.

## graphify

This project has a graphify knowledge graph at graphify-out/.

Rules:
- Before answering architecture or codebase questions, read graphify-out/GRAPH_REPORT.md for god nodes and community structure
- If graphify-out/wiki/index.md exists, navigate it instead of reading raw files
- For cross-module "how does X relate to Y" questions, prefer `graphify query "<question>"`, `graphify path "<A>" "<B>"`, or `graphify explain "<concept>"` over grep — these traverse the graph's EXTRACTED + INFERRED edges instead of scanning files
- After modifying code files in this session, run `graphify update .` to keep the graph current (AST-only, no API cost)
