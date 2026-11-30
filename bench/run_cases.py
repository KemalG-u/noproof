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
from noproof.receipt import portable  # noqa: E402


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


def commit_date(clone: Path, sha: str) -> str:
    return sh(["git", "log", "-1", "--format=%cs", sha], cwd=clone).stdout.strip()


def _export(clone: Path, sha: str) -> Path:
    """The case's head commit as a plain directory (for installing it)."""
    import tarfile
    import tempfile

    dest = Path(tempfile.mkdtemp(prefix="noproof-export-"))
    data = subprocess.run(["git", "archive", "--format=tar", sha], cwd=clone, capture_output=True,
                          stdin=subprocess.DEVNULL, check=True).stdout
    import io

    with tarfile.open(fileobj=io.BytesIO(data)) as tf:
        tf.extractall(dest, filter="data")
    return dest


def _build_venv(path: Path, spec, clone: Path, sha: str, python: str, exclude_newer: str | None,
                from_lock: bool = False):
    py = path / "bin" / "python"
    uv = shutil.which("uv")
    if uv:
        sh([uv, "venv", "-q", "-p", python, str(path)])
        pip = [uv, "pip", "install", "-q", "-p", str(py)] + (["--exclude-newer", exclude_newer] if exclude_newer else [])
    else:
        sh([sys.executable, "-m", "venv", str(path)])
        pip = [str(py), "-m", "pip", "install", "-q"]
    mode = spec.get("install_self")
    if from_lock:
        # The repo's own uv.lock at this commit: the versions its CI used. Project runtime
        # deps plus the test dependency group; the project itself is added below.
        src = _export(clone, sha)
        try:
            req = sh([uv, "export", "--frozen", "--no-hashes", "--no-emit-project", "--no-header",
                      "--group", spec["lock_group"], "--directory", str(src)]).stdout
        finally:
            shutil.rmtree(src, ignore_errors=True)  # our own export
        reqfile = path / "noproof-lock-requirements.txt"
        reqfile.write_text(req)
        sh([*pip, "-r", str(reqfile)])
        mode = "nodeps" if mode else None
    else:
        sh([*pip, *spec["deps"]])
    if mode:
        # install_self: the case's own head commit, so its metadata and (for "deps") its
        # runtime dependencies of that time exist. The code under test still comes from
        # each worktree, which noproof puts first on PYTHONPATH.
        src = _export(clone, sha)
        try:
            tag = sh(["git", "describe", "--tags", "--abbrev=0", sha], cwd=clone, check=False).stdout.strip()
            version = tag.lstrip("v") if tag and tag.lstrip("v")[:1].isdigit() else "0.0.0"
            env = dict(os.environ, SETUPTOOLS_SCM_PRETEND_VERSION=version)
            target = str(src) + (f"[{spec['self_extras']}]" if spec.get("self_extras") else "")
            sh([*pip, *([] if mode == "deps" else ["--no-deps"]), target], env=env)
        finally:
            shutil.rmtree(src, ignore_errors=True)  # our own export


