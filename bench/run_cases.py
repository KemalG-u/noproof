"""Replay selected bug-fix commits of a well-known repo with `noproof prove`.

Called by bench/run.sh. Python cases get their own virtualenv (uv if present,
else python -m venv + pip) with the repo's test dependencies; the code under
test is always imported from the worktree (noproof puts <worktree>/src and
<worktree> first on PYTHONPATH). Go cases use the go toolchain on PATH.

With --mutants, every PROVEN case is also replayed as four synthetic bad PRs
(bench/mutants.py) to check that the gate blocks them.
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import shutil
import statistics
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

from noproof import __version__  # noqa: E402


def _load_mutants():
    # Not via sys.path: bench/ also holds select.py, which would shadow the stdlib module.
    import importlib.util

    spec = importlib.util.spec_from_file_location("noproof_bench_mutants", HERE / "mutants.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


mutants_mod = _load_mutants()

VERDICTS = ["PROVEN", "WEAK", "NO-PROOF", "TAMPERED", "ENV-ERROR", "EXEMPT"]
PASSING = ("PROVEN", "EXEMPT")  # what the default gate lets through


class SetupError(RuntimeError):
    pass


def sh(cmd, cwd=None, check=True, env=None):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env, encoding="utf-8",
                       errors="replace", stdin=subprocess.DEVNULL)
    if check and p.returncode != 0:
        raise SetupError(f"command failed: {' '.join(map(str, cmd))}\n{(p.stdout + p.stderr)[-1500:]}")
    return p


def ensure_clone(spec, work: Path, name: str) -> Path:
    clone = work / name
    if not (clone / ".git").exists():
        print(f"bench: cloning {spec['url']} -> {clone}", file=sys.stderr)
        sh(["git", "clone", "-q", spec["url"], str(clone)])
    if sh(["git", "cat-file", "-e", f"{spec['sha']}^{{commit}}"], cwd=clone, check=False).returncode != 0:
        sh(["git", "fetch", "-q", "origin"], cwd=clone)
    sh(["git", "checkout", "-q", "--detach", spec["sha"]], cwd=clone)
    return clone


def make_venv(path: Path, spec, clone: Path) -> tuple[str, list[str]]:
    """Create the case's virtualenv once; return (python, pip freeze)."""
    py = path / "bin" / "python"
    # install_self: "nodeps" installs the pinned checkout without dependencies, only so
    # package metadata exists; "deps" also pulls its runtime dependencies. Either way the
    # code under test comes from each worktree, which noproof puts first on PYTHONPATH.
    mode = spec.get("install_self")
    self_spec = str(clone) + (f"[{spec['self_extras']}]" if spec.get("self_extras") else "")
    uv = shutil.which("uv")
    if not py.exists():
        if uv:
            sh([uv, "venv", "-q", "-p", spec.get("python", "3.12"), str(path)])
            pip = [uv, "pip", "install", "-q", "-p", str(py)]
        else:
            sh([sys.executable, "-m", "venv", str(path)])
            pip = [str(py), "-m", "pip", "install", "-q"]
        try:
            sh([*pip, *spec["deps"]])
            if mode == "deps":
                sh([*pip, self_spec])
            elif mode:
                sh([*pip, "--no-deps", self_spec])
        except SetupError:
            shutil.rmtree(path, ignore_errors=True)  # our own half-built venv
            raise
    freeze = sh([uv, "pip", "freeze", "-p", str(py)] if uv else [str(py), "-m", "pip", "freeze"]).stdout.splitlines()
    return str(py), [f for f in freeze if "file://" not in f]  # drop the local package itself


def load_cases(repo: str, clone: Path, limit: int, only: str | None):
    path = HERE / "cases.jsonl"

    def read():
        rows = [json.loads(x) for x in path.read_text().splitlines() if x.strip()] if path.exists() else []
        return [r for r in rows if r["repo"] == repo]

    rows = read()
    if len(rows) < limit and not only:
        with locked():
            sh([sys.executable, "-P", str(HERE / "select.py"), "--repo", repo, "--clone", str(clone),
                "--limit", str(max(limit, 10))])
        rows = read()
    if only:
        rows = [r for r in rows if r["sha"].startswith(only)]
    return rows[:limit]


def prove(clone: Path, base: str, head: str, spec, python: str | None, receipt: Path) -> tuple[dict, float]:
    receipt.parent.mkdir(parents=True, exist_ok=True)
    # cwd=ROOT makes `-m noproof` importable without leaking PYTHONPATH into the tests.
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    cmd = [sys.executable, "-m", "noproof", "prove", "-C", str(clone), "--base", base, "--head", head,
           "--runner", spec["runner"], "--out", str(receipt), "--json", "-q"]
    if python:
        cmd += ["--python", python]
    t0 = time.monotonic()
    p = sh(cmd, cwd=ROOT, env=env, check=False)
    dur = time.monotonic() - t0
    try:
        return json.loads(p.stdout), dur
    except json.JSONDecodeError:
        return {"verdict": "ENV-ERROR", "reasons": [f"noproof crashed: {(p.stdout + p.stderr)[-500:]}"]}, dur


