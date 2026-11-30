"""`noproof prove`: build the trees, run the tests, decide, write a receipt."""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

from noproof import changedtests, diffclass, gitutil
from noproof.config import Config
from noproof.runners import Context, RUNNER_NAMES, detect, get_runner
from noproof.verdict import Decision, decide_runs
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
            receipt["disappeared_tests"] = decision.disappeared
        if decision.preexisting:
            receipt["preexisting_failures"] = decision.preexisting[:100]
        receipt["duration_s"] = round(time.monotonic() - t0, 2)
        replay = ["noproof", "replay", ".noproof/receipt.json"]
        receipt["replay"] = " ".join(replay)
        return receipt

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
    if err:
        return finish(Decision("ENV-ERROR", [err]), info)

    targets = runner.changed_targets(diff.tests, ctx)
    non_test = [f for f in diff.files if f.kind not in ("test", "docs")]
    if not targets:
        if not non_test and diff.tests:
            reason = "only test helpers changed; nothing runnable to prove"
            return finish(Decision("EXEMPT" if not non_test else "NO-PROOF", [reason]), info)
        return finish(Decision("NO-PROOF", ["source changed but no runnable test file changed"]), info)

    regression_on = cfg.regression if opts.regression is None else opts.regression
    steps: dict = {}
    with Worktrees(repo, keep=opts.keep) as wts:
        ctx.scratch = wts.root
        if not non_test:
            # tests-only change: nothing to prove, but the tests must pass.
            log("tests-only change: running changed tests on head")
            head_tree = wts.add("head", head)
            green = runner.run(head_tree, targets, ctx, "green")
            steps["green"] = green.summary(sorted(green.tests)[:200])
            if green.env_error:
                return finish(Decision("ENV-ERROR", [green.env_error]), info, steps)
            fails = green.ids("failed", "error")
            if fails or not green.tests:
                return finish(Decision("NO-PROOF", ["tests-only change and the tests do not pass: " + ", ".join(fails[:5])]), info, steps)
            return finish(Decision("EXEMPT", ["tests-only change; changed tests pass on head"]), info, steps)

        log(f"red: base {base[:10]} + head's tests ({len(targets)} target(s))")
        red_tree = wts.add("base+tests", base)
        wts.overlay(red_tree, head, diff.tests)
        red = runner.run(red_tree, targets, ctx, "red")
        log(f"green: head {head[:10]}")
        head_tree = wts.add("head", head)
        green = runner.run(head_tree, targets, ctx, "green")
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
        elif not red.env_error and not green.env_error and green.tests:
            scope = runner.scope_targets(diff.tests, diff.sources, ctx)
            log(f"regression: base vs head on {' '.join(scope) or 'the whole suite'}")
            base_tree = wts.add("base", base)
            reg_base = runner.run(base_tree, scope, ctx, "regression-base")
            reg_head = runner.run(head_tree, scope, ctx, "regression-head")
            steps["regression"] = {
                "scope": scope or ["(all)"],
                "base": reg_base.summary(),
                "head": reg_head.summary(),
                "failing_on_base": reg_base.ids("failed", "error")[:50],
                "failing_on_head": reg_head.ids("failed", "error")[:50],
            }
        cmap = changedtests.changed_map(repo, base, head, diff.tests)
        receipt["changed_tests"] = {k: sorted(v) for k, v in cmap.items()} if cmap is not None else None
        decision = decide_runs(red, green, reg_base, reg_head, runner.knows_failure_kind, note,
                               changedtests.make_predicate(cmap, runner.name))
    return finish(decision, info, steps)
