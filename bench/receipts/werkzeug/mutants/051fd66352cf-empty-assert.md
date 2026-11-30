### noproof: NO-PROOF

Base `795f4eaf6e` -> head `1133c46197` | runner `pytest` | 25.49 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 124 passing |
| Green | head | 124 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 961 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/werkzeug/mutants/051fd66352cf-empty-assert.json`

<sub>noproof 0.1.0 | tree `e169d18e0d73` | sha256:567cc3c626ea</sub>
