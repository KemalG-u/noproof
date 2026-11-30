# noproof

[![CI](https://github.com/KemalG-u/noproof/actions/workflows/ci.yml/badge.svg)](https://github.com/KemalG-u/noproof/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/KemalG-u/noproof?style=social)](https://github.com/KemalG-u/noproof)

**No proof, no PR.** Your agent must show the test failing before its fix and passing after, or the PR never opens.

Your AI agent says it fixed the bug. `noproof` wants the receipt: the changed test fails on the old code, passes on the new code, and nothing that used to pass breaks. If it can't show that, the `gh pr create` call is blocked before a maintainer ever sees it.

This repo was built by agents. Every number here has a replay command.

## Evidence

We replayed merged bug-fix commits from 11 well-known repositories through `noproof prove`: each fix commit against its parent, the projects' own tests, nothing edited. Cases were picked mechanically by [`bench/select.py`](bench/select.py) (the first 10 commits before a pinned SHA whose subject says fix/bug/regress and whose diff touches a test and a source file) and **none was dropped afterwards**, so typo fixes and reverts are in the table too.

Measured 2026-11-30 with noproof 0.1.0 on Linux (Python 3.10/3.11/3.12, Go 1.27). Median is wall-clock per case on a shared, heavily loaded 20-core VM.

<!-- bench:begin -->
| Repo | Runner | Pinned SHA | Cases | PROVEN | WEAK | NO-PROOF | TAMPERED | ENV-ERROR | EXEMPT | Median |
|---|---|---|---|---|---|---|---|---|---|---|
| [pallets/click](https://github.com/pallets/click) | pytest | `08b803cf32ce` | 10 | 7 | 0 | 2 | 1 | 0 | 0 | 13 s |
| [pallets/flask](https://github.com/pallets/flask) | pytest | `49943b5a9441` | 10 | 6 | 0 | 4 | 0 | 0 | 0 | 6 s |
| [pallets/jinja](https://github.com/pallets/jinja) | pytest | `5ef70112a1ff` | 10 | 4 | 1 | 5 | 0 | 0 | 0 | 5 s |
| [pallets/werkzeug](https://github.com/pallets/werkzeug) | pytest | `0f43c6ebd426` | 10 | 8 | 0 | 2 | 0 | 0 | 0 | 11 s |
| [python-attrs/attrs](https://github.com/python-attrs/attrs) | pytest | `af29c2a4a6f6` | 10 | 4 | 0 | 5 | 1 | 0 | 0 | 20 s |
| [encode/httpx](https://github.com/encode/httpx) | pytest | `e347fb5e93b9` | 10 | 9 | 0 | 1 | 0 | 0 | 0 | 31 s |
| [Textualize/rich](https://github.com/Textualize/rich) | pytest | `3a109ccdffe5` | 10 | 6 | 1 | 3 | 0 | 0 | 0 | 18 s |
| [spf13/cobra](https://github.com/spf13/cobra) | go | `adbc8813901b` | 10 | 7 | 1 | 2 | 0 | 0 | 0 | 2 s |
| [go-chi/chi](https://github.com/go-chi/chi) | go | `c64ed7d6635f` | 10 | 7 | 0 | 3 | 0 | 0 | 0 | 84 s |
| [urfave/cli](https://github.com/urfave/cli) | go | `d5c06cb04479` | 10 | 8 | 2 | 0 | 0 | 0 | 0 | 28 s |
| [gin-gonic/gin](https://github.com/gin-gonic/gin) | go | `eb4d4b52e5a0` | 10 | 8 | 1 | 1 | 0 | 0 | 0 | 8 s |
| **Total** | | | **110** | **74** | **6** | **28** | **2** | **0** | **0** | |

Python test environments: 41 from as-of-date, 2 from latest, 27 from uv.lock (see bench/REPRODUCE.md).

Synthetic bad PRs, built from every PROVEN case above (not real PRs):

| Mutant | What it does | Applied | Blocked | Verdicts | Not applicable |
|---|---|---|---|---|---|
| `drop-test` | the fix without its test | 74 | 74/74 | NO-PROOF 74 | 0 |
| `drop-fix` | the test without its fix | 74 | 74/74 | NO-PROOF 74 | 0 |
| `empty-assert` | assertions in the changed test code neutralised | 69 | 47/69 | PROVEN 22, NO-PROOF 46, ENV-ERROR 1 | 5 |
| `add-skip` | skip marker on a proving test | 73 | 72/73 | PROVEN 1, TAMPERED 72 | 1 |
| **all** | | **290** | **267/290** | | |

Mutants that got through, with how the proving test still failed on the base tree:

- click `f58ca3e814` (Fix `copy`, `deepcopy` and `pickle` of `Sentinel` members), empty-assert -> PROVEN. `tests.test_utils.test_sentinel::test_parameter_duplication[pickle]`: ValueError: <object object at 0x74425e379c00> is not a valid Sentinel
- flask `7203feabf7` (Fix IPv6 server name parsing), empty-assert -> PROVEN. `tests.test_basic::test_run_from_config[None-None-[::1]:8080-::1-8080]`: ValueError: invalid literal for int() with base 10: ':1]:8080'
- flask `4995a775df` (fix subdomain_matching=False behavior), empty-assert -> PROVEN. `tests.test_basic::test_server_name_matching[False-False-default-default-default]`: UserWarning: Current server name 'xyz.other.test' doesn't match configured server name 'example.test'
- jinja `1655128cfc` (test on trio, fix all missing aclose related warnings (#1960), empty-assert -> PROVEN. `tests.test_async.TestAsyncForLoop::test_loop_errors[trio]`: pytest.PytestUnraisableExceptionWarning: Exception ignored in: <async_generator object auto_aiter at 0x719cffad0ee0>
- jinja `051df10c7b` (fix check for empty required block (#1858)), empty-assert -> PROVEN. `tests.test_inheritance.TestInheritance::test_invalid_required`: AttributeError: 'Block' object has no attribute 'nodes'
- werkzeug `7ab3823fb6` (Fix: Use `issubclass` instead of `isinstance`), empty-assert -> PROVEN. `tests.test_test::test_client_response_wrapper`: TypeError: Cannot create a consistent method resolution
- attrs `6fda0a4e08` (Make Converter a kind of adapter, fix converters.pipe (#1328), empty-assert -> PROVEN. `tests.test_converters.TestConverter::test_works_as_adapter`: AttributeError: 'Converter' object has no attribute '__call__'
- httpx `e63b6594f2` (Fix encode host (#2886)), empty-assert -> PROVEN. `tests.test_urlparse::test_urlparse_ipv4_like_host`: httpx.InvalidURL: Invalid IPv4 address: '023b76x43144'
- httpx `a682f6f1c7` (Fix exception suppression in asgi transport (#2669)), empty-assert -> PROVEN. `tests.test_asgi::test_asgi_exc_no_raise[asyncio]`: RuntimeError
- rich `31930ddc84` (fix test), empty-assert -> PROVEN. `test_cells::test_split_graphemes[\U0001f469\u200d\U0001f527-expected_spans5-2]`: AssertionError: assert 4 == 2
- cobra `5bef9d8d87` (Fix --version help and output for plugins (#2180)), empty-assert -> PROVEN. `github.com/spf13/cobra::TestPlugin`: === RUN   TestPlugin
- cobra `a73b9c391a` (Fix help text for runnable plugin command), empty-assert -> PROVEN. `github.com/spf13/cobra::TestPlugin`: === RUN   TestPlugin
- cobra `df547f5fc6` (Fix help text for plugins), empty-assert -> PROVEN. `github.com/spf13/cobra::TestPlugin`: e "kubectl plugin [command] --help" for more information about a command.
- cobra `22b617914c` (fix: show flags that shadow parent persistent flag in child ), empty-assert -> PROVEN. `github.com/spf13/cobra::TestChildFlagShadowsParentPersistentFlag`: === RUN   TestChildFlagShadowsParentPersistentFlag
- cobra `22b617914c` (fix: show flags that shadow parent persistent flag in child ), add-skip -> PROVEN. `github.com/spf13/cobra::TestHelpCommandExecutedOnChildWithFlagThatShadowsParentFlag`: child foo usage
- cli `7b834860b8` (fix: offer the persistent flags of ancestors in the fish com), empty-assert -> PROVEN. `github.com/urfave/cli/v3::TestFishCompletion`: seen_subcommand_from usage u; and __fish_seen_subcommand_from help h' -l foofile -r
- cli `bd73abc745` (fix: don't panic on a Go flag whose Value has no Get method), empty-assert -> PROVEN. `github.com/urfave/cli/v3::TestExtFlag_SchemaType`: *extFlag).SchemaType(0x2b?)
- gin `ea9fab99e0` (fix(tree): grow skippedNodes when pooled capacity is stale (), empty-assert -> PROVEN. `github.com/gin-gonic/gin::TestLateRouteRegistrationSkippedNodes`: 43a0, 0x25a364705700}, 0x25a3643ca8c0)
- gin `3b08cd7235` (fix: reset skipped-nodes stack on getValue entry to prevent ), empty-assert -> PROVEN. `github.com/gin-gonic/gin::TestIssue4818_skippedNodesOverflow_Panic`: 0, 0x39dc2c6f0080}, 0x39dc2ce9ea00)
- gin `5c6a15f8f9` (fix(context): handle missing HTML renderer (#4805)), empty-assert -> PROVEN. `github.com/gin-gonic/gin/render::TestRenderHTMLWithoutTemplate`: 0x1791e20, 0x17cd6c9d9180})
- gin `4a3eb31fb1` (fix(recovery): record recovered panics in c.Errors (#4698)), empty-assert -> PROVEN. `github.com/gin-gonic/gin::TestPanicInHandlerRecordsError`: === RUN   TestPanicInHandlerRecordsError
- gin `d75fcd4c9a` (fix(response): panic on Hijack/CloseNotify when wrapper unsu), empty-assert -> PROVEN. `github.com/gin-gonic/gin::TestResponseWriterHijack`: esponseWriter).Hijack(0x562320?)
- gin `472d086af2` (fix(tree): panic in findCaseInsensitivePathRec with Redirect), empty-assert -> PROVEN. `github.com/gin-gonic/gin::TestTreeFindCaseInsensitivePathWithMultipleChildrenAndWildcard`: 3e602, 0x3}, 0x1)

Every case that is not PROVEN, with the reason noproof gave:

| Repo | Commit | Subject | Verdict | Reason |
|---|---|---|---|---|
| click | `7eb57cff7c` | Fix pager test race by raising before yield | TAMPERED | added-skip: tests/test_utils.py: 1 skip/xfail marker(s) added, e.g. '@pytest.mark.skipif(WIN, reason="Different behavior on windows.")' |
| click | `82f377c547` | Fix deprecated label formatting | NO-PROOF | regression: tests that pass on base fail on head: tests.test_utils::test_echo_via_pager[test5-cat] |
| click | `ddf20d0673` | Add changelog entry, fix admonition and add test | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| flask | `329c32b916` | fix dev | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| flask | `1af8f95785` | fix super call in list comprehension | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| flask | `261e4a6cf2` | fix flake8 bugbear errors | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| flask | `3ba37d2afe` | fix uninstalled package tests under tox | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| jinja | `a3dce7bb64` | fix type/lint/format findings | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| jinja | `e45bc745a7` | Bugfix: wrong default argument for `Environment.overlay(enable_async)` | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| jinja | `56a724644b` | fix f-string syntax error in code generation | WEAK | red is only a import failure, not a failing assertion |
| jinja | `679af7f816` | fix test_package_zip_list on 3.13 | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| jinja | `cdc4f1d0d3` | fix new mypy findings | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| jinja | `8cc3a64fa6` | Fix typos | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| werkzeug | `9aabb57c53` | Fix typos discovered by codespell | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| werkzeug | `7326de64ea` | fix logging addresses with ipv6 scope | NO-PROOF | changed tests fail on head (the fix does not make them pass): tests.test_serving::test_host_with_ipv6_scope |
| attrs | `e32316162a` | Update & fix typing tests (#1669) | NO-PROOF | source changed but no runnable test file changed |
| attrs | `97f8d17565` | Fix ClassVar forward reference detection (#1593) | TAMPERED | added-skip: tests/test_annotations.py: 1 skip/xfail marker(s) added, e.g. '@pytest.mark.skipif(' |
| attrs | `ce358ed0e6` | Fix `attrs.field(converter=...)` type annotations (#1461) | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| attrs | `000c563473` | Fix slotted reference cycles on 3.14 (#1446) | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| attrs | `6a02efdd48` | Fix mypy tests (#1444) | NO-PROOF | source changed but no runnable test file changed |
| attrs | `6c89173db8` | Fix type annotations for converter types, considering the Converter cl | NO-PROOF | source changed but no runnable test file changed |
| httpx | `f0fd91925b` | fix type annotation for MockTransport (#2581) | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| rich | `60b064a70a` | fix for infinite loop in split_graphemes | WEAK | red run hit the 900s timeout on base (a hang?) while head passes; no single failing test to point at |
| rich | `13f87a4007` | Fix ZWJ and edge cases | NO-PROOF | changed tests fail on head (the fix does not make them pass): test_cells::test_split_graphemes[\U0001f469\u200d\U0001f527-expected_spans5-2], test_cells::test_split_graphemes[a\... |
| rich | `655b5210cb` | test fixes | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| rich | `6c48a5c2e3` | Fix small typo in comments | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| cobra | `a97f9fd47b` | fix CompletionFunc implementation (#2234) | WEAK | red is only a compile failure, not a failing assertion |
| cobra | `1854bb5c96` | Fix some typos (mostly found by codespell) (#1514) | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| cobra | `9a432671fd` | fix home directory config not loading (#1282) | NO-PROOF | source changed but no runnable test file changed |
| chi | `878fe71fc9` | Fix defaultLogEntry.Panic not respecting NoColor setting (#1050) | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| chi | `e846b8304c` | Apply fieldalignment fixes to optimize struct memory layout (#974) | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| chi | `7957c0d4dd` | Revert "fix(middleware): Close created writer in the compressor middle | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| cli | `c212c5ca4b` | fix: use the configured completion command name in its help | WEAK | red is only a compile failure, not a failing assertion |
| cli | `89fb848895` | fix: record Go flags set on the command line in flag.CommandLine | WEAK | red is only a compile failure, not a failing assertion |
| gin | `1bd0ecf2d3` | fix(context): load Keys under the mutex in Copy (#4854) | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| gin | `d8f2d588d7` | fix(engine): add default ReadHeaderTimeout to http.Server in Run metho | WEAK | red is only a compile failure, not a failing assertion; 1 untouched test(s) in the changed files fail on base and head alike (pre-existing, ignored): github.com/gin-gonic/gin::T... |
<!-- bench:end -->

Reproduce everything, or one row, or one case:

```bash
for r in click flask jinja werkzeug attrs httpx rich cobra chi cli gin; do bash bench/run.sh --repo $r --limit 10 --mutants; done
bash bench/run.sh --repo click --limit 10 --mutants
bash bench/run.sh --repo click --case c53d3732b98c
python3 bench/report.py --readme README.md   # rewrites the tables above from bench/results.json
```

Per-case receipts are in [`bench/receipts/`](bench/receipts/), raw numbers in [`bench/results.json`](bench/results.json), the method in [`bench/REPRODUCE.md`](bench/REPRODUCE.md).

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

Each step runs in a throwaway `git worktree`, so your checkout is never touched. "Changed tests" are the test functions the diff added or edited, decorators and parametrize rows included ([`noproof/changedtests.py`](noproof/changedtests.py)); if a change touches a helper, fixture or module-level code, every test in that file counts. An untouched test in a changed file that already fails on the base tree is reported as pre-existing instead of failing GREEN; an untouched test that passed on base and fails on head always counts. Verdicts:

| Verdict | Meaning | Gate |
|---|---|---|
| `PROVEN` | A test in the changed test files fails with a real assertion/error before the fix, passes after it, and no test that passed on base fails on head. | pass |
| `WEAK` | The red was only an import, collection or build error (the test could not even run without the fix), the base run timed out while head passed (a hang, but no single failing test), the runner only reports exit codes, or the regression check did not run. | blocked by default |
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

Where it lost in the benchmark above (all measured, receipts in `bench/receipts/`):

- **False `TAMPERED` on honest platform skips.** click `7eb57cff7c` and attrs `97f8d17565` add a real `@pytest.mark.skipif(...)` for one platform or Python version. noproof counts any net new skip marker in a test file, so both are blocked. A maintainer who wants this can list the file under `[tamper] allow`; we did not, and the table shows the cost.
- **It does not measure test strength.** 22 of 69 `empty-assert` mutants still come out `PROVEN`: the base code crashes or raises (ValueError, TypeError, AttributeError, a Go panic, a warning turned into an error) before any assertion is reached, so the test still fails before the fix and passes after it, or the check lives in a helper outside the changed lines (cobra's `checkStringContains`). In rich `31930ddc84` the mutant empties the edited `test_zwj`, but an untouched test in the same file, `test_split_graphemes`, fails on base and passes on head, and that also counts as proof. That is still a real fail-before/pass-after witness, but a weak test can pass the gate.
- **One `add-skip` mutant got through, and that verdict is correct.** In cobra `22b617914c` the fix itself removes a `t.Skip()`; the mutant puts it back, so the net skip count does not change, and a second changed test still fails on base and passes on head.
- **Go and compile errors.** 4 of the 6 `WEAK` cases are Go fixes whose new test does not compile against the old code (cobra `a97f9fd47b`, cli `c212c5ca4b` and `89fb848895`, gin `d8f2d588d7`). That is honest but cannot be told apart from a broken test.
- **The test machine matters.** gin's `TestUnixSocket` fails in our VM on base and head alike; noproof reports it as pre-existing and ignores it because the commit did not touch it. werkzeug `7326de64ea` (IPv6 scope logging) is `NO-PROOF` because its changed test fails on head in our VM. click `82f377c547` is `NO-PROOF` from a regression in `test_echo_via_pager`, a pager test the project has fixed for races before; we did not re-run it.
- **Bench environments are our choice, not the project's.** Old commits do not install with today's packages, so each Python case is set up from the repo's own `uv.lock` at that commit if it has one, else from PyPI as of the commit date (`uv --exclude-newer`), else from today's versions; the choice is recorded per case in `bench/results.json`. An earlier run with today's packages gave 10 `ENV-ERROR`s in flask and werkzeug alone; the table above has none. Each venv must import pytest or the next option is tried (jinja `8cc3a64fa6`: pytest 6.2 of 2021 does not load on Python 3.11, so it runs on 3.10).
- **Selection is literal.** "fix" in a subject also picks typo, lint, typing and revert commits; they stay in the table as `NO-PROOF`, which is the correct verdict for them.

## Related work

- [CounterProof](https://github.com/hippoley/CounterProof) runs a PR's tests on base and head as a witness, flags test and CI tampering, and ships a GitHub Action. It is the closest project. noproof differs in where it sits (a gate in front of the agent, before the PR exists), in adding a per-test regression comparison, and in replayable receipts.
- [attest](https://github.com/Master07/attest) (red/green/break with signed receipts) and [ai-fix-verifier](https://github.com/simplynadaf/ai-fix-verifier) (a deterministic test-first gate) explore the same idea.
- [anti-slop](https://github.com/peakoss/anti-slop) closes low-quality PRs from metadata, and git-ai tracks AI authorship line by line. Both are complementary.
- Research: SWT-Bench and "Beyond Fail-to-Pass" (arXiv 2607.19843) show that fail-to-pass tests can still be too loose to reject a wrong patch. noproof checks fail-to-pass and pass-to-pass; it does not measure test strength.

## License

MIT, see [LICENSE](LICENSE).

AI assistance: this project was prepared with Claude Code agents.
