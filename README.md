<div align="center">

# HermesGate

HermesGate runs a repository's own checks as a bounded completion ceremony, records exactly which content and tool versions were checked, and reuses a PASS only while those bytes still match.

HermesGate is developed by [Hermes Labs](https://hermes-labs.ai).

Hermes Labs is an agentic infrastructure company building the reliability layer for autonomous systems.

[![Hermes quality rail](https://github.com/hermes-labs-ai/hermes-gate/actions/workflows/hermes-quality.yml/badge.svg)](https://github.com/hermes-labs-ai/hermes-gate/actions/workflows/hermes-quality.yml)
[![PyPI](https://img.shields.io/pypi/v/hermes-gate)](https://pypi.org/project/hermes-gate/)
[![Python](https://img.shields.io/pypi/pyversions/hermes-gate)](https://pypi.org/project/hermes-gate/)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-2ea44f)](LICENSE)

</div>

It has no daemon and no runtime dependencies beyond Python 3.11+ and Git.
Lifecycle hooks inspect receipts; they do not repair code, invoke a model, or
authorize a push, pull request, or release.

Used this way, it is a quality gate for AI-generated pull requests. A matching
receipt records which declared checks ran on this exact content, with which tool
versions, and what they returned. A human can see that before reviewing the PR.
It is not a merge decision or a correctness proof (see
[What PASS means](#what-pass-means)).

## Five-minute quickstart

Install the published package, then enter the repository you want to gate:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install hermes-gate
cd /path/to/your/git-repository
hermes-gate init
hermes-gate fast
```

Before `full`, install your project's own test dependencies in the active
environment. Gate does not install them. The profile that `init` generates for a
Python project runs `pytest`; without it, `full` fails with
`No module named pytest`.

```bash
hermes-gate full
hermes-gate doctor
```

## GitHub Action

Use the Marketplace action after checkout to install the published CLI and run
one receipt-bound command in the checked-out repository:

```yaml
steps:
  - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
  - uses: hermes-labs-ai/hermes-gate@3c2c17157a03da65ff8af5d60300e1e10957594c # v0.1.7
    with:
      command: full
```

`command` accepts `fast` (the default), `full`, `review`, or `doctor`.
`version` defaults to the action's released CLI version and may be pinned to a
different published version. `python-version` defaults to 3.11, and
`working-directory` defaults to the checkout root. The action runs the same
local Gate command; it does not grant a merge or release authorization.

For HermesGate development, run `python -m pip install .` from a local checkout
instead. Release builds install hash-checked tools from
[`.github/requirements-build.txt`](.github/requirements-build.txt) and verify
the tag, package and runner versions, tracked runner, distribution metadata, and
packaged source bytes. The publication job repeats the artifact checks and
rejects versions superseded on PyPI after environment approval.

PyPI has publisher attestations for the wheel and source distribution. Verify
the exact PyPI wheel against the publishing repository with
[`pypi-attestations`](https://docs.pypi.org/attestations/consuming-attestations/):

```bash
pypi-attestations verify pypi --repository https://github.com/hermes-labs-ai/hermes-gate \
  pypi:hermes_gate-0.1.7-py3-none-any.whl
```

Inspect the repository's Gate profile and commands before running checks on
unfamiliar code. See [SECURITY.md](SECURITY.md) for the trust boundaries and
private reporting contact.

### Time-limited distribution exception

The v0.1.6 release carries one direct, twelve-hour exception record for its
[Hermes Registry submission](https://github.com/hermesonehq/hermes-registry/pull/5).
It can be inspected locally with:

```bash
python scripts/verify_release.py --tag v0.1.6 \
  --distribution-exception release/distribution-exceptions/v0.1.6-hermes-registry.json
```

The command expires automatically at the recorded UTC time. It is not used by
the publish workflow and never bypasses the normal source, runner, tag, package,
or artifact identity checks.

`init` detects repository-native Python or JavaScript commands and writes a
reviewable `.hermes/gate.toml`, a checksum-bound stdlib runner, and a CI
workflow. Existing integration files are not overwritten unless
`hermes-gate init --force` is explicit.

The copied runner also requires Python 3.11 or newer, even when the project
it checks supports older Python versions. Run Gate under a supported interpreter;
profile commands may select the project's own interpreter separately.

New default whitespace checks inspect selected working-tree, staged and untracked
files using Git's whitespace rules. Existing profiles are preserved; adopting the
new check in an existing repository requires a reviewed runner/profile update.
The copied runner drains stdout and stderr concurrently while retaining at most
32 KiB of each stream; its truncation flag reports any discarded output.

## Completion workflows

| Workflow | Use it for | Receipt boundary |
| --- | --- | --- |
| `hermes-gate fast` | Short feedback over current changed paths | Exact content digest, selected paths, checks, elapsed time, and command versions |
| `hermes-gate review` | One bounded semantic review after fast passes | Exact digest, provider version, normalized findings, and suppression count |
| `hermes-gate full` | Complete repository-local test contract | Exact digest, full checks, elapsed time, and command versions |

A typical local ceremony is:

```bash
hermes-gate fast
hermes-gate review
hermes-gate full
hermes-gate boundary commit
```

The boundary command verifies configured receipts. Repositories that have never
been adopted (no profile and no Gate install manifest) are outside this rail and
pass the boundary unchanged; do not run `init` merely to satisfy a global hook.
An adopted repository with a missing profile remains fail-closed until its
profile is restored or `uninstall-repo` completes. The boundary never performs
the Git operation or grants owner authorization.

### Before opening a pull request

From a clean branch, refresh the target ref and check the intended review route
before spending an attempt. This works without a Gate profile.

```bash
hermes-gate review --preflight --base origin/main
# After checking that the intended reviewer is enabled and has allowance
hermes-gate review --preflight --base origin/main --availability available --max-chars 150000
# For the bundled Claude adapter use its byte ceiling instead
hermes-gate review --preflight --base origin/main --availability available --max-bytes 131072
```

The default ceiling is 150,000 characters. Supply either limit or both to
override it. Gate measures the entire Git patch from the unique merge base to
HEAD, including binary patches and paths excluded by the profile. Hosted
services may render a different diff. The report names the target, merge base
and head commits so you can bind subsequent review evidence to the right change.

Availability is caller-supplied. Gate never queries a provider. Use `disabled`
for disabled automatic review, `exhausted` for depleted allowance or `unknown`
(the default) without current evidence. These states, an empty diff or an
exceeded limit return `PARKED` (exit 3). Inspect generated files, land reviewed
dependencies in order, or arrange an alternate independent review covering
the interactions. Recheck after changing the branch or target.

A `review-preflight` PASS covers only the size estimate and declared capacity.
It performs no review, consumes no attempt and writes no receipt. Continue
with the normal fast and review checks.

### When CodeRabbit reuses an earlier result

CodeRabbit may reuse an earlier result for a change it has already seen. If that
result has no blocking findings, Gate treats it as unavailable, because nothing
was reviewed in that run. If a fallback reviewer then completes the review,
follow its verdict. If the command reports `REVIEW_UNAVAILABLE` because
CodeRabbit reused a result, ask for a new review:

```bash
hermes-gate review --fresh
```

This can use CodeRabbit allowance. Gate allows two completed reviews per diff. A
passing `hermes-gate full` resets that count. `--fresh` works only with the
`coderabbit` provider; the `jsonl` provider returns an error.

## CLI

```text
hermes-gate init [--force]
hermes-gate fast
hermes-gate repair
hermes-gate review [--fresh]
hermes-gate full
hermes-gate boundary commit|push|pr-create|pr-ready
hermes-gate doctor
hermes-gate uninstall-repo
hermes-gate delegate-judge
hermes-gate --version
```

Commands emit JSON with one terminal state: `PASS`, `FAIL`,
`NOT_APPLICABLE`, `NOT_CONFIGURED`, `REVIEW_UNAVAILABLE`, `PARKED`, or
`ERROR`.

## Repository-native default

The generated profile uses argv arrays and the repository's existing Ruff,
pytest, npm, lint, typecheck, test, or build commands. It never installs these
tools. Runtime receipts, baselines, install manifests, and adapter artifacts live
under `.git/hermes-gate/`; generated tracked source contains no machine-specific
absolute paths.

```toml
[gate]
fast_budget_seconds = 8.0
full_required_local = false

[[fast]]
name = "ruff"
argv = ["ruff", "check", "{files}"]
timeout_seconds = 6.0
globs = ["**/*.py"]
```

`{files}` expands to separate argv entries. Shell strings are rejected.

## Optional primitive adapters

HermesGate packages a standard-library loader and validator for the shared
`gate-result/v1` schema. PyGate and Quick Gate (npm `quick-gate`) adapters are opt-in and
isolated; HermesGate never downloads or installs them.

PyGate 0.2.0 or newer:

```toml
[adapter]
enabled = true
name = "pygate"
argv = ["pygate"]
minimum_version = "0.2.0"
```

Quick Gate (npm `quick-gate`) 0.2.3 or newer:

```toml
[adapter]
enabled = true
name = "quick-gate"
argv = ["quick-gate"]
minimum_version = "0.2.3"
```

Adapter output is written below `.git/hermes-gate/adapters/`, validated against
the packaged contract, and then normalized into a HermesGate receipt. An absent,
old, or invalid primitive returns `ERROR`; it never falls through to an
unreviewed installation.

## Relationship to PyGate and Quick Gate

Three Hermes Labs tools share one result contract and stay separate on purpose:

| Tool | Package / command | Role |
| --- | --- | --- |
| **HermesGate** ([hermes-gate](https://github.com/hermes-labs-ai/hermes-gate)) | PyPI `hermes-gate`, `hermes-gate` | Language-agnostic completion rail: runs a repository's declared checks and binds a PASS to exact content and tool versions in a receipt. |
| **PyGate** ([quick-gate-python](https://github.com/hermes-labs-ai/quick-gate-python)) | PyPI `pygate-ci`, `pygate` | Python check primitive: normalizes Ruff, Pyright, and pytest into one `gate-result/v1`, with bounded lint repair. |
| **Quick Gate** ([quick-gate-js](https://github.com/hermes-labs-ai/quick-gate-js)) | npm `quick-gate`, `quick-gate` | JavaScript/TypeScript check primitive: normalizes ESLint, TypeScript, build, and Lighthouse into one `gate-result/v1`, with bounded repair. |

- **Shared primitive:** the `gate-result/v1` schema (`schemas/gate-result-v1.schema.json`) is byte-identical in all three repositories. PyGate and Quick Gate emit it; HermesGate validates it.
- **Composition is optional:** HermesGate can wrap PyGate (0.2.0+) or Quick Gate (0.2.3+) through an opt-in [primitive adapter](https://github.com/hermes-labs-ai/hermes-gate#optional-primitive-adapters); it never installs them, and an absent, old, or invalid primitive is an error, not a pass. Each primitive is fully usable on its own.
- **Which to use:** use PyGate or Quick Gate alone to get one normalized result for a Python or JS/TS project. Use HermesGate when you need a receipt proving which exact bytes passed which declared commands, across any stack.
- **Names and interfaces are stable:** the three products keep their own names, commands, versions, and release cadence; this relationship adds no API change.

## Review and hooks

`review` requires an exact fast PASS. The `coderabbit` provider accepts
CodeRabbit agent-mode JSONL. If it is unavailable, a clean committed diff may
use an installed `hermes-pr-review` fallback. The `jsonl` provider accepts a
local reviewer command with an explicit exact-diff completion claim. Unparseable,
timed-out, or unavailable review output is never relabeled PASS.

`review.provider` names that output contract and must be `coderabbit` or `jsonl`;
`review.argv[0]` names the executable and may differ (for example a wrapper or
the `cr` alias). Any other provider name is a profile error: `fast`, `review`,
`full`, `repair`, and `boundary` all return `ERROR` with
`invalid profile: review.provider …`, and `doctor` reports `profile.status:
ERROR`, because a command the engine cannot bind to the diff or parse can only
ever produce an unavailable or wrong review. `doctor` probes the executable the
profile names, resolved the same way `review` launches it. For `jsonl`, doctor
reports executable availability and does not call a provider-specific auth command.

For a local reviewer, configure the profile as follows:

```toml
[review]
provider = "jsonl"
argv = ["hermes-gate-claude-review"]
timeout_seconds = 180.0
material_severities = ["critical", "major"]
material_categories = ["correctness", "security", "data-loss", "concurrency", "api-contract"]
fallback_argv = []
```

Gate runs the argv in the repository root with `HERMES_GATE_DIFF_DIGEST` set to
the current content digest and `HERMES_GATE_REVIEWED_PATHS` set to a JSON array
of selected paths. The command must exit zero and print one JSON object per line.
`hermes-gate-claude-review` is the optional bundled adapter for a subscription-backed
Claude Code login. It assembles only the selected local Git diff (including
untracked files), caps it at 128 KiB, disables Claude's tools, and rejects a
missing subscription login or invalid model output. It performs no installation
or authentication itself. Other trusted commands may implement the same contract.
Optional finding events use `type`, `severity`, `category`, `path`, optional
positive `line`, and nonempty `message`. The final event must be
`{"type":"complete","digest":"<exact environment digest>","reviewed_paths":["<exact selected paths>"]}`.
Gate rejects unknown events, malformed or out-of-scope findings, missing or
mismatched completion, truncated output, and changes to scoped files during the
review. Material findings make the receipt FAIL. Other findings are counted as
suppressed. A PASS receipt records that this command claimed completion against
the exact digest and produced no material findings; it does not prove the command
examined every line, that its judgment was correct, or that unscoped files stayed
unchanged. Use a trusted, bounded reviewer command, and inspect its receipt.

`install-codex` and `uninstall-codex` are intentionally hidden integration
commands. Codex integration preserves unrelated hook and instruction content.
Claude settings and instruction surfaces remain outside Codex's ownership.

## Claude Code plugin

The repository ships a self-contained Claude Code plugin at
[`claude-plugin/`](claude-plugin/) — it bundles its own copy of
`src/hermes_gate` so a marketplace install works with no separate `pip
install`. It wires three lifecycle hooks to the same `hermes-gate hook`
event handlers used by the manual Claude integration above:

| Event | Hook | Behavior |
|---|---|---|
| `SessionStart` | `session-start` | Injects the compact completion contract as additional context. Always continues. |
| `Stop` | `stop` | Runs the cached fast gate against session-changed code paths and reports a non-PASS reason as an advisory `systemMessage`. Never blocks. |
| `PreToolUse` (matcher `Bash`) | `pre-tool-use` | Denies a detected commit/push/PR boundary command that is missing its matching receipt in an adopted repository; never-adopted repositories stay outside the rail. |

Every path fails open: a malformed payload, an unrecognized event, or an
internal error returns `{"continue": true}` rather than blocking the
session. Install it from the Hermes Labs marketplace:

```
/plugin marketplace add hermes-labs-ai/plugins
/plugin install hermes-gate@hermes-labs
```

If this fails with `Cannot add marketplace "hermes-labs"`, follow [these two steps](https://github.com/hermes-labs-ai/plugins#if-you-added-hermes-labs-from-another-repository).
Do not remove the old marketplace. That uninstalls its plugins.

`tests/test_claude_plugin.py` verifies the bundled `claude-plugin/src`
runtime is byte-identical to `src/hermes_gate` and exercises the hook
script as a subprocess with no `hermes-gate` package installed, so the
marketplace artifact is tested the same way Claude Code runs it.

The plugin carries two manifests because two specifications read different
paths. Claude Code reads `claude-plugin/.claude-plugin/plugin.json`; Agent
Plugins 1.0.0 resolves a manifest at the plugin root and does not recognize
`.claude-plugin/`, so `claude-plugin/plugin.json` carries the same identity in
that specification's field set. `tests/test_claude_plugin.py` and
`scripts/verify_release.py` both fail closed if the two ever disagree on
`name`, `version`, `description`, or `license`, or drift from the packaged
version.

## Hermes Agent quality-gate seam

`hermes-gate delegate-judge` is a hidden integration command for one specific
seam: NousResearch's Hermes Agent quality gate, which spawns an argv-only
judge command per subagent task and sends one JSON object on stdin:

```json
{"version": 1, "goal": "...", "summary": "...", "attempt": 1, "max_retries": 2,
 "previous_feedback": ["..."], "task_index": 0, "subagent_id": "..." | null,
 "session_id": null, "model": null, "api_calls": null, "completed": true,
 "workspace": "/absolute/path/to/the/child/workspace" | null,
 "workspace_isolated": true}
```

and reads exactly one JSON object from stdout:

```json
{"verdict": "pass" | "retry" | "reject" | "error", "feedback": "..."}
```

Configure Hermes Agent's quality gate with:

```bash
hermes-gate delegate-judge
```

The command validates the request, then runs `fast` against `workspace`'s own
Git repository root using the same internal engine `hermes-gate fast` uses —
no shell, no API-backed review, and no process-wide working-directory change,
so concurrent judge processes for different workspaces cannot race. A Gate
`PASS` or `NOT_APPLICABLE` maps to verdict `pass`. `attempt` is one-based (the
first attempt is `1`) and `max_retries` counts the allowed correction turns
after that first attempt, so a material `FAIL` maps to `retry` while
`attempt <= max_retries`, and `reject` once that budget is exhausted — a
`max_retries: 1` profile still retries the first (`attempt: 1`) failure.

`previous_feedback` may be a string, an array of strings, or `null`; the judge
never reads it. `subagent_id` and `workspace` may be `null`. `workspace_isolated`
is validated as a boolean when present. A `null` or absent `workspace` cannot be
judged and returns the fixed verdict `error` with feedback
`workspace unavailable: request has no workspace path`; an unusable path
returns `workspace unavailable: path is not a directory`. Neither echoes the
request. An invalid request, a missing `.hermes/gate.toml` profile, an
unavailable tool or adapter, or an internal error all map to `error`.
Feedback is a short, deterministic summary of the failing check names and
reasons; it never includes raw command stdout/stderr, full diffs, or source
content.

## What PASS means

A PASS proves only that the declared commands passed for the receipt-bound local
content. It does not prove universal correctness, security, mergeability, public
release, adoption, or permission to push, publish, or create a pull request.

See [SECURITY.md](SECURITY.md), [CONTRIBUTING.md](CONTRIBUTING.md), and
[CHANGELOG.md](CHANGELOG.md) for project policy and release history.
