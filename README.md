# noproof

[![CI](https://github.com/KemalG-u/noproof/actions/workflows/ci.yml/badge.svg)](https://github.com/KemalG-u/noproof/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/KemalG-u/noproof?style=social)](https://github.com/KemalG-u/noproof)

**No proof, no PR.** Your agent must show the test failing before its fix and passing after, or the PR never opens.

Your AI agent says it fixed the bug. `noproof` wants the receipt: the changed test fails on the old code, passes on the new code, and nothing that used to pass breaks. If it can't show that, the `gh pr create` call is blocked before a maintainer ever sees it.

This repo was built by agents. Every number here has a replay command.

## Evidence

We replayed merged bug fixes from well-known repositories through `noproof prove` (each fix commit vs. its parent, real upstream tests, nothing edited).

Measured 2026-11-30, noproof 0.1.0, Python 3.12, Linux:

| Repo | Pinned SHA | Cases | PROVEN | WEAK | NO-PROOF | TAMPERED | ENV-ERROR | Median time |
|---|---|---|---|---|---|---|---|---|
| [pallets/click](https://github.com/pallets/click) | `08b803cf32ce` | 3 | 3 | 0 | 0 | 0 | 0 | 16 s |

```bash
bash bench/run.sh --repo click --limit 3          # reproduces the row above
bash bench/run.sh --repo click --case c53d3732b98c # one case
```

Three cases is a smoke test, not a benchmark. Times are wall-clock for the three test runs on a shared 20-core Linux VM and move with load (a clean-directory re-run gave the same verdicts at a median of 18 s). The per-case receipts are in [`bench/receipts/`](bench/receipts/), the raw numbers in [`bench/results.json`](bench/results.json), and the method in [`bench/REPRODUCE.md`](bench/REPRODUCE.md). Cases are picked mechanically (`bench/select.py`), not by hand.

## 30-second start

```bash
uvx --from git+https://github.com/KemalG-u/noproof noproof prove
# or keep it installed (recommended for the agent hooks):
uv tool install --from git+https://github.com/KemalG-u/noproof noproof
```

Python 3.11+, standard library only, no dependencies.

Real output (trimmed) on click commit `c53d3732b98c` ("Fix `show_envvar` output for a sequence or an empty `envvar`"):

```text
$ noproof prove --base c53d3732b98c~1 --head c53d3732b98c
noproof: red: base bb695aaecd + head's tests (1 target(s))
noproof: green: head c53d3732b9
noproof: regression: base vs head on tests
noproof: PROVEN
  - 9 test(s) fail before the fix and pass after it; no regressions
  proving: tests.test_options::test_missing_envvar_sequence[-'--units']
  proving: tests.test_options::test_show_envvar_empty[None-  --units TEXT\n-]
  ...
```

It writes `.noproof/receipt.json` (machine-readable, tied to the exact git tree) and `.noproof/receipt.md` (paste it into the PR body). Then:

```bash
noproof gate      # exit 0 if a fresh passing receipt matches HEAD, else exit 2
noproof replay .noproof/receipt.json   # re-run and check the verdict is the same
noproof doctor    # what would stop prove from working here
```

## How it works

```mermaid
flowchart LR
  A["1. Split the diff<br/>source / tests / docs / CI<br/>+ tamper scan"] --> B["2. RED<br/>base commit + only the<br/>head's test files:<br/>changed tests must fail"]
  B --> C["3. GREEN<br/>head commit:<br/>changed tests must pass"]
  C --> D["4. REGRESSION<br/>touched test suites on base<br/>and head, compared per test id:<br/>no pass to fail"]
  D --> E["receipt.json + receipt.md<br/>gate: tree hash must match HEAD"]
```

Each step runs in a throwaway `git worktree`, so your checkout is never touched. Verdicts:

| Verdict | Meaning | Gate |
|---|---|---|
| `PROVEN` | A changed test fails with a real assertion/error before the fix, passes after it, and no test that passed on base fails on head. | pass |
| `WEAK` | The red was only an import, collection or build error (the test could not even run without the fix), the runner only reports exit codes, or the regression check did not run. | blocked by default |
| `NO-PROOF` | No test changed, the changed tests already pass without the fix, they fail on head, or the change breaks other tests. | blocked |
| `TAMPERED` | A test file was deleted, a skip/xfail/ignore marker was added, or CI was told to ignore failures (`\|\| true`, `continue-on-error: true`). | blocked |
| `ENV-ERROR` | The tests could not run at all (missing interpreter, runner, dependencies, timeout). | blocked |
| `EXEMPT` | Documentation-only change, or a tests-only change whose tests pass. | pass |

Runners: `pytest`, `unittest`, `go`, `cargo`, `vitest`, `jest`, `cmd` (any shell command; exit code only), picked automatically from the changed files. Settings go in an optional `.noproof.toml` (runner, base, python, timeout, regression, extra test globs, `[gate] allow`, `[tamper] allow`); see [`noproof/config.py`](noproof/config.py).

## Put it in front of your agent

**Claude Code** (PreToolUse hook on `Bash`: any `gh pr create` runs `noproof gate` first; exit 2 blocks the call and shows the reason to the agent):

```bash
noproof setup claude --dry-run   # print the .claude/settings.json it would write
noproof setup claude             # write it, plus .claude/skills/noproof/SKILL.md
```

**Codex and other agents**: `noproof setup codex` adds a rules block to `AGENTS.md`.
**Any git client**: `noproof setup git-hook` installs a `pre-push` hook that runs `noproof gate`.
**Maintainers**: `noproof setup action` writes `.github/workflows/noproof.yml` using this repo's composite [`action.yml`](action.yml), so the proof is re-run in CI on every pull request.

Prompt to paste into your agent:

```text
Before you open a pull request for a bug fix, prove it with noproof:
add or change a test that fails without your fix and passes with it, commit,
run `noproof prove`, and open the PR only if the verdict is PROVEN. Put
.noproof/receipt.md in the PR body. Never delete tests, add skips or add
`|| true` to get there. If the verdict is NO-PROOF, fix the test, not the gate.
```

## What it does not do, and where it loses

- It does not write tests, judge code with an LLM, sign receipts, run mutation testing, or open PRs.
- The local gate is a seatbelt for honest-but-hurried agents, not a security boundary. The receipt carries a digest that catches casual edits, but a determined agent could forge one. The CI action is the check a maintainer should trust.
- The Claude hook only sees `gh pr create` in a Bash call, from the session's working directory. PRs opened through the web UI, the API or other tools are not caught locally.
- The hook fails open: if `noproof` (or `uvx`) cannot start, Claude Code treats the error as non-blocking. `noproof doctor` shows whether the hook is installed; prefer `uv tool install` over `uvx` for the hook.
- A red that is only an import or build error counts as `WEAK`. In Go and Rust a new test for a new function usually fails to compile without the fix, so expect more `WEAK` there.
- Rust unit tests that live inside `src/` (`#[cfg(test)]`) cannot be separated from the fix; only integration tests under `tests/` are proven. Go modules must sit at the repository root.
- Flaky tests are not re-run; a flaky regression shows up as `NO-PROOF`.
- The regression check runs the touched test directories (Python), the touched packages (Go) or the whole suite (Cargo), not always everything.
- Old commits can fail to install or import with today's dependencies; that is reported as `ENV-ERROR`, never hidden.

## Related work

- [CounterProof](https://github.com/hippoley/CounterProof) runs a PR's tests on base and head as a witness, flags test and CI tampering, and ships a GitHub Action. It is the closest project. noproof differs in where it sits (a gate in front of the agent, before the PR exists), in adding a per-test regression comparison, and in replayable receipts.
- [attest](https://github.com/Master07/attest) (red/green/break with signed receipts) and [ai-fix-verifier](https://github.com/simplynadaf/ai-fix-verifier) (a deterministic test-first gate) explore the same idea.
- [anti-slop](https://github.com/peakoss/anti-slop) closes low-quality PRs from metadata, and git-ai tracks AI authorship line by line. Both are complementary.
- Research: SWT-Bench and "Beyond Fail-to-Pass" (arXiv 2607.19843) show that fail-to-pass tests can still be too loose to reject a wrong patch. noproof checks fail-to-pass and pass-to-pass; it does not measure test strength.

## License

MIT, see [LICENSE](LICENSE).

AI assistance: this project was prepared with Claude Code agents.
