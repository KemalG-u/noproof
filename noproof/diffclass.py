"""Split a diff into source / test / docs / ci files and scan it for tampering.

Tampering means a change that makes a test suite easier to pass without
fixing anything: deleting a test file, adding a skip/xfail/ignore marker,
or teaching CI to ignore failures (`|| true`, `continue-on-error: true`).
"""

from __future__ import annotations

import fnmatch
import re
from dataclasses import dataclass, field, asdict
from pathlib import PurePosixPath

from noproof.gitutil import git

DOC_EXT = {".md", ".rst", ".txt", ".adoc", ".markdown"}
DOC_DIRS = {"docs", "doc", "documentation"}
DOC_NAMES = {"license", "licence", "changelog", "changes", "authors", "contributors", "news", "history", "notice"}

TEST_DIRS = {"test", "tests", "testing", "__tests__", "spec", "specs", "testdata"}
TEST_FILE_RES = [
    re.compile(r"^test_.*\.py$"),
    re.compile(r"^.*_test\.py$"),
    re.compile(r"^conftest\.py$"),
    re.compile(r"^.*_test\.go$"),
    re.compile(r"^.*\.(test|spec)\.(js|jsx|ts|tsx|mjs|cjs|mts|cts)$"),
]
CI_GLOBS = [
    ".github/workflows/*",
    ".gitlab-ci.yml",
    ".circleci/*",
    "azure-pipelines.yml",
    ".travis.yml",
    "tox.ini",
    "noxfile.py",
    "Makefile",
    "justfile",
]

SKIP_PATTERNS = [
    re.compile(r"@pytest\.mark\.(skip|skipif|xfail)\b"),
    re.compile(r"\bpytest\.(skip|xfail)\("),
    re.compile(r"@unittest\.(skip|skipIf|skipUnless|expectedFailure)\b"),
    re.compile(r"\bself\.skipTest\("),
    re.compile(r"\braise\s+unittest\.SkipTest\b"),
    re.compile(r"\b\w+\.Skip(Now|f)?\("),
    re.compile(r"#\[ignore\b"),
    re.compile(r"\b(it|test|describe)\.(skip|todo)\("),
    re.compile(r"\bx(it|describe|test)\("),
]
CI_IGNORE_PATTERNS = [
    re.compile(r"\|\|\s*true\b"),
    re.compile(r"continue-on-error:\s*true"),
    re.compile(r"\|\|\s*exit\s+0\b"),
]


@dataclass
class FileChange:
    path: str
    status: str  # A, M, D, R
    kind: str  # source, test, docs, ci
    old_path: str | None = None


@dataclass
class Finding:
    kind: str
    path: str
    detail: str


@dataclass
class DiffInfo:
    files: list[FileChange] = field(default_factory=list)
    tamper: list[Finding] = field(default_factory=list)

    def of(self, kind: str, statuses: str = "AMR") -> list[str]:
        return [f.path for f in self.files if f.kind == kind and f.status in statuses]

    @property
    def tests(self) -> list[str]:
        return self.of("test")

    @property
    def sources(self) -> list[str]:
        return self.of("source", "AMRD")

    @property
    def docs_only(self) -> bool:
        return bool(self.files) and all(f.kind == "docs" for f in self.files)

    def to_dict(self) -> dict:
        groups: dict[str, list[str]] = {"source": [], "test": [], "docs": [], "ci": []}
        for f in self.files:
            groups.setdefault(f.kind, []).append(f"{f.status} {f.path}")
        return {"files": groups, "tamper": [asdict(t) for t in self.tamper]}


