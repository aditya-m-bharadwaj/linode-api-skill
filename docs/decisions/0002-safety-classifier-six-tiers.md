---
id: 0002
title: Six-tier safety classifier with required-flag matrix
status: accepted
date: 2026-05-10
deciders: Aditya Bharadwaj <aditya.m.bharadwaj@gmail.com>
ai-assist: Claude Opus 4.7 (1M context)
---

# 0002 — Six-tier safety classifier with required-flag matrix

## Context

The Linode API has hundreds of endpoints. They fall into qualitatively different risk categories: a `GET /linode/instances` is harmless, a `POST /linode/instances` starts charging your account, a `DELETE /lke/clusters/{id}` is irreversible, a `POST /account/payments` moves real money, a `POST /profile/tokens` issues new credentials. A flat "do you mean it?" `--yes` flag is too coarse — it makes "Y, list my instances" feel the same as "Y, charge my card $50".

We're building this for use with AI agents. A loose flag policy means an agent can drift from "list instances" to "delete a NodeBalancer" without the operator realizing the second action carried real cost.

## Decision

Every endpoint is classified into one of six tiers, each with a different required-flag set:

| Tier | Required | Used for |
| --- | --- | --- |
| `read` | (none) | Any GET |
| `mutating` | `--yes` | In-place change (boot, shutdown, resize, PUT on a config) |
| `destructive` | `--yes --confirm-id <last-path-segment>` | Any DELETE |
| `billable` | `--yes --i-understand-billing` | Creates / clones / migrates a paid resource |
| `financial` | `--yes --allow-financial` | Anything under `/account/payments`, `/payment-methods`, `/promo-codes`, `/service-transfers`, `/invoices` |
| `privilege` | `--yes --allow-privilege` | Anything under `/account/users`, `/oauth-clients`, `/profile/tokens`, `/profile/apps` |

Path normalization replaces numeric segments with `{id}` for table lookup. Unknown endpoints fall through to a method-based default: GET → read; DELETE → destructive; anything else → mutating. **Unknown is never silently treated as `read`.**

`linode-api-skill classify <method> <path>` prints the classification without sending the request.

## Consequences

- **Positive**: the AI cannot run a billable POST on autopilot — the operator has to type `--i-understand-billing` (or accept the chat-level prompt that surfaces the requirement).
- **Positive**: classification is explicit and inspectable. The classifier table is a single grep away.
- **Positive**: defaults are conservative. A future endpoint we forget to classify still gates correctly.
- **Negative**: hand-curated table requires maintenance. New Linode endpoints land outside the table until someone adds them.
- **Negative**: false-positive rate on `mutating` default. Some new endpoints might be safer than `mutating`; we accept stricter-than-necessary as the safe direction.

## Alternatives considered

- **Single `--yes` flag for all mutations.** Rejected — coarse; same flag for "boot a stopped instance" and "create a $1k/mo NodeBalancer" gives the operator no signal.
- **Two tiers (read / mutating).** Rejected — same reason; doesn't separate billable from financial from privilege.
- **Auto-classify based on Linode's OpenAPI spec.** Rejected for v0 — spec parsing adds dep + complexity, and "billable" is a project judgment, not a spec field. Worth revisiting once we have stable rule heuristics.
- **Confirm via interactive prompt always.** Rejected — defeats AI-runnable workflows; we want the agent to be able to dry-run + propose a real run, with the human consenting in chat.

## Notes

The classifier table lives in `bin/linode-api-skill` as `_BILLABLE_EXACT`, `_FINANCIAL_PREFIXES`, `_PRIVILEGE_PREFIXES`, `_MUTATING_EXACT`. Extending it requires no skill changes — just a tuple in the right set, plus a test in `tests/test_classify.py`.
