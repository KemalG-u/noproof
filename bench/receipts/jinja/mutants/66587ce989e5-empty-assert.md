### noproof: NO-PROOF

Base `fbc3a696c7` -> head `28aa81c571` | runner `pytest` | 5.16 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 54 passing |
| Green | head | 54 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 907 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/jinja/mutants/66587ce989e5-empty-assert.json`

<sub>noproof 0.1.0 | tree `3693a3300d84` | sha256:5092e0fb122b</sub>
