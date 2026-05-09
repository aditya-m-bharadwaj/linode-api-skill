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
