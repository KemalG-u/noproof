### noproof: NO-PROOF

Base `8929d39278` -> head `6a91fa4740` | runner `pytest` | 10.72 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 90 passing |
| Green | head | 90 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 1656 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/click/mutants/762c97eef7c1-empty-assert.json`

<sub>noproof 0.1.0 | tree `b68db420a999` | sha256:aca4a6d1b77f</sub>
