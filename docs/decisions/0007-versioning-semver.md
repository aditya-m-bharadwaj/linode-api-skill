---
id: 0007
title: Semantic Versioning with `-alpha.N` pre-release suffix
status: accepted
date: 2026-05-10
deciders: Aditya Bharadwaj <aditya.m.bharadwaj@gmail.com>
ai-assist: Claude Opus 4.7 (1M context)
---

# 0007 — Semantic Versioning with `-alpha.N` pre-release suffix

## Context

We needed a version string for the initial release. An earlier draft used `0.0.a` — short, signalled "alpha", non-conforming to any standard. That trades long-term sortability and tool compatibility for cuteness.

For an open-source CLI that may eventually publish to PyPI, Homebrew, or be compared by automated update tooling, a strict standard wins.

## Decision

This project follows [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html). Pre-1.0 releases use the `-alpha.N` / `-beta.N` / `-rc.N` pre-release identifier. The first public release is `0.1.0-alpha.1`.

Increment scheme:
- Within alpha: `0.1.0-alpha.1` → `0.1.0-alpha.2` → `0.1.0-alpha.3` … per material change set.
- Move to beta when feature-complete: `0.1.0-beta.1`.
- Release candidates immediately before stable: `0.1.0-rc.1`.
- First stable: `0.1.0`. The public CLI surface, classifier table semantics, and skill behaviour are stable from `1.0.0`. Pre-1.0 may include breaking changes between minor or patch increments.

The version is set in one place: `VERSION` constant at the top of `bin/linode-api-skill`. CHANGELOG headers and the README banner reference it.

## Consequences

- **Positive**: standard, predictable, tool-friendly. SemVer comparators sort correctly; package managers understand the pre-release semantics.
- **Positive**: clear path from alpha to stable; nothing ad-hoc.
- **Negative**: `-alpha.1` is technically not [PEP 440](https://peps.python.org/pep-0440/)-conforming for PyPI distribution (PyPI would want `0.1.0a1`). If we ever publish to PyPI, the tagged version (SemVer form) and the wheel version (PEP 440 form) will differ. Documented; not a blocker until distribution.
- **Negative**: extra characters compared to `0.0.a`. We accept it.

## Alternatives considered

- **`0.0.a` / `0.0.b` / `0.1.a`.** Rejected — non-standard; sortability problems; no clean increment story.
- **PEP 440 form (`0.1.0a1`) only.** Rejected for the public-facing tag because Git/GitHub/SemVer tooling expects SemVer. Acceptable as a wheel-only convention later.
- **CalVer (`2026.05.10`).** Rejected — would imply a release cadence we're not committing to and obscures whether the API is stable.
- **Just bump to `1.0.0` and use `~` for instability.** Rejected — `1.0` carries a stability promise we can't yet make.

## Notes

When bumping: update `VERSION` in `bin/linode-api-skill`, add a new `## [X.Y.Z-alpha.N] — YYYY-MM-DD` section to `CHANGELOG.md`, update the README "Status:" line, tag the commit (`git tag -a vX.Y.Z-alpha.N`), push tag, cut a GitHub Release marked as pre-release.
