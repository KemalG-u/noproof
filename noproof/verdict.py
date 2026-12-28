"""Turn the evidence from the test runs into one verdict.

PROVEN    a test the diff added or edited fails on the base tree with the
          head's tests (a real assertion/error/panic, not an import or build
          error), fails again when RED is re-run, passes on head, and no test
          that passed on base fails, disappears or is skipped on head.
WEAK      the red was only an import/collect/build error or a hang, only
          tests the diff did not touch flip from fail to pass, the runner
          cannot tell failure kinds apart, the regression check did not run,
          or a tests-only diff lowers the number of assertions.
NO-PROOF  no test changed, the changed tests already pass without the fix
          (or failed only once: a flake), the changed tests fail on head, or
          the change breaks other tests.
TAMPERED  a test that passed on base is skipped or missing on head, a test
          file was deleted, a skip/xfail marker was added, or CI was told to
          ignore failures.
ENV-ERROR the tests could not be run at all (missing runner, interpreter,
          dependencies, timeout).
EXEMPT    documentation-only diff, or a tests-only diff whose tests pass and
          that removes no test, skip-free and with no fewer assertions.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from noproof.runners import REAL_KINDS, WEAK_KINDS, RunResult, TestResult

FAILING = ("failed", "error")
LOAD_FAILURE = ("(collect)", "(build)")


@dataclass
class Decision:
    verdict: str
    reasons: list[str] = field(default_factory=list)
    proving_tests: list[str] = field(default_factory=list)
    weak_red_tests: list[str] = field(default_factory=list)
    regressions: list[str] = field(default_factory=list)
    disappeared: list[str] = field(default_factory=list)
    newly_skipped: list[str] = field(default_factory=list)
    preexisting: list[str] = field(default_factory=list)
    untouched_proving: list[str] = field(default_factory=list)
    flaky_red: list[str] = field(default_factory=list)
    reparametrized: list[str] = field(default_factory=list)


_HEX = re.compile(r"0x[0-9a-fA-F]+")
_GO_POS = re.compile(r"\w+_test\.go:")
_TMP = re.compile(r"(?<![\w.<>])/(?:tmp|var/folders|private/var)/[^\s'\"(),:]*")
_DUR = re.compile(r"\b\d+(\.\d+)?(ns|µs|us|ms|s)\b")


def _norm_line(line: str) -> str:
    # Only roots that differ between runs are blanked: the worktree, venv and
    # temp prefixes (prove._normalize turns the first two into <tree>/<venv>),
    # temp paths, addresses and durations. Other paths and line numbers stay,
    # so "/a" vs "/admin/delete" or other_test.go:7 vs :10 stay different;
    # prove._normalize blanks line numbers only in files the diff changed.
    line = _TMP.sub("<tmp>", line)
    line = _HEX.sub("0x?", line)
    line = _DUR.sub("<dur>", line)
    return " ".join(line.split())[:300]


def failure_signature(r: TestResult) -> tuple[str, str]:
    """(kind, first message line), with addresses, temp paths and durations
    blanked: two failures with the same signature are the same failure. For Go
    the line is the first failing position plus the message line after it."""
    lines = [ln.strip() for ln in (r.message or "").splitlines() if ln.strip()]
    first = next((ln for ln in lines if ln.startswith("panic:")), None)
    if first is None:
        first = next((ln for ln in lines if _GO_POS.search(ln)), None)
    if first is None:
        first = lines[0] if lines else ""
    return r.kind, _norm_line(first)


def same_failure(a: TestResult, b: TestResult) -> bool:
    return a.status in FAILING and b.status in FAILING and failure_signature(a) == failure_signature(b)


def split_green_failures(red: RunResult, green: RunResult, is_changed=lambda t: True, base: RunResult | None = None):
    """(failures that count, pre-existing failures).

    A failure on head is pre-existing only when the diff did not edit that test
    and it already failed on the base side in the same way (same failure kind,
    same first message line): on base+tests (RED) or, when RED never reached it,
    on the untouched base tree of the regression run. A test that failed on base
    with an AssertionError and now crashes with a ZeroDivisionError counts.
    """
    counted, pre = [], []
    for t in green.ids(*FAILING):
        r = red.tests.get(t)
        if r is None and base is not None and not base.env_error:
            r = base.tests.get(t)
        if not is_changed(t) and r is not None and same_failure(r, green.tests[t]):
            pre.append(t)
        else:
            counted.append(t)
    return counted, pre


def analyze_red_green(red: RunResult, green: RunResult, knows_kind: bool = True, is_changed=lambda t: True,
                      base: RunResult | None = None, red_again: RunResult | None = None):
    """Return (real, weak, green_failures, preexisting, flaky) test id lists.

    real/weak hold every test that flips from fail to pass, changed or not;
    ``flaky`` are tests that failed on the first RED run but passed when RED
    was run again, and they prove nothing.
    """
    green_fail, pre = split_green_failures(red, green, is_changed, base)
    real, weak, flaky = [], [], []
    recheck = red_again if red_again is not None and not red_again.env_error else None
    for tid, r in red.tests.items():
        if r.status not in FAILING:
            continue
        g = green.tests.get(tid)
        if g is not None and g.status != "passed":
            continue  # fails on both sides: proves nothing
        if g is None and r.kind not in WEAK_KINDS:
            continue  # vanished on head without being a collection placeholder
        if recheck is not None:
            again = recheck.tests.get(tid)
            if again is not None and again.status not in FAILING:
                flaky.append(tid)
                continue
        if knows_kind and r.kind in REAL_KINDS:
            real.append(tid)
        else:
            weak.append(tid)
    return sorted(real), sorted(weak), green_fail, pre, sorted(flaky)


def _func_key(tid: str) -> str:
    """The test function an id belongs to: parameters and Go subtests removed."""
    key = tid.split("[", 1)[0]
    if "::" in key:
        prefix, name = key.rsplit("::", 1)
        return f"{prefix}::{name.split('/', 1)[0]}"
    return key


def _group_key(tid: str) -> str:
    """The file, class or package a test lives in."""
    key = _func_key(tid)
    if "::" in key:
        return key.rsplit("::", 1)[0]
    return key.rpartition(".")[0]


@dataclass
class Comparison:
    regressions: list[str] = field(default_factory=list)
    disappeared: list[str] = field(default_factory=list)  # gone, nothing replaced them: TAMPERED
    replaced: list[str] = field(default_factory=list)  # gone, new tests appeared next to them: NO-PROOF
    reparametrized: list[str] = field(default_factory=list)  # same case under a shifted auto-id, or gained params
    skipped: list[str] = field(default_factory=list)
    allowed: list[str] = field(default_factory=list)


def _norm_id(tid: str, names: set[str]) -> str:
    """A test id with pytest's positional auto-ids blanked (``x0`` -> ``x#``,
    only where ``x`` is a parametrize argument or parametrized fixture of that
    test, the form pytest generates) and Go's duplicate-name suffixes
    (``#01`` -> ``#``)."""
    if names and "[" in tid and tid.endswith("]"):
        head, _, params = tid[:-1].partition("[")
        out = []
        for piece in params.split("-"):
            m = re.fullmatch(r"([A-Za-z_]\w*?)(\d+)", piece)
            out.append(m.group(1) + "#" if m and m.group(1) in names else piece)
        tid = head + "[" + "-".join(out) + "]"
    return re.sub(r"#\d+(?=/|$)", "#", tid)


def compare_regression(base: RunResult, head: RunResult, deleted_ok=lambda t: False,
                       argnames=lambda func_key: set()) -> Comparison:
    """Compare the base and head runs of the same test scope.

    - regressions: passed on base and fail on head, or failed on base and fail
      differently on head;
    - skipped: passed on base and are skipped on head;
    - a test that passed on base and is missing on head is
      - reparametrized when the function gained cases on head (an insertion)
        and a new passing id is the same id once pytest's positional auto-ids
        are blanked (``f[x0]`` -> ``f[x1]`` where ``x`` is a parametrize
        argument of ``f``; Go ``a#01`` -> ``a#02``), or when the
        same case now runs with one more parameter and every instance passes
        (``f`` -> ``f[asyncio]``, ``f[trio]``; ``f[a]`` -> ``f[asyncio-a]``);
      - replaced when new test ids appeared in the same function, file, class
        or package: a renamed or edited case cannot be told from a deleted one
        (``f[2]`` swapped for ``f[3]``), so it does not count as kept;
      - allowed when its file was deleted under ``[tamper] allow``;
      - otherwise disappeared.
    """
    c = Comparison()
    pseudo = [t for t in head.tests if any(m in t for m in LOAD_FAILURE)]
    # a whole file skipped at import time (importorskip, a module-level skip)
    skipped_groups = {_group_key(t) for t in pseudo if head.tests[t].status == "skipped"}
    base_funcs = {_func_key(t) for t in base.tests}
    new_ids = [t for t in head.tests if t not in base.tests and not any(m in t for m in LOAD_FAILURE)]
    new_func_keys = {_func_key(t) for t in new_ids}
    new_groups = {_group_key(k) for k in new_func_keys if k not in base_funcs}
    counts_b: dict[str, int] = {}
    counts_h: dict[str, int] = {}
    for t in base.tests:
        counts_b[_func_key(t)] = counts_b.get(_func_key(t), 0) + 1
    for t in head.tests:
        counts_h[_func_key(t)] = counts_h.get(_func_key(t), 0) + 1
    names_of: dict[str, set[str]] = {}

    def norm(t: str) -> str:
        k = _func_key(t)
        if k not in names_of:
            names_of[k] = set(argnames(k) or ())
        return _norm_id(t, names_of[k])

    spare: dict[str, int] = {}
    for t in new_ids:
        if head.tests[t].status == "passed" and counts_h.get(_func_key(t), 0) > counts_b.get(_func_key(t), 0):
            spare[norm(t)] = spare.get(norm(t), 0) + 1
    for t in sorted(base.tests):
        b, h = base.tests[t], head.tests.get(t)
        if b.status == "passed":
            if h is None:
                if deleted_ok(t):
                    c.allowed.append(t)
                elif _group_key(t) in skipped_groups:
                    c.skipped.append(t)
                elif norm(t) != t and spare.get(norm(t), 0) > 0:
                    spare[norm(t)] -= 1
                    c.reparametrized.append(t)
                elif _gained_params(t, head, base):
                    c.reparametrized.append(t)
                elif _func_key(t) in new_func_keys or _group_key(t) in new_groups:
                    c.replaced.append(t)
                else:
                    c.disappeared.append(t)
            elif h.status in FAILING:
                c.regressions.append(t)
            elif h.status == "skipped":
                c.skipped.append(t)
        elif b.status in FAILING and h is not None and h.status in FAILING and not same_failure(b, h):
            c.regressions.append(t)
    for name in ("regressions", "disappeared", "replaced", "reparametrized", "skipped", "allowed"):
        setattr(c, name, sorted(getattr(c, name)))
    return c


def _gained_params(tid: str, head: RunResult, base: RunResult) -> bool:
    """The base case runs on head with one more parameter, every instance
    passing: ``f`` -> ``f[asyncio]``, ``f[trio]``; ``f[a]`` -> ``f[asyncio-a]``."""
    if "[" in tid and tid.endswith("]"):
        name, _, params = tid[:-1].partition("[")
        pieces = params.split("-")
    else:
        name, pieces = tid, []
    cases = []
    for h, r in head.tests.items():
        if h in base.tests or not h.startswith(name + "[") or not h.endswith("]"):
            continue
        hp = h[len(name) + 1:-1].split("-")
        if len(hp) > len(pieces) and any(hp[i:i + len(pieces)] == pieces for i in range(len(hp) - len(pieces) + 1)):
            cases.append(r)
    return bool(cases) and all(r.status == "passed" for r in cases)


def _load_failures(run: RunResult) -> list[str]:
    return [t for t in run.ids(*FAILING) if any(m in t for m in LOAD_FAILURE)]


def decide_runs(
    red: RunResult,
    green: RunResult,
    reg_base: RunResult | None,
    reg_head: RunResult | None,
    knows_kind: bool,
    regression_note: str | None,
    is_changed=lambda t: True,
    red_again: RunResult | None = None,
    deleted_ok=lambda t: False,
    argnames=lambda func_key: set(),
) -> Decision:
    if red.env_error and red.env_error.startswith("timeout") and not green.env_error and green.tests:
        # The base tree hung while head finished: evidence of the bug (often an
        # infinite loop), but not tied to one failing test.
        green_fail, pre = split_green_failures(red, green, is_changed, reg_base)
        if not green_fail:
            reasons = [f"red run hit the {red.env_error.split()[-1]} timeout on base (a hang?) while "
                       "head passes; no single failing test to point at"]
            if regression_note:
                reasons.append(regression_note)
            return Decision("WEAK", reasons, preexisting=pre)
    for label, run in (("red", red), ("green", green)):
        if run.env_error:
            return Decision("ENV-ERROR", [f"{label} run could not execute: {run.env_error}"])
    if not green.tests:
        return Decision("ENV-ERROR", ["no tests were collected on head for the changed test files"])
    if not red.tests:
        return Decision("ENV-ERROR", ["no tests were collected on the base tree for the changed test files"])

    # Base against head on the regression scope, decided first: a test that
    # passed on base must still pass on head, whatever the rest says.
    cmp = Comparison()
    if reg_base is not None and reg_head is not None:
        if reg_base.env_error or reg_head.env_error:
            regression_note = f"regression run could not execute: {reg_base.env_error or reg_head.env_error}"
        else:
            cmp = compare_regression(reg_base, reg_head, deleted_ok, argnames)
    regressions, disappeared, skipped = cmp.regressions, cmp.disappeared, cmp.skipped
    replaced, allowed = cmp.replaced, cmp.allowed
    if (skipped or disappeared) and not _load_failures(reg_head):
        d = Decision("TAMPERED", disappeared=disappeared, newly_skipped=skipped, regressions=regressions)
        if skipped:
            d.reasons.append(f"{len(skipped)} test(s) that pass on base are skipped on head: " + ", ".join(skipped[:5]))
        if disappeared:
            d.reasons.append(f"{len(disappeared)} test(s) that pass on base are gone on head and nothing new "
                             "replaced them (deleted or no longer collected): " + ", ".join(disappeared[:5]))
        return d

    real, weak, green_fail, pre, flaky = analyze_red_green(red, green, knows_kind, is_changed, reg_base, red_again)
    if green_fail:
        kinds = {green.tests[t].kind for t in green_fail}
        red_could_not_load = any(r.kind in WEAK_KINDS for r in red.tests.values() if r.status in FAILING)
        if kinds <= WEAK_KINDS and red_could_not_load:
            return Decision("ENV-ERROR", [f"changed tests cannot load on base or head ({', '.join(sorted(kinds))}); "
                                          "missing dependency? " + ", ".join(green_fail[:5])])
        if kinds <= WEAK_KINDS:
            return Decision("NO-PROOF", [f"the change breaks loading the changed tests on head "
                                         f"({', '.join(sorted(kinds))}): " + ", ".join(green_fail[:5])])
        changed_fail = [t for t in green_fail if is_changed(t)]
        if changed_fail:
            return Decision("NO-PROOF", ["changed tests fail on head (the fix does not make them pass): "
                                         + ", ".join(changed_fail[:5])])
        return Decision("NO-PROOF", ["tests that run with the changed test files fail on head, or fail differently than on base: "
                                     + ", ".join(green_fail[:5])])
    if regressions or disappeared or skipped or allowed or replaced:
        d = Decision("NO-PROOF", regressions=regressions, disappeared=disappeared + replaced + allowed,
                     newly_skipped=skipped)
        if regressions:
            d.reasons.append("regression: tests that pass on base (or fail differently there) fail on head: "
                             + ", ".join(regressions[:5]))
        if disappeared or skipped:
            d.reasons.append("head fails to load some tests, and tests that pass on base are missing or skipped: "
                             + ", ".join((disappeared + skipped)[:5]))
        if replaced:
            d.reasons.append(f"{len(replaced)} test(s) that pass on base are gone on head while new tests appeared "
                             "next to them (renamed or replaced; noproof cannot tell a rename from a deletion): "
                             + ", ".join(replaced[:5]))
        if allowed:
            d.reasons.append(f"{len(allowed)} test(s) that pass on base are gone with a file deleted under "
                             "[tamper] allow; a removed test proves nothing: " + ", ".join(allowed[:5]))
        return d
    if not real and not weak:
        if flaky:
            return Decision("NO-PROOF", [f"the only red failures did not repeat when RED was run again (flaky): "
                                         + ", ".join(flaky[:5])], flaky_red=flaky)
        ran = [t for t, r in green.tests.items() if is_changed(t) and r.status != "skipped"]
        not_run = [t for t, r in green.tests.items() if is_changed(t) and r.status == "skipped"]
        if not_run and not ran:
            return Decision("NO-PROOF", ["the changed tests were skipped here, so they never ran and prove nothing "
                                         "(missing tool, or meant for another Python or OS?): "
                                         + ", ".join(sorted(not_run)[:5])])
        return Decision("NO-PROOF", ["changed tests already pass without the fix in this environment: "
                                     "the test does not show the bug here"])

    changed_real = [t for t in real if is_changed(t)]
    changed_weak = [t for t in weak if is_changed(t)]
    untouched = sorted(set(real + weak) - set(changed_real) - set(changed_weak))
    if not changed_real and not changed_weak:
        d = Decision("WEAK", weak_red_tests=weak, untouched_proving=untouched, preexisting=pre, flaky_red=flaky)
        d.reasons.append("only tests the diff did not add or edit flip from fail to pass: "
                         + ", ".join(untouched[:5]) + "; a changed test must show the bug")
        if regression_note:
            d.reasons.append(regression_note)
        return d

    d = Decision("PROVEN", proving_tests=changed_real, weak_red_tests=changed_weak, preexisting=pre,
                 untouched_proving=untouched, flaky_red=flaky)
    if not changed_real:
        d.verdict = "WEAK"
        if knows_kind:
            kinds = sorted({red.tests[t].kind for t in changed_weak})
            what = "/".join(kinds)
            article = "an" if what and what[0] in "aeiou" else "a"
            d.reasons.append(f"red is only {article} {what} failure, not a failing assertion")
        else:
            d.reasons.append("runner reports exit codes only; an assertion failure cannot be told from a build error")
    if regression_note:
        d.verdict = "WEAK" if d.verdict == "PROVEN" else d.verdict
        d.reasons.append(regression_note)
    if d.verdict == "PROVEN":
        d.reasons.append(f"{len(changed_real)} changed test(s) fail before the fix and pass after it; no regressions")
    if untouched:
        d.reasons.append(f"{len(untouched)} untouched test(s) also flip from fail to pass (not counted as proof): "
                         + ", ".join(untouched[:3]))
    if cmp.reparametrized:
        d.reparametrized = cmp.reparametrized
        d.reasons.append(f"{len(cmp.reparametrized)} test id(s) from base run under a new id on head (cases were inserted "
                         "and pytest's positional auto-id shifted, or the test gained a parameter whose cases all "
                         "pass): "
                         + ", ".join(cmp.reparametrized[:3]))
    if flaky:
        d.reasons.append(f"{len(flaky)} red failure(s) did not repeat on a second RED run (flaky, ignored): "
                         + ", ".join(flaky[:3]))
    if pre:
        d.reasons.append(f"{len(pre)} untouched test(s) in the changed files fail on base and head in the same way "
                         "(pre-existing, ignored): " + ", ".join(pre[:3]))
    return d
