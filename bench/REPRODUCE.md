# Reproducing the evidence tables

Requirements: Linux or macOS, git, Python 3.11+, Go 1.24+ for the Go rows,
network access for clones and test dependencies.
[uv](https://docs.astral.sh/uv/) is used when present, otherwise
`python -m venv` + pip.

These commands run other people's test suites. Use a container, VM or other
sandbox you are comfortable running untrusted code in.

```bash
git clone https://github.com/KemalG-u/noproof && cd noproof
for r in click flask jinja werkzeug attrs httpx rich cobra chi cli gin; do
  bash bench/run.sh --repo "$r" --limit 10 --mutants
done
python3 bench/report.py      # prints the README tables from bench/results.json
```

One repo: `bash bench/run.sh --repo click --limit 10 --mutants`.
One case: `bash bench/run.sh --repo click --case <sha-prefix> --mutants`.
Re-check a receipt (from the repository root, after the run that wrote it or
`bash bench/run.sh --repo click --case 07c909f23f` has built the case's venv):

```bash
python3 -m noproof replay bench/receipts/click/07c909f23f0f.json -C bench/work/click
# with NOPROOF_BENCH_DIR set, the clone is there instead:
python3 -m noproof replay bench/receipts/click/07c909f23f0f.json -C "$NOPROOF_BENCH_DIR/click"
```

Receipts carry no machine paths: the venv is `<venv>`, noproof's scratch dir
`<tmp>` and the home dir `~`. `replay` finds the venv by the name in
`runner.venv` in `$NOPROOF_VENVS`, `$NOPROOF_BENCH_DIR/venvs`,
`bench/work/venvs` or next to the clone; if it is not there it stops with
"Pass --python ..." instead of replaying with another interpreter.

## What happens

1. `bench/repos.json` names each upstream repo, the pinned SHA (the default
   branch head on 2026-11-30), the runner and, for Python, the test
   dependencies taken from the repo's own `tests` dependency group or
   requirements file. The repo is cloned into `bench/work/<repo>` (override
   with `NOPROOF_BENCH_DIR`) and checked out at the pinned SHA.
2. `bench/select.py` walks back from the pinned SHA (`git log --no-merges`)
   and keeps the first 10 commits with exactly one parent whose subject
   matches `fix|bug|regress` (word match, any case) and whose diff touches at
   least one test file and one source file. They go to `bench/cases.jsonl`.
   **No case is dropped after selection**: typo fixes, reverts and test-only
   tweaks stay in the table with whatever verdict they get.
3. Python cases get their own virtualenv, built in this order, first one that
   works (recorded per case as `env` in `results.json`):
   a. the repo's own `uv.lock` at the fix commit, exported with its `tests`
      group (the versions upstream CI used);
   b. the listed test dependencies as they were two days after the commit
      date (`uv pip install --exclude-newer`), on Python 3.11 for commits
      before 2024 and 3.12 after; for commits before 2022-10-24 (the
      Python 3.11 release) the same again on Python 3.10;
   c. today's versions on Python 3.12.
   A venv in which `import pytest` fails counts as a failed option, and the
   reason is kept as `fallback_reason`.
   `install_self` installs the fix commit itself (from `git archive`;
   `nodeps`: only for its metadata; `deps`: with its runtime dependencies).
   The code under test
   always comes from the worktree, because noproof puts `<worktree>/src` and
   `<worktree>` first on `PYTHONPATH`; a red step that fails at all is
   evidence of that, since the pinned checkout already contains every fix.
   Go cases use the `go` toolchain on PATH and the module proxy.
4. `noproof prove --base <parent> --head <fix>` runs red (twice when a test
   flips from fail to pass), green and regression and writes
   `bench/receipts/<repo>/<sha>.json` and `.md`. pytest runs with its cache
   in the scratch dir (`-o cache_dir=...`), because pytest-xprocess
   (werkzeug's dev-server tests) needs `config.cache`.
5. With `--mutants`, each PROVEN case is turned into four synthetic bad PRs
   by `bench/mutants.py` (drop-test, drop-fix, empty-assert, add-skip; see
   the docstring there for exactly what each one changes). Each is proven
   against the same parent; receipts go to `bench/receipts/<repo>/mutants/`.
   A mutant that cannot be built (no assertion found in the added test code,
   proving test function not found) is counted as not applicable, never as
   blocked. "Blocked" means WEAK, NO-PROOF or TAMPERED; a mutant that ends
   in ENV-ERROR is reported as not measured, neither blocked nor through.
   Mutant commits are unreferenced objects in the local clone.
6. `bench/results.json` gets one entry per repo: summary line, mutant totals,
   and per case the verdict, reasons, proving tests, timings and the
   installed packages (`deps`).

Timings (`prove_s`) are wall-clock for the test runs including worktree
setup, not virtualenv creation (`setup_s`), measured on a shared 20-core
Linux VM; they move with load. Verdicts can drift if upstream dependencies
release breaking versions; `deps` records what was used.
