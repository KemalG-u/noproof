"""Turn the evidence from the test runs into one verdict.

PROVEN    a changed test fails on the base tree with the head's tests (a real
          assertion/error, not an import or build error), passes on head,
          and no test that passed on base fails on head.
WEAK      the red was only an import/collect/build error, the runner cannot
          tell failure kinds apart, or the regression check did not run.
NO-PROOF  no test changed, the changed tests already pass without the fix,
          the changed tests fail on head, or the change breaks other tests.
TAMPERED  a test file was deleted, a skip/xfail was added, or CI was told to
          ignore failures.
ENV-ERROR the tests could not be run at all (missing runner, interpreter,
          dependencies, timeout).
EXEMPT    documentation-only diff, or a tests-only diff whose tests pass.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from noproof.runners import REAL_KINDS, WEAK_KINDS, RunResult

FAILING = ("failed", "error")


@dataclass
class Decision:
    verdict: str
    reasons: list[str] = field(default_factory=list)
    proving_tests: list[str] = field(default_factory=list)
    weak_red_tests: list[str] = field(default_factory=list)
    regressions: list[str] = field(default_factory=list)
    disappeared: list[str] = field(default_factory=list)
    preexisting: list[str] = field(default_factory=list)


def split_green_failures(red: RunResult, green: RunResult, is_changed=lambda t: True, base: RunResult | None = None):
    """(failures that count, pre-existing failures).

    A failure on head is pre-existing when the diff did not edit that test and
    it already failed on the base side: on base+tests (RED) or, when RED never
    reached it (a Go panic aborts the rest of the package), on the untouched
    base tree of the regression run. Everything else counts, including
    untouched tests that passed on base (a regression inside the changed file).
    """
    counted, pre = [], []
    for t in green.ids(*FAILING):
        r = red.tests.get(t)
        if r is None and base is not None and not base.env_error:
            r = base.tests.get(t)
        if not is_changed(t) and r is not None and r.status in FAILING:
            pre.append(t)
        else:
            counted.append(t)
    return counted, pre


def analyze_red_green(red: RunResult, green: RunResult, knows_kind: bool = True, is_changed=lambda t: True,
                      base: RunResult | None = None):
    """Return (real, weak, green_failures, preexisting) test id lists."""
    green_fail, pre = split_green_failures(red, green, is_changed, base)
    real, weak = [], []
    for tid, r in red.tests.items():
        if r.status not in FAILING:
            continue
        g = green.tests.get(tid)
        if g is not None and g.status != "passed":
            continue  # fails on both sides: proves nothing
        if g is None and r.kind not in WEAK_KINDS:
            continue  # vanished on head without being a collection placeholder
        if knows_kind and r.kind in REAL_KINDS:
            real.append(tid)
        else:
            weak.append(tid)
    return sorted(real), sorted(weak), green_fail, pre


def compare_regression(base: RunResult, head: RunResult):
    """Tests that passed on base and fail on head; tests that vanished."""
    regressions = [t for t in base.ids("passed") if t in head.tests and head.tests[t].status in FAILING]
    disappeared = [t for t in base.ids("passed") if t not in head.tests]
    return sorted(regressions), sorted(disappeared)


def decide_runs(
    red: RunResult,
    green: RunResult,
    reg_base: RunResult | None,
    reg_head: RunResult | None,
    knows_kind: bool,
    regression_note: str | None,
    is_changed=lambda t: True,
) -> Decision:
    if red.env_error and red.env_error.startswith("timeout") and not green.env_error and green.tests:
        # The base tree hung while head finished: evidence of the bug (often an
        # infinite loop), but not tied to one failing test.
        green_fail, pre = split_green_failures(red, green, is_changed, reg_base)
        if not green_fail:
            return Decision("WEAK", [f"red run hit the {red.env_error.split()[-1]} timeout on base (a hang?) while "
                                     "head passes; no single failing test to point at"], preexisting=pre)
    for label, run in (("red", red), ("green", green)):
        if run.env_error:
            return Decision("ENV-ERROR", [f"{label} run could not execute: {run.env_error}"])
    if not green.tests:
        return Decision("ENV-ERROR", ["no tests were collected on head for the changed test files"])
    if not red.tests:
        return Decision("ENV-ERROR", ["no tests were collected on the base tree for the changed test files"])

    real, weak, green_fail, pre = analyze_red_green(red, green, knows_kind, is_changed, reg_base)
    if green_fail:
        kinds = {green.tests[t].kind for t in green_fail}
        red_could_not_load = any(r.kind in WEAK_KINDS for r in red.tests.values() if r.status in FAILING)
        if kinds <= WEAK_KINDS and red_could_not_load:
            return Decision("ENV-ERROR", [f"changed tests cannot load on base or head ({', '.join(sorted(kinds))}); "
                                          "missing dependency? " + ", ".join(green_fail[:5])])
        if kinds <= WEAK_KINDS:
            return Decision("NO-PROOF", [f"the change breaks loading the changed tests on head "
                                         f"({', '.join(sorted(kinds))}): " + ", ".join(green_fail[:5])])
        return Decision("NO-PROOF", ["changed tests fail on head (the fix does not make them pass): "
                                     + ", ".join(green_fail[:5])])
    if not real and not weak:
        return Decision("NO-PROOF", ["changed tests already pass without the fix: the test never shows the bug"])

    d = Decision("PROVEN", proving_tests=real, weak_red_tests=weak, preexisting=pre)
    if reg_base is not None and reg_head is not None:
        if reg_base.env_error or reg_head.env_error:
            regression_note = f"regression run could not execute: {reg_base.env_error or reg_head.env_error}"
        else:
            d.regressions, d.disappeared = compare_regression(reg_base, reg_head)
            if d.regressions:
                d.verdict = "NO-PROOF"
                d.reasons.append("regression: tests that pass on base fail on head: " + ", ".join(d.regressions[:5]))
                return d
    if not real:
        d.verdict = "WEAK"
        if knows_kind:
            kinds = sorted({red.tests[t].kind for t in weak})
            d.reasons.append(f"red is only a {'/'.join(kinds)} failure, not a failing assertion")
        else:
            d.reasons.append("runner reports exit codes only; an assertion failure cannot be told from a build error")
    if regression_note:
        d.verdict = "WEAK" if d.verdict == "PROVEN" else d.verdict
        d.reasons.append(regression_note)
    if d.verdict == "PROVEN":
        d.reasons.append(f"{len(real)} test(s) fail before the fix and pass after it; no regressions")
    if pre:
        d.reasons.append(f"{len(pre)} untouched test(s) in the changed files fail on base and head alike "
                         "(pre-existing, ignored): " + ", ".join(pre[:3]))
    return d
