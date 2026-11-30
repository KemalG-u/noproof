### noproof: NO-PROOF

Base `bb695aaecd` -> head `0cd94fe914` | runner `pytest` | 36.83 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 676 passing |
| Green | head | 676 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 2099 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/click/mutants/c53d3732b98c-empty-assert.json`

<sub>noproof 0.1.0 | tree `bff0b755e140` | sha256:bdecfc3f1296</sub>
