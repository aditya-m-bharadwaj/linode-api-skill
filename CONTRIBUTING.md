# Contributing

Thanks for taking an interest. `linode-api-skill` is a small project with a strong opinion: every Linode API call goes through one classifier, and unsafe mutations are blocked by default.

## Ground rules

1. **Stdlib only in `bin/linode-api-skill`.** No `requests`, no `pyyaml`, no `click`. Adding a runtime dep means every user has to install it; the value bar for that is high.
2. **No secrets in code, tests, or docs.** Don't commit a real Linode token — even one you're about to revoke. Tests should not require live API access; mock at the `_request` boundary.
3. **Classifier is allow-list-y, not deny-list-y.** When in doubt about a new endpoint, classify it stricter, not looser. Better to make the operator pass an extra flag than to silently spend their money.
4. **Don't add a wrapper command for every endpoint.** The generic `api` command covers the API surface. Add a named command only when it bundles meaningful extra safety (e.g. `create-test` enforces the `claude-test` tag) or significantly improves ergonomics for a common task.

## Development setup

```bash
git clone <repo>
cd linode-api-skill
python3 -c "import py_compile; py_compile.compile('bin/linode-api-skill', cfile='/tmp/linode-api-skill.pyc', doraise=True)"
./bin/linode-api-skill --help
python3 -m unittest discover tests
```

Python 3.8+ is required. Tests are offline and stdlib-only.

## How to add an endpoint to the classifier

Open [bin/linode-api-skill](bin/linode-api-skill) and find `_BILLABLE_EXACT`, `_FINANCIAL_PREFIXES`, `_PRIVILEGE_PREFIXES`, or `_MUTATING_EXACT`. Add the (METHOD, normalized_path) tuple. Path segments that are numeric ids should be `{id}`. Submit a PR with:

- a link to the Linode API docs page for the endpoint,
- a one-line justification for the classification you chose,
- a `linode-api-skill classify <METHOD> <path>` example showing the new behavior.

## Tests

`tests/test_classify.py` covers the classifier table, normalized-path matching, and `_validate_path`. Run with `python3 -m unittest discover tests`. Don't hit the real API in tests — mock `urllib.request.urlopen` if you need to exercise `_request`. Adding coverage for the named-command flag-gate behavior is the next high-leverage contribution.

## Code style

- 4-space indent, type hints, keep functions short.
- Error messages should tell the user what to do, not just what failed.
- Comments explain the *why*, not the *what*. Read the [Hard rules](#ground-rules) again before adding one.

## Commit message format

This project uses a Conventional-Commits-shaped subject plus a Prompted-By/Co-Authored-By trailer block.

```
type(scope): short subject

Brief description (one sentence is enough).

- Bullet per logical change.
- Another bullet.

Prompted-By: Human Name <human@example.com>
Co-Authored-By: AI Model Name <model-noreply-address>
```

- **`type`** is one of `feat`, `fix`, `docs`, `chore`, `refactor`, `test`, `perf`, `ci`, `build`. Match the dominant nature of the change.
- **`scope`** is optional. Use it when the change is localized (`feat(api): …`, `fix(classifier): …`).
- **Subject** is short, imperative, lowercase first letter, no trailing period. Aim for ≤ 72 chars.
- **Brief description** is one sentence explaining *why*, not *what* (the bullets cover *what*).
- **Bullets** are one per logical change. Don't bundle unrelated work into one commit — split it.

### AI-assisted commits

This project distinguishes the **human who prompted/directed** the work from the **model that wrote** the code. Both get credit:

```
Prompted-By: Your Name <you@example.com>
Co-Authored-By: <Model Name and Version> <noreply-address>
```

- **`Prompted-By:`** — the human who directed the AI. Non-standard but increasingly common; it accurately reflects roles when you didn't physically write the code. Add this line whenever the substantive content of the commit was produced through AI prompting.
- **`Co-Authored-By:`** — the model that produced the code. GitHub recognizes this trailer and counts it toward the linked email's contribution graph.
- If your git-config email differs from your GitHub-recognized email, add a second `Co-Authored-By:` for yourself with the GitHub-linked address so the contribution graph still finds you.
- **Use the model identifier you actually used.** Don't invent versions. Examples: `Claude Opus 4.7 (1M context) <noreply@anthropic.com>`, `Claude Sonnet 4.6 <noreply@anthropic.com>`, `GPT-5 <noreply@openai.com>`, `Gemini 2.5 Pro <noreply@google.com>`.
- **Don't credit an AI for changes the AI didn't make.** Conversely, do credit it when it materially produced the diff — even for "small" changes. Honest provenance > flattery in either direction.

### Examples

A typical AI-assisted commit:

```
feat(classifier): add LKE recycle endpoint to billable table

Recycling a node pool re-creates each node, which Linode bills as a
fresh boot — should require --i-understand-billing.

- Add (POST, /lke/clusters/{id}/recycle) to _BILLABLE_EXACT.
- Update tests/test_classify.py with the new expectation.

Prompted-By: Your Name <you@example.com>
Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
```

A hand-typed commit (no AI trailers):

```
fix(install): handle PowerShell paths with spaces

- Quote $Py and $Bin in the .cmd shim so USERPROFILE paths
  containing spaces don't break the launcher.
```
