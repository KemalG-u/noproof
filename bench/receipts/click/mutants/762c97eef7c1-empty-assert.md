### noproof: NO-PROOF

Base `8929d39278` -> head `a6b621c651` | runner `pytest` | 8.77 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 90 passing |
| Green | head | 90 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 1656 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/click/mutants/762c97eef7c1-empty-assert.json`

<sub>noproof 0.1.0 | tree `a1b61a8f91e3` | sha256:b78d70ba2cfa</sub>
