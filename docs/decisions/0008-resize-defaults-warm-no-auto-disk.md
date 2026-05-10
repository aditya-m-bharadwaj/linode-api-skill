---
id: 0008
title: Resize defaults — warm migration, auto-disk-resize OFF
status: accepted
date: 2026-05-10
deciders: Aditya Bharadwaj <aditya.m.bharadwaj@gmail.com>
ai-assist: Claude Opus 4.7 (1M context)
---

# 0008 — Resize defaults: warm migration, `allow_auto_disk_resize=false`

## Context

The Linode API's `POST /linode/instances/{id}/resize` endpoint accepts two flags worth thinking about:

- `migration_type` ∈ `{"warm", "cold"}`. Warm migrations preserve uptime by spinning up the new VM and live-migrating; cold requires a power-off and is faster but disrupts service.
- `allow_auto_disk_resize` (bool, default `true` in the API). When true, Linode will silently resize disks to fit the target plan — including **shrinking** them on a size-down. If the live data exceeds the new disk size, this can corrupt or truncate.

Our default callers are humans plus AI agents working on production-ish Linodes. Both cases benefit from "do the safe thing unless you're sure".

## Decision

The CLI's named `resize` subcommand defaults to:

- `migration_type=warm` (preserves uptime).
- `allow_auto_disk_resize=false` (a size-down that doesn't fit fails loud rather than silently shrinking data).

To override: `--cold` and `--auto-disk-resize` flags, both opt-in.

The skill (`SKILL.md`) instructs the AI agent to pass the override flags **only if the operator explicitly asks**.

## Consequences

- **Positive**: down-sizing a Linode that has a 100 GB disk to a plan with a 60 GB allocation will fail with a Linode 400 error, not silently destroy 40 GB of data.
- **Positive**: warm migration default means a casual `resize` doesn't kick the user off SSH for several minutes.
- **Negative**: warm migration takes longer than cold for some workloads. Operators who care can pass `--cold`.
- **Negative**: the default is stricter than Linode's own. Operators familiar with `linode-cli` will need to learn to pass `--auto-disk-resize` to opt back in. Documented in `--help` and `SKILL.md`.

## Alternatives considered

- **Match Linode's API defaults (`auto_disk_resize=true`, no migration_type opinion).** Rejected — silent disk truncation is the kind of foot-gun this project exists to prevent.
- **Require the operator to always pass an explicit migration type.** Considered; rejected as too verbose for the common case (the user almost always wants warm).
- **Refuse `resize` if the new plan's disk capacity is < current disk usage.** Out of scope for the CLI — Linode already enforces this at the API level when `allow_auto_disk_resize=false`. We rely on that error path.

## Notes

This decision is unusual relative to "match the API". The justification is the same as the safety classifier ([[0002-safety-classifier-six-tiers]]): for a tool that an AI may drive on production data, conservative defaults that fail loud are worth the friction.

Code: see `cmd_resize` in `bin/linode-api-skill`. Tested end-to-end manually only; the integration test against a live API is on the alpha to-do list.