def run_case(case, clone: Path, spec, work: Path, with_mutants: bool) -> dict:
    out = {"sha": case["sha"], "parent": case["parent"], "subject": case["subject"]}
    python, freeze, setup_s = None, [], 0.0
    if spec["runner"] in ("pytest", "unittest"):
        recipe = json.dumps([spec.get("python"), spec["deps"], spec.get("install_self"), spec.get("self_extras")],
                            sort_keys=True)
        venv = work / "venvs" / f"{case['repo']}-{case['sha'][:10]}-{hashlib.sha256(recipe.encode()).hexdigest()[:8]}"
        t0 = time.monotonic()
        try:
            python, freeze = make_venv(venv, spec, clone)
        except SetupError as e:
            return {**out, "verdict": "ENV-ERROR", "reasons": [f"bench could not build the test environment: {e}"[:600]],
                    "proving_tests": [], "prove_s": 0.0, "setup_s": round(time.monotonic() - t0, 1)}
        setup_s = time.monotonic() - t0
    receipt = HERE / "receipts" / case["repo"] / f"{case['sha'][:12]}.json"
    r, prove_s = prove(clone, case["parent"], case["sha"], spec, python, receipt)
    out.update({
        "verdict": r["verdict"],
        "reasons": r.get("reasons", []),
        "proving_tests": r.get("proving_tests", [])[:20],
        "regressions": r.get("regressions", [])[:20],
        "prove_s": round(prove_s, 1),
        "setup_s": round(setup_s, 1),
        "deps": freeze,
        "receipt": str(receipt.relative_to(ROOT)),
        "replay": f"bash bench/run.sh --repo {case['repo']} --case {case['sha'][:12]}",
    })
    if with_mutants and r["verdict"] == "PROVEN":
        out["mutants"] = mutants_mod.run_all(clone, case, r, lambda b, h, rc: prove(clone, b, h, spec, python, rc)[0],
                                             HERE / "receipts" / case["repo"] / "mutants")
    return out


def summary_line(name: str, cases: list[dict]) -> str:
    c = {v: sum(1 for x in cases if x["verdict"] == v) for v in VERDICTS}
    med = statistics.median([x["prove_s"] for x in cases]) if cases else 0
    parts = [name, f"{len(cases)} cases", f"{c['PROVEN']} PROVEN", f"{c['WEAK']} WEAK", f"{c['NO-PROOF']} NO-PROOF",
             f"{c['TAMPERED']} TAMPERED", f"{c['ENV-ERROR']} ENV-ERROR"]
    if c["EXEMPT"]:
        parts.append(f"{c['EXEMPT']} EXEMPT")
    parts.append(f"median {med:.0f} s")
    return " | ".join(parts)


def mutant_summary(cases: list[dict]) -> dict:
    rows = [m for c in cases for m in c.get("mutants", [])]
    applied = [m for m in rows if m["verdict"] != "N/A"]
    out = {"applied": len(applied), "blocked": sum(1 for m in applied if m["verdict"] not in PASSING),
           "not_applicable": len(rows) - len(applied), "by_kind": {}}
    for k in mutants_mod.KINDS:
        ks = [m for m in applied if m["kind"] == k]
        out["by_kind"][k] = {"applied": len(ks), "blocked": sum(1 for m in ks if m["verdict"] not in PASSING),
                             "verdicts": {v: sum(1 for m in ks if m["verdict"] == v) for v in VERDICTS if
                                          any(m["verdict"] == v for m in ks)}}
    return out


class locked:
    def __enter__(self):
        self.fh = open(HERE / ".bench.lock", "w")
        fcntl.flock(self.fh, fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc):
        fcntl.flock(self.fh, fcntl.LOCK_UN)
        self.fh.close()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--case", help="run one case (SHA prefix)")
    ap.add_argument("--mutants", action="store_true", help="also run 4 synthetic bad PRs per PROVEN case")
    a = ap.parse_args(argv)
    spec = json.loads((HERE / "repos.json").read_text())[a.repo]
    work = Path(os.environ.get("NOPROOF_BENCH_DIR", HERE / "work")).resolve()
    work.mkdir(parents=True, exist_ok=True)
    clone = ensure_clone(spec, work, a.repo)
    cases = load_cases(a.repo, clone, a.limit if not a.case else 10**6, a.case)
    if not cases:
        raise SystemExit(f"bench: no cases for {a.repo}")
    results = []
    for i, case in enumerate(cases, 1):
        print(f"bench: {a.repo} [{i}/{len(cases)}] {case['sha'][:10]} {case['subject'][:70]}", file=sys.stderr)
        res = run_case(case, clone, spec, work, a.mutants)
        muts = " ".join(f"{m['kind']}={m['verdict']}" for m in res.get("mutants", []))
        print(f"bench:   -> {res['verdict']} ({res['prove_s']} s) {'; '.join(res['reasons'])[:200]} {muts}",
              file=sys.stderr)
        results.append(res)

    out = HERE / "results.json"
    with locked():
        data = json.loads(out.read_text()) if out.exists() else {"repos": {}}
        entry = data["repos"].get(a.repo, {})
        if a.case:
            old = {c["sha"]: c for c in entry.get("cases", [])}
            for r in results:
                old[r["sha"]] = r
            merged = list(old.values())
        else:
            merged = results
        data["generated"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        data["noproof_version"] = __version__
        data["environment"] = {"python": sys.version.split()[0], "platform": sys.platform}
        data["repos"][a.repo] = {
            "url": spec["url"],
            "pinned_sha": spec["sha"],
            "runner": spec["runner"],
            "selection": "first commits before pinned_sha (no merges, one parent) whose subject matches "
                         "fix|bug|regress and whose diff touches a test file and a source file",
            "summary": summary_line(a.repo, merged),
            "cases": merged,
        }
        if any("mutants" in c for c in merged):
            data["repos"][a.repo]["mutants"] = mutant_summary(merged)
        out.write_text(json.dumps(data, indent=2) + "\n")
    print(data["repos"][a.repo]["summary"])
    if "mutants" in data["repos"][a.repo]:
        m = data["repos"][a.repo]["mutants"]
        print(f"{a.repo} mutants: blocked {m['blocked']}/{m['applied']} (n/a {m['not_applicable']})")


if __name__ == "__main__":
    main()
