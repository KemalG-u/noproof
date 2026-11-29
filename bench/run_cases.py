"""Replay selected bug-fix commits of a well-known repo with `noproof prove`.

Called by bench/run.sh. Each case gets its own virtualenv (uv if present,
else python -m venv + pip) with only the repo's test dependencies; the
package itself is imported from the checked-out tree via PYTHONPATH.
"""

from __future__ import annotations

import argparse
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

VERDICTS = ["PROVEN", "WEAK", "NO-PROOF", "TAMPERED", "ENV-ERROR", "EXEMPT"]


def sh(cmd, cwd=None, check=True, env=None):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env, encoding="utf-8", errors="replace")
    if check and p.returncode != 0:
        raise SystemExit(f"command failed: {' '.join(map(str, cmd))}\n{p.stdout}\n{p.stderr}")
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
    py = path / "bin" / "python"
    if not py.exists():
        # install_self: install the pinned checkout without deps so package metadata
        # (importlib.metadata.version) exists. The code under test still comes from
        # each worktree: noproof puts <worktree>/src first on PYTHONPATH.
        extra = [str(clone)] if spec.get("install_self") else []
        if shutil.which("uv"):
            sh(["uv", "venv", "-q", "-p", spec.get("python", "3.12"), str(path)])
            sh(["uv", "pip", "install", "-q", "-p", str(py), *spec["deps"]])
            if extra:
                sh(["uv", "pip", "install", "-q", "--no-deps", "-p", str(py), *extra])
        else:
            sh([sys.executable, "-m", "venv", str(path)])
            sh([str(py), "-m", "pip", "install", "-q", *spec["deps"]])
            if extra:
                sh([str(py), "-m", "pip", "install", "-q", "--no-deps", *extra])
    if shutil.which("uv"):
        freeze = sh(["uv", "pip", "freeze", "-p", str(py)]).stdout.split()
    else:
        freeze = sh([str(py), "-m", "pip", "freeze"]).stdout.split()
    return str(py), freeze


def load_cases(repo: str, clone: Path, limit: int, only: str | None):
    path = HERE / "cases.jsonl"
    rows = [json.loads(x) for x in path.read_text().splitlines() if x.strip()] if path.exists() else []
    rows = [r for r in rows if r["repo"] == repo]
    if len(rows) < limit and not only:
        sh([sys.executable, "-P", str(HERE / "select.py"), "--repo", repo, "--clone", str(clone),
            "--limit", str(max(limit, 10))])
        rows = [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
        rows = [r for r in rows if r["repo"] == repo]
    if only:
        rows = [r for r in rows if r["sha"].startswith(only)]
    return rows[:limit]


def run_case(case, clone: Path, spec, work: Path) -> dict:
    # The venv name carries a hash of its recipe, so a changed recipe gets a new venv.
    recipe = json.dumps([spec.get("python"), spec["deps"], bool(spec.get("install_self"))], sort_keys=True)
    venv = work / "venvs" / f"{case['repo']}-{case['sha'][:10]}-{hashlib.sha256(recipe.encode()).hexdigest()[:8]}"
    t0 = time.monotonic()
    python, freeze = make_venv(venv, spec, clone)
    setup_s = time.monotonic() - t0
    receipt = HERE / "receipts" / case["repo"] / f"{case['sha'][:12]}.json"
    receipt.parent.mkdir(parents=True, exist_ok=True)
    # cwd=ROOT makes `-m noproof` importable without leaking PYTHONPATH into the tests.
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    cmd = [sys.executable, "-m", "noproof", "prove", "-C", str(clone), "--base", case["parent"],
           "--head", case["sha"], "--runner", spec["runner"], "--python", python, "--out", str(receipt), "--json", "-q"]
    t1 = time.monotonic()
    p = sh(cmd, cwd=ROOT, env=env, check=False)
    prove_s = time.monotonic() - t1
    try:
        r = json.loads(p.stdout)
    except json.JSONDecodeError:
        return {**case, "verdict": "ENV-ERROR", "reasons": [f"noproof crashed: {p.stderr[-500:]}"],
                "prove_s": round(prove_s, 1), "setup_s": round(setup_s, 1)}
    rel = receipt.relative_to(ROOT)
    return {
        "sha": case["sha"],
        "parent": case["parent"],
        "subject": case["subject"],
        "verdict": r["verdict"],
        "reasons": r.get("reasons", []),
        "proving_tests": r.get("proving_tests", []),
        "regressions": r.get("regressions", []),
        "prove_s": round(prove_s, 1),
        "setup_s": round(setup_s, 1),
        "deps": freeze,
        "receipt": str(rel),
        "replay": f"bash bench/run.sh --repo {case['repo']} --case {case['sha'][:12]}",
    }


def summary_line(name: str, cases: list[dict]) -> str:
    c = {v: sum(1 for x in cases if x["verdict"] == v) for v in VERDICTS}
    med = statistics.median([x["prove_s"] for x in cases]) if cases else 0
    parts = [f"{name}", f"{len(cases)} cases", f"{c['PROVEN']} PROVEN", f"{c['WEAK']} WEAK",
             f"{c['NO-PROOF']} NO-PROOF", f"{c['TAMPERED']} TAMPERED", f"{c['ENV-ERROR']} ENV-ERROR"]
    if c["EXEMPT"]:
        parts.append(f"{c['EXEMPT']} EXEMPT")
    parts.append(f"median {med:.0f} s")
    return " | ".join(parts)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--case", help="run one case (SHA prefix)")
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
        print(f"bench: [{i}/{len(cases)}] {case['sha'][:10]} {case['subject'][:70]}", file=sys.stderr)
        res = run_case(case, clone, spec, work)
        print(f"bench:   -> {res['verdict']} ({res['prove_s']} s) {'; '.join(res['reasons'])[:200]}", file=sys.stderr)
        results.append(res)

    out = HERE / "results.json"
    data = json.loads(out.read_text()) if out.exists() else {"repos": {}}
    entry = data["repos"].get(a.repo, {}) if a.case else {}
    old = {c["sha"]: c for c in entry.get("cases", [])}
    for r in results:
        old[r["sha"]] = r
    merged = list(old.values()) if a.case else results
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
    out.write_text(json.dumps(data, indent=2) + "\n")
    print(data["repos"][a.repo]["summary"])


if __name__ == "__main__":
    main()
