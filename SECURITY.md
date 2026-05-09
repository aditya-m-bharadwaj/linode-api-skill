# Security policy

`linode-api-skill` is a privileged tool: with a valid token it can spin up paid resources, change DNS, delete production data, and issue new credentials. The threat model below explains what the tool defends against and what it does not.

## Reporting a vulnerability

If you find a security issue — token leakage, classifier bypass, sandbox-escape via the generic `api` command, etc. — please open a private security advisory on the project's GitHub repository rather than a public issue. Include:

- a description of the issue,
- minimum repro (commands and expected vs. observed behavior),
- the version reported by `linode-api-skill --version`,
- and your platform.

We aim to acknowledge within 5 business days.

## Threat model

### Defended

- **Token at rest.** The token is stored in an OS-native secret store when available (macOS Keychain, Linux Secret Service / libsecret). On platforms without one, it falls back to a file in `~/.linode-api-skill/token` with mode `0600`. The CLI refuses to read the file if its permissions allow group or world read.
- **Token in transit (within the host).** The token never appears in argv, environment exported to children, log files, or stdout. It is held in process memory only for the lifetime of one CLI call.
- **Accidental destructive operations.** The CLI's safety classifier requires explicit per-class flags before any mutation:
  - `--yes` for any mutation,
  - `--confirm-id <last-path-segment>` for any DELETE,
  - `--i-understand-billing` for create/clone/migrate of paid resources,
  - `--allow-financial` for `/account/payments`, `/payment-methods`, `/promo-codes`, `/service-transfers`, `/invoices`,
  - `--allow-privilege` for `/account/users`, `/account/oauth-clients`, `/profile/tokens`, `/profile/apps`.
- **AI agents driving the tool.** When run from inside a Claude (or other AI) session, the accompanying skill (`.claude/skills/linode-api-skill/SKILL.md`) instructs the agent to:
  - never read the token or the secrets dir,
  - never call the API directly (e.g. with `curl`),
  - obtain explicit human confirmation in chat before any mutation,
  - prefer `--dry-run` first.
  Operators can additionally enforce these constraints at the harness level via `.claude/settings.local.json` (template at [docs/settings.local.json.template](docs/settings.local.json.template)).
- **Audit trail.** Every mutation appends one JSON line to `~/.linode-api-skill/audit.log` with timestamp, user, action, target, and parameter metadata (labels, types, regions, body keys for generic `api` calls — never the token, never request body values, never generated root passwords). The log is mode `0600`. Rotation is the operator's responsibility — `linode-api-skill audit-log --last N` reads it; `cp /dev/null ~/.linode-api-skill/audit.log` truncates it.
- **Generated secrets for test instances.** Random 32-character root passwords for `create-test` are written to `~/.linode-api-skill/secrets/<id>.txt` with mode `0600` and never echoed to stdout.

### Not defended

- **Compromise of the local user account.** If the operator's user session is compromised, an attacker can read the keystore, the file fallback, and the audit log just as the user can. Use disk encryption and standard endpoint security.
- **Linode-side IAM / token scope.** The CLI passes whatever token you supply. Use minimum-scope tokens and rotate regularly (`linode-api-skill uninstall-token --yes` then `linode-api-skill setup`).
- **Network adversaries.** TLS to `api.linode.com` is provided by the OS / Python stdlib trust store. The tool does not pin certificates.
- **Side channels.** Resource counts, names, and timing are observable via the audit log and by listing instances; do not assume secrecy of resource metadata.
- **Tool freshness.** New Linode endpoints not in the classifier table fall through to the strictest applicable default (DELETE → destructive, other writes → mutating). They are never auto-classified as `read`. But a future endpoint that is privately *billable* without being in the table will be gated only by `--yes`. We accept this trade-off; users can extend the classifier locally and we welcome PRs.

## Hardening recommendations

- Use a Linode API token with the **minimum necessary scopes**. For most read-and-resize work, `linodes:read_write` is enough.
- Rotate tokens periodically and immediately on suspicion.
- On Linux, install `libsecret-tools` (`apt install libsecret-tools` / `dnf install libsecret`) so the token lives in the Secret Service rather than a file.
- When running under an AI agent, enable the harness deny rules from [docs/settings.local.json.template](docs/settings.local.json.template). These mechanically prevent the agent from reading the token or calling the API directly.
- Review `~/.linode-api-skill/audit.log` periodically. Forward it to your SIEM if you have one.

## Cryptographic notes

- Random root passwords use Python's `secrets.choice()` over a 70-character alphabet (32 chars → ≈196 bits).
- No secrets are written to stdout, stderr, or the audit log.
