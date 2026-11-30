"""`noproof prove`: build the trees, run the tests, decide, write a receipt."""

from __future__ import annotations

import fnmatch
import os
import re
import time
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from noproof import changedtests, diffclass, gitutil
from noproof import receipt as rc
from noproof.config import Config
from noproof.runners import Context, RUNNER_NAMES, RunResult, TestResult, detect, get_runner
from noproof.verdict import Decision, compare_regression, decide_runs
from noproof.worktree import Worktrees


@dataclass
class ProveOptions:
    base: str | None = None
    head: str = "HEAD"
    runner: str | None = None
    python: str | None = None
    cmd: str | None = None
    regression: bool | None = None
    keep: bool = False


MANIFESTS = {
    "pyproject.toml", "setup.py", "setup.cfg", "requirements.txt", "uv.lock", "poetry.lock", "Pipfile",
    "Pipfile.lock", "go.mod", "go.sum", "Cargo.toml", "Cargo.lock", "package.json", "package-lock.json",
    "pnpm-lock.yaml", "yarn.lock", "bun.lockb",
}


def _normalize(run: RunResult, tree: Path, venv: str | None = None, moved: set[str] = frozenset()) -> RunResult:
    """Blank what differs between the trees and nothing else.

    - the worktree path becomes ``<tree>`` in ids and messages, also when
      pytest cut it short (every tree is ``<root>/t<n>/<repo>``, so the cut
      form still starts with ``<root>/t<n>``);
    - each run's own temp dir (``<root>/x...``, see run_process) becomes
      ``<tmp>``;
    - the interpreter's environment root becomes ``<venv>``;
    - line numbers become ``?`` only in files the diff changed (``moved``),
      where the same failure moves to another line; in every other file a
      different line is a different failure.
    """
    reps = []
    for t in {str(tree), os.path.realpath(tree)}:
        reps.append((re.compile(re.escape(str(Path(t).parent.parent)) + r"/x[a-z0-9_]{8}(?![\w-])"), "<tmp>"))
        reps.append((re.compile(re.escape(t) + r"(?![\w-])"), "<tree>"))
        reps.append((re.compile(re.escape(str(Path(t).parent.parent)) + r"/t\d+(?:/[\w.-]*)?"), "<tree>"))
    if venv:
        for v in {venv, os.path.realpath(venv)}:
            reps.append((re.compile(re.escape(v) + r"(?![\w-])"), "<venv>"))
    if moved:
        names = "|".join(re.escape(m) for m in sorted(moved, key=len, reverse=True))
        reps.append((re.compile(r"\b(" + names + r')(:|", line )\d+'), r"\1\2?"))

    def fix(text: str) -> str:
        for rx, rep in reps:
            text = rx.sub(rep, text)
        return text
    run.tests = {fix(t): TestResult(v.status, v.kind, fix(v.message or "")) for t, v in run.tests.items()}
    return run


def _go_module(repo: Path, head: str) -> str | None:
    raw = gitutil.show_file(repo, head, "go.mod")
    if raw is None:
        return None
    for line in raw.decode("utf-8", "replace").splitlines():
        if line.startswith("module "):
            return line.split()[1].strip()
    return None


