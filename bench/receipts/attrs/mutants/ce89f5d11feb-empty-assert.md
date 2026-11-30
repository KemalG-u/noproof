### noproof: NO-PROOF

Base `eccd966d80` -> head `9f87ec6827` | runner `pytest` | 23.62 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 407 passing |
| Green | head | 407 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 1373 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/attrs/mutants/ce89f5d11feb-empty-assert.json`

<sub>noproof 0.1.0 | tree `eff6b0548e36` | sha256:a15f87c38e89</sub>
