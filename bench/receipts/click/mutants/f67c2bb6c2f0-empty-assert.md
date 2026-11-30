### noproof: NO-PROOF

Base `6d5bac5c71` -> head `1051361d9c` | runner `pytest` | 10.85 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 36 passing |
| Green | head | 36 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 2070 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/click/mutants/f67c2bb6c2f0-empty-assert.json`

<sub>noproof 0.1.0 | tree `e79d1b9a8828` | sha256:e225b72cb3a4</sub>
