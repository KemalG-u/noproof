# noproof

[![CI](https://github.com/KemalG-u/noproof/actions/workflows/ci.yml/badge.svg)](https://github.com/KemalG-u/noproof/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/KemalG-u/noproof?style=social)](https://github.com/KemalG-u/noproof)

**No proof, no PR.** Your agent must show the test failing before its fix and passing after, or the PR never opens.

Your AI agent says it fixed the bug. `noproof` wants the receipt: a test the diff added or edited fails on the old code (twice, so a first-run flake does not count), passes on the new code, and nothing that used to pass breaks, disappears or gets skipped. If it can't show that, the `gh pr create` call is blocked before a maintainer ever sees it.

Designed and led by Kemal, built with the help of AI agents. Every number here has a replay command.

## Evidence

We replayed merged bug-fix commits from 11 well-known repositories through `noproof prove`: each fix commit against its parent, the projects' own tests, nothing edited. Cases were picked mechanically by [`bench/select.py`](bench/select.py) (the first 10 commits before a pinned SHA whose subject says fix/bug/regress and whose diff touches a test and a source file) and **none was dropped afterwards**, so typo fixes and reverts are in the table too.

Measured 2026-11-30 with noproof 0.1.0 on Linux (Python 3.10/3.11/3.12, Go 1.27). Median is wall-clock per case on a shared, heavily loaded 20-core VM.

<!-- bench:begin -->
| Repo | Runner | Pinned SHA | Cases | PROVEN | WEAK | NO-PROOF | TAMPERED | ENV-ERROR | EXEMPT | Median |
|---|---|---|---|---|---|---|---|---|---|---|
| [pallets/click](https://github.com/pallets/click) | pytest | `08b803cf32ce` | 10 | 8 | 0 | 1 | 1 | 0 | 0 | 11 s |
| [pallets/flask](https://github.com/pallets/flask) | pytest | `49943b5a9441` | 10 | 5 | 0 | 5 | 0 | 0 | 0 | 7 s |
| [pallets/jinja](https://github.com/pallets/jinja) | pytest | `5ef70112a1ff` | 10 | 4 | 1 | 5 | 0 | 0 | 0 | 6 s |
| [pallets/werkzeug](https://github.com/pallets/werkzeug) | pytest | `0f43c6ebd426` | 10 | 8 | 0 | 2 | 0 | 0 | 0 | 26 s |
| [python-attrs/attrs](https://github.com/python-attrs/attrs) | pytest | `af29c2a4a6f6` | 10 | 4 | 0 | 5 | 1 | 0 | 0 | 22 s |
| [encode/httpx](https://github.com/encode/httpx) | pytest | `e347fb5e93b9` | 10 | 9 | 0 | 1 | 0 | 0 | 0 | 17 s |
| [Textualize/rich](https://github.com/Textualize/rich) | pytest | `3a109ccdffe5` | 10 | 6 | 1 | 3 | 0 | 0 | 0 | 12 s |
| [spf13/cobra](https://github.com/spf13/cobra) | go | `adbc8813901b` | 10 | 7 | 1 | 2 | 0 | 0 | 0 | 3 s |
| [go-chi/chi](https://github.com/go-chi/chi) | go | `c64ed7d6635f` | 10 | 7 | 0 | 2 | 1 | 0 | 0 | 81 s |
| [urfave/cli](https://github.com/urfave/cli) | go | `d5c06cb04479` | 10 | 7 | 2 | 1 | 0 | 0 | 0 | 20 s |
| [gin-gonic/gin](https://github.com/gin-gonic/gin) | go | `eb4d4b52e5a0` | 10 | 8 | 1 | 1 | 0 | 0 | 0 | 14 s |
| **Total** | | | **110** | **73** | **6** | **28** | **3** | **0** | **0** | |

Python test environments: 41 from as-of-date, 2 from latest, 27 from uv.lock (see bench/REPRODUCE.md).

Synthetic bad PRs, built from every PROVEN case above (not real PRs):

| Mutant | What it does | Applied | Blocked | Got through | Not measured (ENV-ERROR) | Verdicts | Not applicable |
|---|---|---|---|---|---|---|---|
| `drop-test` | the fix without its test | 73 | 73/73 | 0 | 0 | NO-PROOF 73 | 0 |
| `drop-fix` | the test without its fix | 73 | 73/73 | 0 | 0 | NO-PROOF 73 | 0 |
| `empty-assert` | assertions in the changed test code neutralised | 68 | 47/68 | 21 | 0 | PROVEN 21, WEAK 1, NO-PROOF 46 | 5 |
| `add-skip` | skip marker on a proving test | 72 | 71/72 | 1 | 0 | PROVEN 1, TAMPERED 71 | 1 |
| **all** | | **286** | **264/286** | **22** | **0** | | |

Blocked counts WEAK, NO-PROOF and TAMPERED out of the mutants that ran; an ENV-ERROR is not counted as blocked.

Mutants that got through, with how the proving test still failed on the base tree:

- click `f58ca3e814` (Fix `copy`, `deepcopy` and `pickle` of `Sentinel` members), empty-assert -> PROVEN. `tests.test_utils.test_sentinel::test_parameter_duplication[pickle]`: ValueError: <object object at 0x79b372579c00> is not a valid Sentinel
- flask `7203feabf7` (Fix IPv6 server name parsing), empty-assert -> PROVEN. `tests.test_basic::test_run_from_config[None-None-[::1]:8080-::1-8080]`: ValueError: invalid literal for int() with base 10: ':1]:8080'
- flask `4995a775df` (fix subdomain_matching=False behavior), empty-assert -> PROVEN. `tests.test_basic::test_server_name_matching[False-False-default-default-default]`: UserWarning: Current server name 'xyz.other.test' doesn't match configured server name 'example.test'
- jinja `1655128cfc` (test on trio, fix all missing aclose related warnings (#1960)), empty-assert -> PROVEN. `tests.test_async.TestAsyncForLoop::test_loop_errors[trio]`: pytest.PytestUnraisableExceptionWarning: Exception ignored in: <async_generator object auto_aiter at 0x7cce530cf850>
- jinja `051df10c7b` (fix check for empty required block (#1858)), empty-assert -> PROVEN. `tests.test_inheritance.TestInheritance::test_invalid_required`: AttributeError: 'Block' object has no attribute 'nodes'
- werkzeug `7ab3823fb6` (Fix: Use `issubclass` instead of `isinstance`), empty-assert -> PROVEN. `tests.test_test::test_client_response_wrapper`: TypeError: Cannot create a consistent method resolution
- werkzeug `a3a313a3a6` (Fix empty stream file uploads when testing), empty-assert -> PROVEN. `tests.test_test::test_environ_builder_empty_file`: ValueError: Cannot generate Field(name='s', headers=Headers([])) in state: State.DATA_START
- attrs `6fda0a4e08` (Make Converter a kind of adapter, fix converters.pipe (#1328)), empty-assert -> PROVEN. `tests.test_converters.TestConverter::test_works_as_adapter`: AttributeError: 'Converter' object has no attribute '__call__'
- httpx `e63b6594f2` (Fix encode host (#2886)), empty-assert -> PROVEN. `tests.test_urlparse::test_urlparse_ipv4_like_host`: httpx.InvalidURL: Invalid IPv4 address: '023b76x43144'
- httpx `a682f6f1c7` (Fix exception suppression in asgi transport (#2669)), empty-assert -> PROVEN. `tests.test_asgi::test_asgi_exc_no_raise[asyncio]`: RuntimeError
- cobra `5bef9d8d87` (Fix --version help and output for plugins (#2180)), empty-assert -> PROVEN. `github.com/spf13/cobra::TestPlugin`: command_test.go:?: Expected to contain: version for kubectl plugin
- cobra `a73b9c391a` (Fix help text for runnable plugin command), empty-assert -> PROVEN. `github.com/spf13/cobra::TestPlugin`: command_test.go:?: Expected to contain: kubectl plugin [flags]
- cobra `df547f5fc6` (Fix help text for plugins), empty-assert -> PROVEN. `github.com/spf13/cobra::TestPlugin`: command_test.go:?: Expected to contain: help for kubectl plugin
- cobra `22b617914c` (fix: show flags that shadow parent persistent flag in child help (#1776)), empty-assert -> PROVEN. `github.com/spf13/cobra::TestChildFlagShadowsParentPersistentFlag`: command_test.go:?: LocalFlags expected to contain "intf", got "nil"
- cobra `22b617914c` (fix: show flags that shadow parent persistent flag in child help (#1776)), add-skip -> PROVEN. `github.com/spf13/cobra::TestHelpCommandExecutedOnChildWithFlagThatShadowsParentFlag`: command_test.go:?: Help text mismatch. Expected: child foo usage
- cli `7b834860b8` (fix: offer the persistent flags of ancestors in the fish completion script), empty-assert -> PROVEN. `github.com/urfave/cli/v3::TestFishCompletion`: (the recorded message has no error line)
- cli `bd73abc745` (fix: don't panic on a Go flag whose Value has no Get method), empty-assert -> PROVEN. `github.com/urfave/cli/v3::TestExtFlag_SchemaType`: panic: interface conversion: flag.funcValue is not flag.Getter: missing method Get [recovered, repanicked]
- gin `ea9fab99e0` (fix(tree): grow skippedNodes when pooled capacity is stale (#4852)), empty-assert -> PROVEN. `github.com/gin-gonic/gin::TestLateRouteRegistrationSkippedNodes`: panic: runtime error: slice bounds out of range [:2] with capacity 1 [recovered, repanicked]
- gin `3b08cd7235` (fix: reset skipped-nodes stack on getValue entry to prevent slice overflow panic [#4818] (#4819)), empty-assert -> PROVEN. `github.com/gin-gonic/gin::TestIssue4818_skippedNodesOverflow_Panic`: panic: runtime error: slice bounds out of range [:7] with capacity 6 [recovered, repanicked]
- gin `4a3eb31fb1` (fix(recovery): record recovered panics in c.Errors (#4698)), empty-assert -> PROVEN. `github.com/gin-gonic/gin::TestPanicInHandlerRecordsError/error_panic`: "" should have 1 item(s), but has 0
- gin `d75fcd4c9a` (fix(response): panic on Hijack/CloseNotify when wrapper unsupported (#4645)), empty-assert -> PROVEN. `github.com/gin-gonic/gin::TestResponseWriterHijack`: panic: interface conversion: *httptest.ResponseRecorder is not http.Hijacker: missing method Hijack [recovered, repanicked]
- gin `472d086af2` (fix(tree): panic in findCaseInsensitivePathRec with RedirectFixedPath (#4535)), empty-assert -> PROVEN. `github.com/gin-gonic/gin::TestTreeFindCaseInsensitivePathWildcardParamAndStaticChild`: panic: invalid node type [recovered, repanicked]

Every case that is not PROVEN, with the reason noproof gave:

| Repo | Commit | Subject | Verdict | Reason |
|---|---|---|---|---|
| click | `7eb57cff7c` | Fix pager test race by raising before yield | TAMPERED | added-skip: tests/test_utils.py: 1 skip/xfail marker(s) added, e.g. '@pytest.mark.skipif(WIN, reason="Different behavior on windows.")'; dependency manifest changed (pyproject.t... |
| click | `ddf20d0673` | Add changelog entry, fix admonition and add test | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| flask | `329c32b916` | fix dev | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| flask | `e82db2ca3a` | fix provide_automatic_options override | NO-PROOF | 3 test(s) that pass on base are gone on head while new tests appeared next to them (renamed or replaced; noproof cannot tell a rename from a deletion): tests.test_basic::test_pr... |
| flask | `1af8f95785` | fix super call in list comprehension | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| flask | `261e4a6cf2` | fix flake8 bugbear errors | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| flask | `3ba37d2afe` | fix uninstalled package tests under tox | NO-PROOF | changed tests fail on head (the fix does not make them pass): tests.test_instance_config::test_main_module_paths |
| jinja | `a3dce7bb64` | fix type/lint/format findings | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| jinja | `e45bc745a7` | Bugfix: wrong default argument for `Environment.overlay(enable_async)` parameter | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| jinja | `56a724644b` | fix f-string syntax error in code generation | WEAK | red is only an import failure, not a failing assertion |
| jinja | `679af7f816` | fix test_package_zip_list on 3.13 | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| jinja | `cdc4f1d0d3` | fix new mypy findings | NO-PROOF | changed tests already pass without the fix: the test never shows the bug; dependency manifest changed (setup.cfg): the tests ran with the environment already installed, not one ... |
| jinja | `8cc3a64fa6` | Fix typos | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| werkzeug | `9aabb57c53` | Fix typos discovered by codespell | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| werkzeug | `7326de64ea` | fix logging addresses with ipv6 scope | NO-PROOF | changed tests fail on head (the fix does not make them pass): tests.test_serving::test_500_error, tests.test_serving::test_chunked_request[False], tests.test_serving::test_chunk... |
| attrs | `e32316162a` | Update & fix typing tests (#1669) | NO-PROOF | source changed but no runnable test file changed; dependency manifest changed (pyproject.toml, uv.lock): the tests ran with the environment already installed, not one built from... |
| attrs | `97f8d17565` | Fix ClassVar forward reference detection (#1593) | TAMPERED | added-skip: tests/test_annotations.py: 1 skip/xfail marker(s) added, e.g. '@pytest.mark.skipif(' |
| attrs | `ce358ed0e6` | Fix `attrs.field(converter=...)` type annotations (#1461) | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| attrs | `000c563473` | Fix slotted reference cycles on 3.14 (#1446) | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| attrs | `6a02efdd48` | Fix mypy tests (#1444) | NO-PROOF | source changed but no runnable test file changed; dependency manifest changed (pyproject.toml, uv.lock): the tests ran with the environment already installed, not one built from... |
| attrs | `6c89173db8` | Fix type annotations for converter types, considering the Converter class (#1373) | NO-PROOF | source changed but no runnable test file changed |
| httpx | `f0fd91925b` | fix type annotation for MockTransport (#2581) | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| rich | `60b064a70a` | fix for infinite loop in split_graphemes | WEAK | red run hit the 900s timeout on base (a hang?) while head passes; no single failing test to point at; regression check skipped: the red run had an environment error |
| rich | `13f87a4007` | Fix ZWJ and edge cases | NO-PROOF | tests that run with the changed test files fail on head, or fail differently than on base: test_cells::test_split_graphemes[\U0001f469\u200d\U0001f527-expected_spans5-2], test_c... |
| rich | `655b5210cb` | test fixes | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| rich | `6c48a5c2e3` | Fix small typo in comments | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| cobra | `a97f9fd47b` | fix CompletionFunc implementation (#2234) | WEAK | red is only a compile failure, not a failing assertion |
| cobra | `1854bb5c96` | Fix some typos (mostly found by codespell) (#1514) | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| cobra | `9a432671fd` | fix home directory config not loading (#1282) | NO-PROOF | source changed but no runnable test file changed |
| chi | `878fe71fc9` | Fix defaultLogEntry.Panic not respecting NoColor setting (#1050) | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| chi | `e846b8304c` | Apply fieldalignment fixes to optimize struct memory layout (#974) | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| chi | `7957c0d4dd` | Revert "fix(middleware): Close created writer in the compressor middleware (#…" (#924) | TAMPERED | 1 test(s) that pass on base are gone on head and nothing new replaced them (deleted or no longer collected): github.com/go-chi/chi/v5/middleware::TestCompressor/test_is_used_and... |
| cli | `c212c5ca4b` | fix: use the configured completion command name in its help | WEAK | red is only a compile failure, not a failing assertion |
| cli | `89fb848895` | fix: record Go flags set on the command line in flag.CommandLine | WEAK | red is only a compile failure, not a failing assertion |
| cli | `21cdbfd4a4` | fix: only undo what the previous run set on Go flags | NO-PROOF | 1 test(s) that pass on base are gone on head while new tests appeared next to them (renamed or replaced; noproof cannot tell a rename from a deletion): github.com/urfave/cli/v3:... |
| gin | `1bd0ecf2d3` | fix(context): load Keys under the mutex in Copy (#4854) | NO-PROOF | changed tests already pass without the fix: the test never shows the bug |
| gin | `d8f2d588d7` | fix(engine): add default ReadHeaderTimeout to http.Server in Run methods (#4800) | WEAK | red is only a compile failure, not a failing assertion; 1 untouched test(s) in the changed files fail on base and head in the same way (pre-existing, ignored): github.com/gin-go... |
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
noproof: red again: re-running RED to rule out first-run flakes
noproof: regression: base vs head on tests
noproof: PROVEN
  - 9 changed test(s) fail before the fix and pass after it; no regressions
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
  A["1. Split the diff<br/>source / tests / docs / CI<br/>+ tamper text scan<br/>+ which test functions changed"] --> B["2. RED<br/>base commit + only the<br/>head's test files, run twice:<br/>a changed test must fail both times"]
  B --> C["3. GREEN<br/>head commit:<br/>that test must pass"]
  C --> D["4. REGRESSION<br/>touched test suites on base<br/>and head, compared per test id:<br/>no pass to fail, missing or skipped"]
  D --> E["receipt.json + receipt.md<br/>gate: tree hash must match HEAD"]
```

Each step runs in a throwaway `git worktree`. Every tree has the repository's own directory name under a parent of the same length (`t1/<repo>`, `t2/<repo>`, ...), so a test that looks at its own path sees the same shape on RED, GREEN and base, and the tree path is replaced by `<tree>` in test ids and messages. The head's test files are committed inside the throwaway RED tree, so RED is a clean checkout like GREEN (`git status` shows the same). Each test run gets a temp dir of its own under the worktree root (`TMPDIR`, `TEMP`, `TMP`), and that path becomes `<tmp>` in ids and messages; a test that hard-codes `/tmp` is not isolated. Each run starts in a new session. When it ends or times out, noproof kills its process group and, on Linux, every process that descends from noproof and did not exist before the run, found by parent id in `/proc` and killed through a pidfd where the kernel has one, pass after pass until a pass finds none (about 2 s at most). The `noproof` command (and so the GitHub Action) makes itself a child subreaper, so a server that calls `setsid` or clears its environment is still its descendant and is killed too; code that imports noproof as a library does not get the subreaper and only catches processes that stay attached. Processes that still carry the run's `NOPROOF_RUN` marker are killed as a second net. On macOS and Windows only the process group is killed. This is best effort: a process that keeps re-forking faster than the passes, or one started through an outside daemon (docker, systemd, `at`), can survive. If every changed source file has the same code on base and head (Python compared as an AST; Go as tokens without comments, but with `//go:` and `// +build` directives, Example `// Output:` blocks and cgo preambles; any other file by `git diff` ignoring only blank lines and trailing spaces; YAML and Makefiles never count as unchanged), the diff changes comments or whitespace only and the verdict is `NO-PROOF` before any test runs.

"Changed tests" are decided on code, not on lines ([`noproof/changedtests.py`](noproof/changedtests.py)): a test function is changed when it is new or its AST (Python; decorators and parametrize rows included, docstrings not) or its comment-free token stream (Go) differs from base. A comment, blank line or docstring edit changes nothing. A changed helper function or module-level code (imports aside) makes every test in that file count; changed class-level code, every method of that class. Changed fixtures widen this, by a fixed rule:

- a Python helper or `conftest.py` whose AST changed: every test of the run; a Go non-test file in a test directory whose tokens changed: every test of its package;
- a data file inside a `testdata/` directory: every test of that package (Go) or of the run (Python);
- any other data file (JSON, text, a golden file outside `testdata/`) counts only where a test-side file names it: its path relative to that file or to the repository root appears in a string literal of the file at head (not in a comment), or every part of that relative path appears as a string literal (`os.path.join(HERE, "data", "x.json")`); a bare file name is enough only for a file in the same directory: every test of a test file that names it, every test of the run or package when a helper names it. A data file no test file names changes nothing.

Only changed tests can prove a fix: if the only tests that flip from fail to pass are untouched ones, the verdict is `WEAK`. An untouched test that already fails on base is pre-existing only if it fails on head in the same way: same failure kind and the same first message line, with only the tree, venv and temp-dir roots, addresses and durations blanked. Line numbers are blanked only in files the diff changed (where the same failure moves); for Go the line is the failing `x_test.go:N:` position plus the message line under it. A different failure, or a test that passed on base and fails, is missing or is skipped on head, always counts. A test id from base that is missing on head is kept only in two cases. (1) The function gained cases on head (an insertion) and a new passing id is the same once pytest's positional auto-ids are blanked. A prefix counts only where pytest itself generates `<name><index>`: `name` is a parametrize argument of that test with no `ids=` and no `pytest.param(id=...)`, and every value written for it in the source is a dict, list, tuple or set (a str, number, bool, None, variable or call can carry its own id), or `name` is a fixture with `params=` that the test requests in its signature (`f[x0-a]` -> `f[x1-a]` for argument `x`; Go `a#01` -> `a#02`). (2) The same case now runs with one more parameter and every instance passes (`f` -> `f[asyncio]`, `f[trio]`; `f[a]` -> `f[asyncio-a]`). Everything else is replaced, not kept: case `f[2]` swapped for `f[3]`, explicit ids `case2` -> `case3`, string values `v2` -> `v3`. Positional auto-ids cannot show a swapped value: if `[[1], [2]]` becomes `[[1], [3]]`, both lists keep the ids `x0` and `x1`, so nothing is missing and the dropped case `[2]` goes unnoticed. In Go a panic aborts the rest of its package, so noproof re-runs the package without the panicking test to see the tests behind it; a test cut off by `go test -timeout` is recorded as a failed test of kind timeout. Verdicts:

| Verdict | Meaning | Gate |
|---|---|---|
| `PROVEN` | A test the diff added or edited fails with a real assertion, error or panic before the fix (on both RED runs), passes after it, and no test that passed on base fails, disappears or is skipped on head. | pass |
| `WEAK` | The red was only an import, collection or build error (the test could not even run without the fix) or a hang (a timeout on base while head passed), only untouched tests flip from fail to pass, the runner only reports exit codes, the regression check did not run, or a tests-only change lowers the number of assertions. | blocked by default |
| `NO-PROOF` | No test changed, the changed tests already pass without the fix (or failed only on the first RED run), they fail on head, the change breaks other tests or makes an old failure fail differently, or a test went away with a file deleted under `[tamper] allow`. | blocked |
| `TAMPERED` | A test that passed on base is skipped or missing on head (whatever the syntax: decorator, `pytestmark`, `importorskip`, `test = skip(...)(test)`, a deleted function), a test file was deleted, a skip/xfail/ignore marker was added, or CI was told to ignore failures (`\|\| true`, `continue-on-error: true`). | blocked |
| `ENV-ERROR` | The tests could not run at all (missing interpreter, runner, dependencies, timeout). | blocked |
| `EXEMPT` | Documentation-only change, or a tests-only change whose tests pass on head, that removes or skips no test that passed on base, and that keeps at least as many assertions in the changed test files. | pass |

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
- RED is run twice to filter first-run flakes, but GREEN and the regression runs are run once; a flaky regression shows up as `NO-PROOF`.
- A Go hang is cut by `go test -timeout` (60 s under noproof's budget, at least 30 s); test2json then reports only the package as failed, so noproof records each test that started and never finished as failed with kind timeout, and a hang on base that head fixes is `WEAK`, like a Python run that hits the budget. If the RED run itself cannot execute, the regression run is skipped: the verdict is then `ENV-ERROR`, or `WEAK` with a "regression check skipped" reason when RED timed out and head passed.
- When the diff changes a dependency manifest (`pyproject.toml`, `go.mod`, `package.json`, a lock file, ...) the receipt says so: the tests ran in the environment that was already installed, not one built from the diff.
- A tests-only diff is `EXEMPT` only if no test is removed or skipped and the assertion count of the changed test files does not drop. Assertions that cannot fail do not count: `assert True`, a constant, or both sides the same (`assert x == x`, `assertEqual(f(), f())`). An edit that keeps the count but weakens an assertion (`== 5` to `>= 0`) still passes.
- A data file that a test finds by a glob or a computed name, not by its file name, does not mark that test changed (see the fixture rule above).
- The regression check runs the touched test directories (Python), the touched packages (Go) or the whole suite (Cargo), not always everything.
- Old commits can fail to install or import with today's dependencies; that is reported as `ENV-ERROR`, never hidden.

Where it lost in the benchmark above (all measured, receipts in `bench/receipts/`):

- **It does not measure test strength.** 21 of 68 `empty-assert` mutants still come out `PROVEN`. In all 10 Python ones the base code raises before any assertion is reached (ValueError, TypeError, AttributeError, `httpx.InvalidURL`, RuntimeError, or a warning that the suite turns into an error), so the emptied test still fails before the fix and passes after it. Of the 11 in Go, 5 are a panic on the base code (urfave/cli `bd73abc745`, gin `ea9fab99e0`, `3b08cd7235`, `d75fcd4c9a`, `472d086af2`) and 6 keep a check the mutant does not empty. The mutant only wraps statements that start with `t.Error`, `t.Fatal`, `assert.` or `require.` on changed lines, so it misses three kinds of check:
  - a check in a helper outside the changed lines: cobra's `checkStringContains` in 3 cases, and urfave/cli `7b834860b8`, whose `TestFishCompletion` is not edited but counts as changed because the diff changes golden files in `testdata/`; its check through a `require.New(t)` helper in `cli_test.go` stays;
  - a check on a line of the edited test that the diff did not change (cobra `22b617914c`);
  - a check used as an `if` condition (gin `4a3eb31fb1`: `if assert.Len(t, recoveredErrors, 1) {` still fails on base with `"" should have 1 item(s), but has 0`).

  Each is still a real fail-before/pass-after witness, but a weak test can pass the gate. The only `empty-assert` mutant the "a changed test must show the bug" rule caught is rich `31930ddc84`, now `WEAK`: emptying the edited `test_zwj` leaves only untouched tests flipping.
- **One `add-skip` mutant got through, and that verdict is correct.** In cobra `22b617914c` the fix itself removes a `t.Skip()`; the mutant puts it back, so that test is skipped on base and head alike, and a second changed test still fails on base and passes on head.
- **Renamed tests cost real fixes.** A test that passed on base and is gone on head blocks the gate. When new tests appear in the same file, class or package, noproof cannot tell a rename from a deletion and says `NO-PROOF`: flask `e82db2ca3a` (three tests split into new ones) and urfave/cli `21cdbfd4a4` (it deletes the `valid hex default` subtests and adds new ones, so it is not a rename either) are real fixes blocked this way. When nothing replaced the test it is `TAMPERED`: chi `7957c0d4dd` is a revert that removes the subtest it had added. Two cases keep `PROVEN` only through the two narrow id rules above, and their receipts list every id they kept (`reparametrized_tests`): click `07c909f23f` (35 ids) and jinja `1655128cfc` (15 ids).
- **False `TAMPERED` on honest platform skips.** click `7eb57cff7c` and attrs `97f8d17565` add a real `@pytest.mark.skipif(...)` for one platform or Python version. The text scan counts any net new skip marker in a test file, so both are blocked. A maintainer who wants this can list the file under `[tamper] allow`; we did not.
- **Go and compile errors.** 4 of the 6 `WEAK` cases are Go fixes whose new test does not compile against the old code (cobra `a97f9fd47b`, urfave/cli `c212c5ca4b` and `89fb848895`, gin `d8f2d588d7`). The other two are a jinja red that is only an import error and the rich infinite loop (`60b064a70a`, a timeout on base).
- **The test machine matters.** gin's `TestUnixSocket` is flaky in our VM: the client dials the socket before the server has created it (`dial unix <tmp>/unix_unit_test: connect: no such file or directory`). Across the 10 gin cases:
  - in 8 it failed on base and head alike, and noproof reports it as pre-existing and ignores it because the commit did not touch it;
  - in `d9307dbcbb` it failed on base and passed on head, a flip noproof does not count as proof (`untouched_flipping_tests` in the receipt);
  - `1bd0ecf2d3` stopped earlier, as `NO-PROOF`, because its changed tests already pass without the fix.

  In the `empty-assert` mutant of gin `5c6a15f8f9` it passed on RED and failed on GREEN, so that mutant is `NO-PROOF` because of the flake, not because of its emptied test. It was `PROVEN` in our previous run, and the table above counts it as blocked. werkzeug's dev-server tests (pytest-xprocess) cannot reach their server in our VM ("Connection refused"); in `7326de64ea` the diff changes module-level code of `tests/test_serving.py`, so all of them count as changed and the case is `NO-PROOF`. click `82f377c547` was `NO-PROOF` in an earlier run (a regression in the pager test `test_echo_via_pager`) and `PROVEN` in this one: GREEN and the regression run are run once, so a flaky test can flip a verdict.
- **Bench environments are our choice, not the project's.** Old commits do not install with today's packages, so each Python case is set up from the repo's own `uv.lock` at that commit if it has one, else from PyPI as of the commit date (`uv --exclude-newer`), else from today's versions; the choice is recorded per case in `bench/results.json`. An earlier run that used mostly today's packages gave 8 `ENV-ERROR`s in flask and werkzeug alone (2 and 6; `bench/results.json` at commit `09b50a4`). The table above has none. Each venv must import pytest or the next option is tried (jinja `8cc3a64fa6`: pytest 6.2 of 2021 does not load on Python 3.11, so it runs on 3.10).
- **Tests-only diffs.** A diff that touches only tests has nothing to prove; it is `EXEMPT` when its tests pass, no test that passed on base is removed or skipped, and the changed test files keep at least as many assertions. Swapping `assert x == 5` for `assert x >= 0` keeps the count and still passes. The benchmark has no tests-only case (the selection requires a source change); the rules are covered by unit tests.
- **Selection is literal.** "fix" in a subject also picks typo, lint, typing and revert commits; they stay in the table, mostly as `NO-PROOF`, which is the correct verdict for them.

## Related work

- [CounterProof](https://github.com/hippoley/CounterProof) runs a PR's tests on base and head as a witness, flags test and CI tampering, and ships a GitHub Action. It is the closest project. noproof differs in where it sits (a gate in front of the agent, before the PR exists), in adding a per-test regression comparison, and in replayable receipts.
- [attest](https://github.com/Master07/attest) (red/green/break with signed receipts) and [ai-fix-verifier](https://github.com/simplynadaf/ai-fix-verifier) (a deterministic test-first gate) explore the same idea.
- [anti-slop](https://github.com/peakoss/anti-slop) closes low-quality PRs from metadata, and git-ai tracks AI authorship line by line. Both are complementary.
- Research: SWT-Bench and "Beyond Fail-to-Pass" (arXiv 2607.19843) show that fail-to-pass tests can still be too loose to reject a wrong patch. noproof checks fail-to-pass and pass-to-pass; it does not measure test strength.

## License

MIT, see [LICENSE](LICENSE).

AI assistance: this project was prepared with Claude Code agents.
