# Reproducing the evidence table

Requirements: Linux or macOS, git, Python 3.11+, network access for the
clone and test dependencies. [uv](https://docs.astral.sh/uv/) is used when
present, otherwise `python -m venv` + pip.

These commands run other people's test suites. Use a container, VM or
other sandbox you are comfortable running untrusted code in.

```bash
git clone https://github.com/KemalG-u/noproof && cd noproof
bash bench/run.sh --repo click --limit 3
```

What happens:

1. `bench/repos.json` names the upstream repo, the pinned SHA, the runner and
   the test dependencies. The repo is cloned into `bench/work/<repo>` (override
   with `NOPROOF_BENCH_DIR`) and checked out at the pinned SHA.
2. `bench/select.py` walks back from the pinned SHA (`git log --no-merges`),
   keeping commits with exactly one parent whose subject matches
   `fix|bug|regress` and whose diff touches at least one test file and one
   source file. The first matches go to `bench/cases.jsonl`. No case is
   picked or dropped by hand.
3. Each case gets its own virtualenv with only the listed test dependencies
   (plus, for `install_self`, the pinned package installed without
   dependencies so its metadata exists). The code under test always comes
   from the worktree: noproof puts `<worktree>/src` first on `PYTHONPATH`.
   The red step failing at all is itself evidence of that, since the pinned
   checkout already contains every fix.
4. `noproof prove --base <parent> --head <fix>` runs red, green and
   regression and writes `bench/receipts/<repo>/<sha>.json` and `.md`.
5. `bench/results.json` gets one entry per repo: the summary line, and per
   case the verdict, reasons, proving tests, timings and installed packages.

Re-run a single case: `bash bench/run.sh --repo click --case <sha-prefix>`.
Re-check a receipt against the clone:
`python3 -m noproof replay bench/receipts/click/<sha>.json -C bench/work/click`.

Timings (`prove_s`) cover the three test runs including worktree setup, not
virtualenv creation (`setup_s`). Results can drift if upstream test
dependencies release breaking versions; `deps` in `results.json` records the
exact versions used.
