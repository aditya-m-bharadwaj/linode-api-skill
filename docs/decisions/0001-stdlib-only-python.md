---
id: 0001
title: Stdlib-only Python for the CLI
status: accepted
date: 2026-05-10
deciders: Aditya Bharadwaj <aditya.m.bharadwaj@gmail.com>
ai-assist: Claude Opus 4.7 (1M context)
---

# 0001 — Stdlib-only Python for the CLI

## Context

`linode-api-skill` is a privileged tool: with a valid token, it can spend money, delete production data, and issue credentials. It needs to be auditable in an evening by a non-expert reader. It also needs to install on a wide range of operator machines (macOS, Linux, Windows) with minimum friction — the typical user will be a "vibe-coder" who shouldn't have to debug a `pip` resolver before issuing a `boot` command.

Most modern CLIs reach for `requests` (HTTP), `click` or `typer` (argparse wrapper), `pydantic` (validation), `rich` (output), and so on. Each adds maintenance, a possible security surface, and an `install` step.

## Decision

`bin/linode-api-skill` will use only the Python standard library. No `requests`, no `click`, no `pydantic`, no `keyring`. HTTP via `urllib.request`; argument parsing via `argparse`; JSON via `json`; secret entry via `getpass` plus `subprocess` calls to OS-native dialog tools (`osascript`, `zenity`, `kdialog`, `Get-Credential`).

This rule is enforced in `CONTRIBUTING.md` and is binding for any AI agent in the repo (per `CLAUDE.md`).

## Consequences

- **Positive**: trivially installable (drop a Python file in PATH; works on any 3.8+); auditable in one read-through; no supply-chain attack surface beyond CPython itself; no version-pinning maintenance.
- **Positive**: forces clarity. We can't paper over a tricky URL-encoding decision by reaching for `requests`'s helpers; we have to think about it.
- **Negative**: more verbose code in places. Pagination, retries, and error parsing are hand-rolled. We accept the LOC cost.
- **Negative**: no native cross-platform keystore library. We work around with platform-specific subprocess calls.
- **Negative**: no official Linode SDK in this code path, so endpoint additions go through our hand-curated classifier table — a maintenance task.

## Alternatives considered

- **Use `requests`.** Rejected — it's the single most common runtime dep across Python CLIs, and we want zero. Auditability over ergonomics.
- **Use `linode-api` (the official Python SDK).** Rejected — it's a large dependency, would couple us to its release cadence, and would not enforce the safety classifier (we'd be back-translating SDK calls into classifier inputs).
- **Use `click`.** Rejected — `argparse`'s help output is sufficient and zero-dep. Subcommand groups in argparse are slightly clunkier but workable.
- **Bundle `keyring` for cross-platform secret storage.** Rejected — `keyring` is a soft dep that can fail at runtime in subtle ways (no D-Bus session, etc.). Subprocess calls to platform-native tools (`security`, `secret-tool`) are more legible.

## Notes

This rule is binding for v0.x. If at v1.0 we're persistently struggling with stdlib limits — particularly around cross-platform keystore reliability — the `keyring` library is the most likely first dep. Adding it would require a new ADR superseding this one.
