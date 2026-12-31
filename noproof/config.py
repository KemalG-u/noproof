"""`.noproof.toml` settings (all optional).

    runner = "auto"            # auto|pytest|unittest|go|cargo|vitest|jest|cmd
    base = "origin/main"       # default --base
    python = ".venv/bin/python"
    cmd = "make test"          # for runner = "cmd"
    timeout = 900              # seconds per test run
    regression = true          # run the regression comparison
    test_globs = ["e2e/**"]    # extra paths that count as tests

    [gate]
    allow = ["PROVEN", "EXEMPT"]

    [tamper]
    allow = ["tests/legacy/*"]  # paths whose deletions/skips are accepted
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Config:
    runner: str = "auto"
    base: str | None = None
    python: str | None = None
    cmd: str | None = None
    timeout: int = 900
    regression: bool = True
    test_globs: list[str] = field(default_factory=list)
    gate_allow: list[str] = field(default_factory=lambda: ["PROVEN", "EXEMPT"])
    tamper_allow: list[str] = field(default_factory=list)
    source: str | None = None


class ConfigError(ValueError):
    pass


def _string_list(value: object, key: str) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
        raise ConfigError(f".noproof.toml: {key} must be a list of strings, got {value!r}")
    return list(value)


def load(repo: Path) -> Config:
    path = Path(repo) / ".noproof.toml"
    cfg = Config()
    if not path.exists():
        return cfg
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f".noproof.toml: {e}") from e
    cfg.source = str(path)
    for key in ("runner", "base", "python", "cmd"):
        if key in data:
            setattr(cfg, key, str(data[key]))
    if "timeout" in data:
        try:
            cfg.timeout = int(data["timeout"])
        except (TypeError, ValueError) as e:
            raise ConfigError(f".noproof.toml: timeout must be an integer, got {data['timeout']!r}") from e
    if "regression" in data:
        cfg.regression = bool(data["regression"])
    if "test_globs" in data:
        cfg.test_globs = _string_list(data["test_globs"], "test_globs")
    gate = data.get("gate", {})
    if "allow" in gate:
        cfg.gate_allow = [x.upper() for x in _string_list(gate["allow"], "[gate] allow")]
    tamper = data.get("tamper", {})
    if "allow" in tamper:
        cfg.tamper_allow = _string_list(tamper["allow"], "[tamper] allow")
    return cfg
