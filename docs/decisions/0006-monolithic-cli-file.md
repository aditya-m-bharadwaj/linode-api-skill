---
id: 0006
title: Single-file CLI (`bin/linode-api-skill`)
status: accepted
date: 2026-05-10
deciders: Aditya Bharadwaj <aditya.m.bharadwaj@gmail.com>
ai-assist: Claude Opus 4.7 (1M context)
---

# 0006 — Single-file CLI (`bin/linode-api-skill`)

## Context

By alpha.1 the CLI is ~1,500 lines: HTTP layer, classifier table, twenty subcommands, six ADRs' worth of design. The conventional Python instinct is to split this into a package: `linode_api_skill/{cli,http,classifier,token_store,gui}.py`, install with `pip install -e .`, run via an entry point.

Doing that costs auditability (the reader has to follow imports across files) and adds install complexity (a `pyproject.toml`, the entry point, a build step) — directly contradicting [[0001-stdlib-only-python]].

## Decision

The CLI lives in **one** Python file at `bin/linode-api-skill`. No package, no `pyproject.toml`, no entry-point. The file is organized into clearly-marked sections (Errors → Token store → HTTP → Audit log → Classification → Helpers → Commands → Argparse → Main).

`tests/test_classify.py` loads the file via `importlib.machinery.SourceFileLoader` (the file has no `.py` extension) — same trick lets contributors run unit tests without packaging.

Installation is a symlink (Unix) or `.cmd` shim (Windows); no `setup.py`.

## Consequences

- **Positive**: a contributor reading `bin/linode-api-skill` top-to-bottom sees the entire system. No "where does this function live" hunt across files.
- **Positive**: the `--help` output, the safety classifier, and the named commands are all in one place — easy to keep in sync.
- **Positive**: zero install ceremony. `git clone && ./install.sh` is enough. No build artifacts.
- **Negative**: the file is long. Navigation requires a working ctags / LSP setup; readers without that may struggle to jump between related functions.
- **Negative**: any future addition that needs significant code (e.g. a Cloud Firewall rule builder) goes here too, growing the file. We accept this and will revisit only if the file passes ~3,000 lines or develops genuinely independent subsystems.
- **Negative**: a single import path means we can't easily reuse pieces (e.g. the classifier) from another tool. If that becomes a real ask, we extract a `linode_api_skill_core/` library; for now, YAGNI.

## Alternatives considered

- **Package layout with entry point (`pyproject.toml`).** Rejected — adds dep (build tooling), an install step, and breaks "audit it in an evening". The right move at v1.0 if we publish to PyPI.
- **Two files: `bin/linode-api-skill` + `bin/_lib.py`.** Rejected — same downsides, half the benefit. Once you have two files you've started a package.
- **`single_file_cli.py` style with HTTP / classifier imported from a `support/` dir of stdlib-only helpers.** Considered; rejected on the same audit-in-an-evening grounds.

## Notes

The internal section banners (`# ---------- Foo ----------`) are deliberate. Use them as TOC; keep new code under the matching section. Adding a new top-level section is fine for legitimately new concerns; abusing them as a substitute for splitting the file is not.

If we ever need a library API (someone wants to use the classifier in their own Python code), the migration path is: extract `bin/linode-api-skill` → `linode_api_skill/cli.py`, expose `classify`, `_validate_path`, the constants. That's a small refactor; not justified in v0.x.
