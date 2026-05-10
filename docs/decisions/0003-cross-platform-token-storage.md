---
id: 0003
title: Layered cross-platform token storage with file fallback
status: accepted
date: 2026-05-10
deciders: Aditya Bharadwaj <aditya.m.bharadwaj@gmail.com>
ai-assist: Claude Opus 4.7 (1M context)
---

# 0003 — Layered cross-platform token storage with file fallback

## Context

The Linode API token is a high-value secret: with it, an attacker can spin up paid resources, change DNS, delete production data, and issue more credentials. Storing it well matters. We also want to support macOS, Linux, and Windows operators, plus headless / SSH-only environments where a desktop keystore is unavailable. And we're constrained by [[0001-stdlib-only-python]] — no `keyring` library.

## Decision

Token storage is layered, with each layer chosen by platform at runtime:

1. **macOS** — Apple Keychain via the `security` CLI (`-s linode-api-skill -a $USER`).
2. **Linux** — Secret Service / libsecret via the `secret-tool` CLI, **if installed**. We do not bundle libsecret.
3. **Fallback (Linux without libsecret, Windows, anything unrecognized)** — file at `~/.linode-api-skill/token`, mode `0600` on POSIX, ACL'd via `icacls` on Windows.

Reads check the platform-preferred backend first; on miss, fall through to the next layer; finally check `LINODE_TOKEN` env var.

Writes evict competing copies — switching to `--file` mode clears the keystore copy, and switching to keystore mode clears the file copy — so `token_get()` always has a single source of truth.

The CLI **refuses to read** the file fallback if its POSIX mode is broader than `0600`.

Tokens are validated via `/profile` *before* being written to the keystore: a bad token never replaces a working one.

## Consequences

- **Positive**: works out of the box on the three major platforms with zero config.
- **Positive**: the strongest available backend is used by default; users who care can install `libsecret-tools` to upgrade Linux from file → libsecret.
- **Positive**: file fallback means SSH-into-headless-Linux still works — the operator can `setup` interactively from any TTY.
- **Negative**: file fallback is less secure than a keystore. Same-user processes can read it. We accept this for headless cases and document the trade-off in `SECURITY.md`.
- **Negative**: macOS `security add-generic-password` takes the password in argv. Same-user `ps` can briefly observe it. Documented as not-defended; same-user attackers already have keychain access, so this is no incremental loss.
- **Negative**: subprocess-based keystore access is fragile — `secret-tool` may fail in non-D-Bus environments, `security` may prompt for unlock. We surface errors clearly and direct the user to fall back to file.

## Alternatives considered

- **Use `keyring` (Python lib).** Rejected — would violate [[0001-stdlib-only-python]] and adds a fragile dep that can fail in subtle ways at runtime.
- **File-only on every platform.** Rejected — operators on macOS / Linux desktops legitimately expect their keystore to be used, and using it provides at-rest encryption "for free".
- **Keystore-only with no fallback.** Rejected — would lock out headless Linux operators entirely.
- **Encrypted file with a derived key.** Rejected for v0 — adds complexity; the key has to live somewhere, and we don't want to invent a KDF flow.

## Notes

Backends are abstracted behind `token_get()` / `token_set()` / `token_delete()` in `bin/linode-api-skill`. Adding a new platform (e.g. WSL, Termux on Android) is an `if plat == ...` clause plus a handful of helper functions. Code today: `_kc_get_macos`, `_kc_set_macos`, `_kc_get_linux`, `_kc_set_linux`, `_file_get`, `_file_set`.
