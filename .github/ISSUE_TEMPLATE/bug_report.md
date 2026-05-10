---
name: Bug report
about: Report a defect in linode-api-skill (CLI, classifier, installer, or skill)
title: "bug: <short summary>"
labels: ["bug"]
assignees: []
---

> **Security note:** if this is a vulnerability (token leak, classifier bypass,
> sandbox escape via the generic `api` command, etc.), please **do not** file
> it here. File a private advisory at
> <https://github.com/aditya-m-bharadwaj/linode-api-skill/security/advisories/new>
> instead. See [SECURITY.md](../../SECURITY.md).

## Summary

A one-sentence description of what is broken.

## Environment

- `linode-api-skill --version` output:
- OS and version (e.g. macOS 14.4, Ubuntu 22.04, Windows 11):
- Python version (`python3 --version`):
- Token storage backend (`linode-api-skill whoami` reports the backend on first use, otherwise check whether `security`, `secret-tool`, or the file fallback is in use):
- Installed via: clone / `install.sh` / `install.ps1` / `curl ... | sh`

## Reproduction steps

Minimum commands to trigger the bug. Use `--dry-run` where possible so
we can reproduce without hitting the real API.

```sh
linode-api-skill ...
```

## Expected behavior

What you thought would happen.

## Observed behavior

What actually happened. Paste exit code, stderr, and the relevant lines of
`~/.linode-api-skill/audit.log` if a mutation was attempted. **Redact any
labels, IDs, or IP addresses you'd rather not share publicly.**

## Additional context

Screenshots, related issues, anything else useful.
