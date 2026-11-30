### noproof: NO-PROOF

Base `36fe3f7ca9` -> head `b7f7b4c198` | runner `pytest` | 63.81 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 54 passing |
| Green | head | 54 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 929 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/rich/mutants/73ee8232e7ea-empty-assert.json`

<sub>noproof 0.1.0 | tree `53c92078adf0` | sha256:be614f75b67f</sub>
