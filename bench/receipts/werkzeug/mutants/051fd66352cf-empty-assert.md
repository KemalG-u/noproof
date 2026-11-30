### noproof: NO-PROOF

Base `795f4eaf6e` -> head `063203d2d0` | runner `pytest` | 46.16 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 124 passing |
| Green | head | 124 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 962 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/werkzeug/mutants/051fd66352cf-empty-assert.json`

<sub>noproof 0.1.0 | tree `fe389a04c5c5` | sha256:f24455432cb5</sub>
