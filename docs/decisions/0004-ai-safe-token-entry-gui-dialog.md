---
id: 0004
title: AI-runnable token entry via native OS password dialog
status: accepted
date: 2026-05-10
deciders: Aditya Bharadwaj <aditya.m.bharadwaj@gmail.com>
ai-assist: Claude Opus 4.7 (1M context)
---

# 0004 — AI-runnable token entry via native OS password dialog

## Context

The hard rule of this project is that the API token must never enter the AI agent's context window. That makes the "user runs `setup` in a terminal" path safe — `getpass` hides the prompt, the AI never sees the bytes. But `setup` requires a TTY, and an AI agent (running through a Bash tool with no controlling terminal) can't run it. This forces the operator to break out of the chat to set up or rotate the token, which is hostile UX for a "vibe-coding" workflow where the operator just wants to paste a new token and continue.

We need a token-entry path that the AI can launch *without* ever seeing the secret.

## Decision

Add a `gui-setup` subcommand that launches a native OS password dialog and captures the user's input *out-of-band* via subprocess stdout:

- **macOS**: `osascript -e 'display dialog "..." with hidden answer'`
- **Linux**: `zenity --password` (preferred) or `kdialog --password` (fallback)
- **Windows**: PowerShell `Get-Credential`

The dialog is rendered by the desktop's WindowServer / compositor — completely outside any pipe the AI can observe. The user types into the dialog, clicks OK; the dialog process writes the token to its own stdout; that stdout is captured into `linode-api-skill`'s Python memory via `subprocess.run(..., capture_output=True)` and stored in the keystore. The AI's terminal sees only the validation banner: `Authenticated as: <username>`.

If no display is available (SSH session, headless server, missing dialog tool), `gui-setup` errors out with a clear message directing the operator to use `setup` in their terminal.

## Consequences

- **Positive**: AI agents can drive add / rotate flows without ever observing the token. Standard pattern, like `gh auth login` / `aws sso login`.
- **Positive**: User experience is "vibe-coder friendly" — the AI says "a dialog will pop up, paste your token", and that's literally what happens.
- **Positive**: SSH detection (`SSH_CONNECTION` / `SSH_TTY` env vars) means we don't try to render to a desktop the operator can't see.
- **Negative**: Dialog tool dependencies. macOS has `osascript` always; Linux requires `zenity` or `kdialog` to be installed (errors clearly if not); Windows requires PowerShell (always present on supported versions).
- **Negative**: The macOS AppleScript prompt is constructed via string interpolation. We escape backslashes and double-quotes and strip control chars to defend against any future expansion of allowed username characters; review on every dialog change.
- **Negative**: Live-validated only on macOS in alpha.1. Linux and Windows code paths compile and pass the no-display fallback test, but the actual dialog hasn't been seen by the maintainer in those environments. Tracked in [[../progress/2026-05-10-initial-alpha]] as a known limitation.

## Alternatives considered

- **Make the AI run `setup` via a pseudo-TTY (pty).** Rejected — the AI's `subprocess.run` with `pty.openpty` could in principle drive `getpass`, but doing so puts the AI inside the secret entry loop. That's exactly the property we're trying to avoid.
- **Have the AI write the token to a file the user creates.** Rejected — same problem; the AI sees the path and could read it.
- **Use a one-time passcode flow (OAuth-style) directly with Linode.** Linode doesn't expose this for personal API tokens, only for OAuth Apps. Worth revisiting if Linode adds it.
- **Skip GUI and just tell the user "open a new terminal and run `setup`".** Rejected as default — that breaks the AI session's flow. We keep this as the fallback for headless contexts.

## Notes

The captured token is never re-printed by the CLI — `cmd_gui_setup` prints only the banner, the validation result, and the keystore-storage location. The token's lifecycle in process memory is one Python invocation; there's no persistence in argv, env, or shell history.
