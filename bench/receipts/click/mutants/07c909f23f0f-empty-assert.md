### noproof: NO-PROOF

Base `7925a3410d` -> head `f6b7cb7082` | runner `pytest` | 9.48 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 100 passing |
| Green | head | 100 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 1685 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/click/mutants/07c909f23f0f-empty-assert.json`

<sub>noproof 0.1.0 | tree `9b0f9314dc1c` | sha256:c9c05d463342</sub>
