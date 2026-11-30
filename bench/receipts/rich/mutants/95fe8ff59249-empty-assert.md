### noproof: NO-PROOF

Base `4d6d631a3d` -> head `f4ea365ad3` | runner `pytest` | 77.34 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 8 passing |
| Green | head | 8 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 848 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/rich/mutants/95fe8ff59249-empty-assert.json`

<sub>noproof 0.1.0 | tree `53e8799ea5c6` | sha256:c967f97fb68e</sub>
