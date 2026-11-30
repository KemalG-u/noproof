### noproof: NO-PROOF

Base `fa1ee70668` -> head `d6d0b0b879` | runner `pytest` | 5.67 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 59 passing |
| Green | head | 59 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 472 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/flask/mutants/d7b6c1f6703d-empty-assert.json`

<sub>noproof 0.1.0 | tree `ae417c5278fb` | sha256:a7c305a76071</sub>
