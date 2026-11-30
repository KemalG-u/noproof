### noproof: NO-PROOF

Base `36fe3f7ca9` -> head `ca98143bf6` | runner `pytest` | 13.66 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 54 passing |
| Green | head | 54 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 936 passing on base |

> changed tests already pass without the fix: the test never shows the bug
> dependency manifest changed (pyproject.toml): the tests ran with the environment already installed, not one built from this diff

Replay: `noproof replay bench/receipts/rich/mutants/73ee8232e7ea-empty-assert.json`

<sub>noproof 0.1.0 | tree `369a7d5ca070` | sha256:72b655c8da9d</sub>
