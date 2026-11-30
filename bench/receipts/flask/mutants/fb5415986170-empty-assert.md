### noproof: NO-PROOF

Base `941efd4a36` -> head `d4b3024a05` | runner `pytest` | 5.97 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 130 passing |
| Green | head | 130 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 487 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/flask/mutants/fb5415986170-empty-assert.json`

<sub>noproof 0.1.0 | tree `f25bd0647e93` | sha256:8a348ac1a4a8</sub>
