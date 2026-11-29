"""Pick bug-fix commits to replay.

From a pinned SHA, walk back (no merges, one parent) and keep the first N
commits whose subject says fix/bug/regress and whose diff touches both a test
file and a source file. Writes/updates bench/cases.jsonl.

    python bench/select.py --repo click --clone PATH [--sha SHA] [--limit 10]
"""

import os
import sys

# This file is named select.py like the stdlib module that subprocess needs;
# drop our own directory from the import path before importing anything.
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or ".") != _HERE]
sys.path.insert(0, os.path.dirname(_HERE))  # project root, for `noproof`

import argparse  # noqa: E402
import json  # noqa: E402
import re  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

from noproof.diffclass import changed_files  # noqa: E402

SUBJECT = re.compile(r"\b(fix(e[sd])?|bug(fix)?|regress(ion)?)\b", re.I)


def git(clone, *args):
    return subprocess.run(["git", *args], cwd=clone, check=True, capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def candidates(clone: Path, sha: str, limit: int, scan: int = 3000):
    out = git(clone, "log", "--no-merges", f"--max-count={scan}", "--format=%H%x00%P%x00%s", sha)
    picked = []
    for line in out.splitlines():
        commit, parents, subject = line.split("\x00", 2)
        if len(parents.split()) != 1 or not SUBJECT.search(subject):
            continue
        files = changed_files(clone, parents, commit)
        kinds = {f.kind for f in files}
        if not {"source", "test"} <= kinds:
            continue
        picked.append({"sha": commit, "parent": parents, "subject": subject})
        if len(picked) >= limit:
            break
    return picked


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--clone", required=True)
    ap.add_argument("--sha", help="pinned SHA (default: from bench/repos.json)")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--out", default=os.path.join(_HERE, "cases.jsonl"))
    a = ap.parse_args(argv)
    repos = json.loads(Path(_HERE, "repos.json").read_text())
    sha = a.sha or repos[a.repo]["sha"]
    picked = candidates(Path(a.clone), sha, a.limit)
    out = Path(a.out)
    keep = []
    if out.exists():
        keep = [json.loads(x) for x in out.read_text().splitlines() if x.strip()]
        keep = [c for c in keep if c["repo"] != a.repo]
    rows = keep + [{"repo": a.repo, "pinned": sha, **c} for c in picked]
    out.write_text("".join(json.dumps(r) + "\n" for r in rows))
    for c in picked:
        print(f"{c['sha'][:10]}  {c['subject']}")
    print(f"{len(picked)} case(s) for {a.repo} -> {out}", file=sys.stderr)


if __name__ == "__main__":
    main()