def classify(path: str, extra_test_globs: list[str] | None = None) -> str:
    p = PurePosixPath(path)
    name = p.name.lower()
    parts = [x.lower() for x in p.parts[:-1]]
    for g in extra_test_globs or []:
        if fnmatch.fnmatch(path, g):
            return "test"
    if any(fnmatch.fnmatch(path, g) for g in CI_GLOBS):
        return "ci"
    if any(part in TEST_DIRS for part in parts) or any(r.match(p.name) for r in TEST_FILE_RES):
        # documentation inside a tests dir is still a test fixture
        return "test"
    if p.suffix.lower() in DOC_EXT or any(part in DOC_DIRS for part in parts):
        return "docs"
    stem = name.split(".")[0]
    if stem in DOC_NAMES:
        return "docs"
    return "source"


def changed_files(repo, base: str, head: str, extra_test_globs: list[str] | None = None) -> list[FileChange]:
    out = git(["diff", "--name-status", "-M", "--no-color", base, head], repo)
    files: list[FileChange] = []
    for line in out.splitlines():
        if not line.strip():
            continue
        cols = line.split("\t")
        st = cols[0][0]
        if st == "R":
            old, new = cols[1], cols[2]
            files.append(FileChange(new, "R", classify(new, extra_test_globs), old_path=old))
        elif st == "C":
            files.append(FileChange(cols[2], "A", classify(cols[2], extra_test_globs)))
        else:
            st = "M" if st in "TU" else st
            files.append(FileChange(cols[1], st, classify(cols[1], extra_test_globs)))
    return files


def _added_removed(repo, base: str, head: str, paths: list[str]) -> dict[str, tuple[list[str], list[str]]]:
    if not paths:
        return {}
    out = git(["diff", "-U0", "--no-color", "-M", base, head, "--", *paths], repo)
    res: dict[str, tuple[list[str], list[str]]] = {}
    cur = None
    for line in out.splitlines():
        if line.startswith("+++ "):
            target = line[4:]
            cur = target[2:] if target.startswith("b/") else None
            if cur is not None:
                res.setdefault(cur, ([], []))
        elif line.startswith("--- "):
            continue
        elif cur is not None and line.startswith("+"):
            res[cur][0].append(line[1:])
        elif cur is not None and line.startswith("-"):
            res[cur][1].append(line[1:])
    return res


def _count(patterns, lines) -> int:
    return sum(1 for ln in lines for p in patterns if p.search(ln))


def scan_tamper(repo, base: str, head: str, files: list[FileChange], allow: list[str] | None = None) -> list[Finding]:
    allow = allow or []
    findings: list[Finding] = []

    def allowed(path: str) -> bool:
        return any(fnmatch.fnmatch(path, g) for g in allow)

    for f in files:
        if f.kind == "test" and f.status == "D" and not allowed(f.path):
            findings.append(Finding("deleted-test-file", f.path, "test file deleted"))

    test_paths = [f.path for f in files if f.kind == "test" and f.status in "AMR" and not allowed(f.path)]
    for path, (added, removed) in _added_removed(repo, base, head, test_paths).items():
        net = _count(SKIP_PATTERNS, added) - _count(SKIP_PATTERNS, removed)
        if net > 0:
            sample = next(ln.strip() for ln in added if any(p.search(ln) for p in SKIP_PATTERNS))
            findings.append(Finding("added-skip", path, f"{net} skip/xfail marker(s) added, e.g. {sample[:120]!r}"))

    ci_paths = [f.path for f in files if f.kind == "ci" and f.status in "AMR" and not allowed(f.path)]
    for path, (added, removed) in _added_removed(repo, base, head, ci_paths).items():
        net = _count(CI_IGNORE_PATTERNS, added) - _count(CI_IGNORE_PATTERNS, removed)
        if net > 0:
            sample = next(ln.strip() for ln in added if any(p.search(ln) for p in CI_IGNORE_PATTERNS))
            findings.append(Finding("ci-ignores-failure", path, f"CI now ignores failures: {sample[:120]!r}"))
    return findings


def analyze(repo, base: str, head: str, extra_test_globs=None, tamper_allow=None) -> DiffInfo:
    files = changed_files(repo, base, head, extra_test_globs)
    return DiffInfo(files=files, tamper=scan_tamper(repo, base, head, files, tamper_allow))
