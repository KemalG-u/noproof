### noproof: NO-PROOF

Base `fa1ee70668` -> head `408596d3a1` | runner `pytest` | 5.29 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 59 passing |
| Green | head | 59 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 472 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/flask/mutants/d7b6c1f6703d-empty-assert.json`

<sub>noproof 0.1.0 | tree `666ab0986149` | sha256:5f1b7c3406b3</sub>