def _deleted_ok(diff, allow: list[str]):
    """Test ids that may vanish: those of test files deleted under [tamper] allow."""
    mods = []
    for f in diff.files:
        if f.kind == "test" and f.status == "D" and any(fnmatch.fnmatch(f.path, g) for g in allow):
            if f.path.endswith(".py"):
                mods.append(".".join(PurePosixPath(f.path).with_suffix("").parts))
    if not mods:
        return lambda tid: False
    return lambda tid: any(tid.startswith(m + "::") or tid.startswith(m + ".") or tid == m for m in mods)


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def prove(repo: Path, cfg: Config, opts: ProveOptions, log=lambda m: None) -> dict:
    t0 = time.monotonic()
    repo = gitutil.toplevel(repo)
    head = gitutil.rev(repo, opts.head)
    base_ref = opts.base or cfg.base
    if base_ref:
        base = gitutil.merge_base(repo, gitutil.rev(repo, base_ref), head)
    else:
        base = gitutil.default_base(repo) if opts.head == "HEAD" else None
        if base is None:
            base = gitutil.rev(repo, f"{head}~1")
            base_ref = f"{opts.head}~1"
    receipt: dict = {
        "schema": "noproof.receipt/v1",
        "tool": {"name": "noproof", "version": __import__("noproof").__version__},
        "created": _now(),
        "repo": {"origin": gitutil.remote_url(repo)},
        "base": {"ref": base_ref, "commit": base},
        "head": {"ref": opts.head, "commit": head, "tree": gitutil.tree_of(repo, head)},
    }
    if opts.head == "HEAD" and gitutil.is_dirty(repo):
        receipt["warnings"] = ["working tree has uncommitted changes; only committed HEAD was proven"]

    diff = diffclass.analyze(repo, base, head, cfg.test_globs, cfg.tamper_allow)
    receipt["diff"] = diff.to_dict()

    where: dict = {}

    def finish(decision: Decision, runner_info: dict | None = None, steps: dict | None = None) -> dict:
        receipt["runner"] = runner_info
        receipt["steps"] = steps or {}
        receipt["verdict"] = decision.verdict
        receipt["reasons"] = decision.reasons
        receipt["proving_tests"] = decision.proving_tests
        if decision.weak_red_tests:
            receipt["weak_red_tests"] = decision.weak_red_tests
        if decision.regressions:
            receipt["regressions"] = decision.regressions
        if decision.disappeared:
            receipt["disappeared_tests"] = decision.disappeared[:100]
        if decision.newly_skipped:
            receipt["newly_skipped_tests"] = decision.newly_skipped[:100]
        if decision.untouched_proving:
            receipt["untouched_flipping_tests"] = decision.untouched_proving[:100]
        if decision.flaky_red:
            receipt["flaky_red_tests"] = decision.flaky_red[:100]
        if decision.reparametrized:
            receipt["reparametrized_tests"] = decision.reparametrized[:100]
        manifests = [f.path for f in diff.files if PurePosixPath(f.path).name in MANIFESTS]
        if manifests:
            decision.reasons.append("dependency manifest changed (" + ", ".join(manifests[:5]) + "): the tests ran "
                                    "with the environment already installed, not one built from this diff")
            receipt["reasons"] = decision.reasons
        if decision.preexisting:
            receipt["preexisting_failures"] = decision.preexisting[:100]
        receipt["duration_s"] = round(time.monotonic() - t0, 2)
        replay = ["noproof", "replay", ".noproof/receipt.json"]
        receipt["replay"] = " ".join(replay)
        # This machine's venv, scratch and home paths would make the receipt
        # unreadable elsewhere and leak the user name; replay finds the venv
        # again by its name (runner.venv).
        return rc.portable(receipt, where.get("venv"), where.get("scratch"))

    if not diff.files:
        return finish(Decision("NO-PROOF", ["empty diff between base and head"]))
    if diff.docs_only:
        return finish(Decision("EXEMPT", ["documentation-only change"]))
    if diff.tamper:
        return finish(Decision("TAMPERED", [f"{t.kind}: {t.path}: {t.detail}" for t in diff.tamper]))

    ctx = Context(repo=repo, python=opts.python or cfg.python, cmd=opts.cmd or cfg.cmd, timeout=cfg.timeout)
    runner_name = opts.runner or cfg.runner or "auto"
    if runner_name not in RUNNER_NAMES:
        return finish(Decision("ENV-ERROR", [f"unknown runner {runner_name!r}"]))
    if runner_name == "auto":
        runner_name = detect(repo, diff.tests, ctx)
    runner = get_runner(runner_name)
    err = runner.available(ctx)
    info = {**runner.describe(ctx), "selected": runner_name}
    py = getattr(runner, "python", None)
    if py and Path(py).parent.name in ("bin", "Scripts") and (Path(py).parent.parent / "pyvenv.cfg").exists():
        where["venv"] = str(Path(py).parent.parent)
        info["venv"] = Path(py).parent.parent.name
    if err:
        return finish(Decision("ENV-ERROR", [err]), info)

    targets = runner.changed_targets(diff.tests, ctx)
    non_test = [f for f in diff.files if f.kind not in ("test", "docs")]
    sources = [f for f in non_test if f.kind == "source"]
    if sources and all(f.status in "AMR" and changedtests.semantically_equal(repo, base, head, f.path)
                                   for f in sources):
        # Nothing the code does changed, so no test can fail before and pass
        # after because of this diff; a flip would come from somewhere else.
        return finish(Decision("NO-PROOF", ["the source changes are comments or whitespace only ("
                                            + ", ".join(f.path for f in sources[:5]) + "); the code is the "
                                            "same on base and head, so there is no fix to prove"]), info)
    if not targets:
        if not non_test and diff.tests:
            reason = "only test helpers changed; nothing runnable to prove"
            return finish(Decision("EXEMPT" if not non_test else "NO-PROOF", [reason]), info)
        return finish(Decision("NO-PROOF", ["source changed but no runnable test file changed"]), info)

    regression_on = cfg.regression if opts.regression is None else opts.regression
    steps: dict = {}
    cmap = changedtests.changed_map(repo, base, head, diff.tests)
    effect = changedtests.fixture_effects(repo, base, head, diff.tests,
                                          lambda p: diffclass.classify(p, cfg.test_globs) == "test")
    receipt["changed_tests"] = {k: sorted(v) for k, v in cmap.items()} if cmap is not None else None
    if effect.effective:
        receipt["changed_fixtures"] = effect.effective[:50]
    if effect.ignored:
        receipt["ignored_fixtures"] = effect.ignored[:50]
    is_changed = changedtests.make_predicate(cmap, runner.name, effect, _go_module(repo, head), repo, head)
    deleted_ok = _deleted_ok(diff, cfg.tamper_allow)
    argnames = changedtests.argnames_lookup(repo, head)
    with Worktrees(repo, keep=opts.keep) as wts:
        ctx.scratch = wts.root
        where["scratch"] = str(wts.root)

        venv = getattr(runner, "python", None)
        venv = str(Path(venv).parent.parent) if venv and Path(venv).parent.name in ("bin", "Scripts") else None
        moved = {PurePosixPath(f.path).name for f in diff.files}

        def run(tree: Path, tgts: list[str], label: str):
            return _normalize(runner.run(tree, tgts, ctx, label), tree, venv, moved)

        if not non_test:
            # tests-only change: nothing to prove, but the tests must pass, no
            # test that passed on base may vanish or be skipped, and the
            # changed tests must not lose assertions.
            log("tests-only change: running changed tests on base and head")
            head_tree = wts.add("head", head)
            green = run(head_tree, targets, "green")
            steps["green"] = green.summary(sorted(green.tests)[:200])
            if green.env_error:
                return finish(Decision("ENV-ERROR", [green.env_error]), info, steps)
            fails = green.ids("failed", "error")
            if fails or not green.tests:
                return finish(Decision("NO-PROOF", ["tests-only change and the tests do not pass: "
                                                    + ", ".join(fails[:5])]), info, steps)
            base_tree = wts.add("base", base)
            on_base = [t for t in targets if (base_tree / t).exists()]
            if on_base:
                base_run = run(base_tree, on_base, "base")
                steps["base"] = base_run.summary(sorted(base_run.tests)[:200])
                if not base_run.env_error:
                    cmp = compare_regression(base_run, green, deleted_ok, argnames)
                    gone, skipped, allowed = cmp.disappeared, cmp.skipped, cmp.allowed + cmp.replaced
                    if skipped or gone:
                        d = Decision("TAMPERED", disappeared=gone, newly_skipped=skipped)
                        if skipped:
                            d.reasons.append(f"tests-only change skips {len(skipped)} test(s) that pass on base: "
                                             + ", ".join(skipped[:5]))
                        if gone:
                            d.reasons.append(f"tests-only change removes {len(gone)} test(s) that pass on base: "
                                             + ", ".join(gone[:5]))
                        return finish(d, info, steps)
                    if allowed:
                        return finish(Decision("NO-PROOF", [f"tests-only change removes or renames {len(allowed)} "
                                                            "test(s) that pass on base: "
                                                            + ", ".join(allowed[:5])], disappeared=allowed),
                                      info, steps)
            totals = changedtests.assertion_totals(repo, base, head, diff.tests)
            if totals is not None:
                steps["assertions"] = {"base": totals[0], "head": totals[1]}
                if totals[1] < totals[0]:
                    return finish(Decision("WEAK", [f"tests-only change lowers the number of assertions in the "
                                                    f"changed test files from {totals[0]} to {totals[1]}"]),
                                  info, steps)
            return finish(Decision("EXEMPT", ["tests-only change; changed tests pass on head, none removed or "
                                              "skipped, no assertions lost"]), info, steps)

        log(f"red: base {base[:10]} + head's tests ({len(targets)} target(s))")
        red_tree = wts.add("red", base)
        wts.overlay(red_tree, head, diff.tests)
        red = run(red_tree, targets, "red")
        log(f"green: head {head[:10]}")
        head_tree = wts.add("head", head)
        green = run(head_tree, targets, "green")
        red_again = None
        flips = [t for t in red.ids("failed", "error")
                 if green.tests.get(t) is None or green.tests[t].status == "passed"]
        if any(red.tests[t].kind != "timeout" for t in flips) and not red.env_error and not green.env_error:
            # (a hang is already only WEAK evidence; running it again costs a whole timeout)
            # A test that fails only on its first, cold run looks exactly like a
            # red. Run RED once more; a failure that does not repeat is a flake.
            log("red again: re-running RED to rule out first-run flakes")
            red_again = run(red_tree, targets, "red-again")
            steps["red_again"] = {**red_again.summary(),
                                  "passed_now": [t for t in flips if t in red_again.tests
                                                 and red_again.tests[t].status not in ("failed", "error")][:50]}
        # Record every test that failed on either side, plus a few that passed.
        failing = set(red.ids("failed", "error")) | set(green.ids("failed", "error"))
        others = sorted((set(red.tests) | set(green.tests)) - failing)[:20]
        changed_ids = sorted(failing)[:300] + others
        steps["red"] = red.summary(changed_ids)
        steps["green"] = green.summary(changed_ids)

        reg_base = reg_head = None
        note = None
        if not regression_on:
            note = "regression check disabled"
        elif not runner.supports_regression:
            note = f"runner '{runner.name}' cannot compare individual tests; regression check not run"
        elif red.env_error:
            note = "regression check skipped: the red run had an environment error"
        elif green.env_error or not green.tests:
            note = "regression check skipped: the green run had an environment error"
        else:
            scope = runner.scope_targets(diff.tests, diff.sources, ctx)
            log(f"regression: base vs head on {' '.join(scope) or 'the whole suite'}")
            base_tree = wts.add("base", base)
            reg_base = run(base_tree, scope, "regression-base")
            reg_head = run(head_tree, scope, "regression-head")
            steps["regression"] = {
                "scope": scope or ["(all)"],
                "base": reg_base.summary(),
                "head": reg_head.summary(),
                "failing_on_base": reg_base.ids("failed", "error")[:50],
                "failing_on_head": reg_head.ids("failed", "error")[:50],
            }
        decision = decide_runs(red, green, reg_base, reg_head, runner.knows_failure_kind, note,
                               is_changed, red_again=red_again, deleted_ok=deleted_ok, argnames=argnames)
    return finish(decision, info, steps)