def make_venv(path: Path, spec, clone: Path, sha: str) -> tuple[str, list[str], dict]:
    """Create the case's virtualenv once; return (python, pip freeze, how it was built).

    Order: the repo's own uv.lock at that commit (if it has one and the spec names its
    test group); else the dependencies as they were on the commit date (uv
    --exclude-newer, Python 3.11 for commits before 2024, 3.10 if pytest does not load on
    3.11); else today's versions. Every Python venv must import pytest or the next option is tried.
    The choice, and why an earlier option failed, is recorded per case.
    """
    marker = path / "noproof-env.json"
    if not marker.exists():
        date = commit_date(clone, sha)
        nxt = time.strftime("%Y-%m-%d", time.gmtime(time.mktime(time.strptime(date, "%Y-%m-%d")) + 2 * 86400))
        old_py = "3.11" if date < "2024-01-01" else spec.get("python", "3.12")
        attempts = []
        has_lock = sh(["git", "cat-file", "-e", f"{sha}:uv.lock"], cwd=clone, check=False).returncode == 0
        if shutil.which("uv") and spec.get("lock_group") and has_lock:
            attempts.append({"deps_from": "uv.lock", "deps_as_of": None, "python": spec.get("python", "3.12")})
        if shutil.which("uv"):
            attempts.append({"deps_from": "as-of-date", "deps_as_of": nxt, "python": old_py})
            if date < "2022-10-24":
                # Python 3.11 came out on that day; some older pins (pytest 6.2) do not load on it.
                attempts.append({"deps_from": "as-of-date", "deps_as_of": nxt, "python": "3.10"})
        attempts.append({"deps_from": "latest", "deps_as_of": "latest", "python": spec.get("python", "3.12")})
        errors = []
        for how in attempts:
            try:
                _build_venv(path, spec, clone, sha, how["python"],
                            how["deps_as_of"] if how["deps_from"] == "as-of-date" else None,
                            from_lock=how["deps_from"] == "uv.lock")
                if spec.get("runner", "pytest") == "pytest":
                    # A venv whose test runner cannot even be imported is not an environment.
                    chk = sh([str(path / "bin" / "python"), "-c", "import pytest"], check=False)
                    if chk.returncode != 0:
                        tail = (chk.stderr or chk.stdout or "").strip().splitlines()[-1:] or ["?"]
                        raise SetupError(f"{how['deps_from']} py{how['python']}: pytest does not import: {tail[0]}")
                how["fallback_reason"] = errors[-1][:300] if errors else None
                marker.write_text(json.dumps(how))
                break
            except SetupError as e:
                errors.append(str(e))
                shutil.rmtree(path, ignore_errors=True)  # our own half-built venv
        else:
            raise SetupError(" | ".join(errors))
    how = json.loads(marker.read_text())
    py = path / "bin" / "python"
    uv = shutil.which("uv")
    freeze = sh([uv, "pip", "freeze", "-p", str(py)] if uv else [str(py), "-m", "pip", "freeze"]).stdout.splitlines()
    return str(py), [f for f in freeze if "file://" not in f], how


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
    python, freeze, setup_s, env_how, venv = None, [], 0.0, None, None
    if spec["runner"] in ("pytest", "unittest"):
        recipe = json.dumps(["v2-as-of", spec.get("python"), spec["deps"], spec.get("install_self"),
                             spec.get("self_extras")] + ([spec["lock_group"]] if spec.get("lock_group") else []),
                            sort_keys=True)
        venv = work / "venvs" / f"{case['repo']}-{case['sha'][:10]}-{hashlib.sha256(recipe.encode()).hexdigest()[:8]}"
        t0 = time.monotonic()
        try:
            python, freeze, env_how = make_venv(venv, spec, clone, case["sha"])
        except SetupError as e:
            return portable({**out, "verdict": "ENV-ERROR",
                             "reasons": [f"bench could not build the test environment: {e}"[:600]],
                             "proving_tests": [], "prove_s": 0.0, "setup_s": round(time.monotonic() - t0, 1)}, str(venv))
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
        "env": env_how,
        "deps": freeze,
        "receipt": str(receipt.relative_to(ROOT)),
        "replay": f"bash bench/run.sh --repo {case['repo']} --case {case['sha'][:12]}",
    })
    if with_mutants and r["verdict"] == "PROVEN":
        out["mutants"] = mutants_mod.run_all(clone, case, r, lambda b, h, rc: prove(clone, b, h, spec, python, rc)[0],
                                             HERE / "receipts" / case["repo"] / "mutants")
    # results.json is committed: no venv path or home dir of the machine that ran it.
    return portable(out, str(venv) if venv else None)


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
    def blocked(ms):
        return sum(1 for m in ms if m["verdict"] not in PASSING and m["verdict"] != "ENV-ERROR")

    out = {"applied": len(applied), "blocked": blocked(applied),
           "env_error": sum(1 for m in applied if m["verdict"] == "ENV-ERROR"),
           "not_applicable": len(rows) - len(applied), "by_kind": {}}
    for k in mutants_mod.KINDS:
        ks = [m for m in applied if m["kind"] == k]
        out["by_kind"][k] = {"applied": len(ks), "blocked": blocked(ks),
                             "env_error": sum(1 for m in ks if m["verdict"] == "ENV-ERROR"),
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


def rerun_mutants(repo: str, kind: str) -> None:
    spec = json.loads((HERE / "repos.json").read_text())[repo]
    work = Path(os.environ.get("NOPROOF_BENCH_DIR", HERE / "work")).resolve()
    clone = ensure_clone(spec, work, repo)
    data = json.loads((HERE / "results.json").read_text())
    for c in data["repos"][repo]["cases"]:
        if c["verdict"] != "PROVEN":
            continue
        python = None
        if spec["runner"] in ("pytest", "unittest"):
            recipe = json.dumps(["v2-as-of", spec.get("python"), spec["deps"], spec.get("install_self"),
                                 spec.get("self_extras")] + ([spec["lock_group"]] if spec.get("lock_group") else []),
                                sort_keys=True)
            venv = work / "venvs" / f"{repo}-{c['sha'][:10]}-{hashlib.sha256(recipe.encode()).hexdigest()[:8]}"
            python = make_venv(venv, spec, clone, c["sha"])[0]
        receipt = json.loads((ROOT / c["receipt"]).read_text())
        new = mutants_mod.run_all(clone, {"repo": repo, **c}, receipt,
                                  lambda b, h, rc: prove(clone, b, h, spec, python, rc)[0],
                                  HERE / "receipts" / repo / "mutants", kinds=(kind,))
        c["mutants"] = [m for m in c.get("mutants", []) if m["kind"] != kind] + new
        c["mutants"].sort(key=lambda m: mutants_mod.KINDS.index(m["kind"]))
        print(f"bench: {repo} {c['sha'][:10]} {kind} -> {new[0]['verdict']}", file=sys.stderr)
    with locked():
        # merge only the mutant rows we re-ran; other processes may have updated cases meanwhile
        data2 = json.loads((HERE / "results.json").read_text())
        done = {c["sha"]: c for c in data["repos"][repo]["cases"] if c["verdict"] == "PROVEN"}
        for c in data2["repos"][repo]["cases"]:
            if c["sha"] in done and c["verdict"] == "PROVEN" and c.get("receipt") == done[c["sha"]].get("receipt"):
                c["mutants"] = done[c["sha"]]["mutants"]
        data2["repos"][repo]["mutants"] = mutant_summary(data2["repos"][repo]["cases"])
        (HERE / "results.json").write_text(json.dumps(data2, indent=2) + "\n")
    m = data2["repos"][repo]["mutants"]
    print(f"{repo} mutants: blocked {m['blocked']}/{m['applied'] - m['env_error']} "
          f"(env-error {m['env_error']}, n/a {m['not_applicable']})")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--case", help="run one case (SHA prefix)")
    ap.add_argument("--mutants", action="store_true", help="also run 4 synthetic bad PRs per PROVEN case")
    ap.add_argument("--mutants-only", metavar="KIND", help="re-run one mutant kind for the PROVEN cases already "
                    "in results.json, without re-proving the cases")
    a = ap.parse_args(argv)
    if a.mutants_only:
        return rerun_mutants(a.repo, a.mutants_only)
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
        print(f"{a.repo} mutants: blocked {m['blocked']}/{m['applied'] - m['env_error']} "
              f"(env-error {m['env_error']}, n/a {m['not_applicable']})")


if __name__ == "__main__":
    main()
