### noproof: NO-PROOF

Base `05ff970926` -> head `b7185c2d59` | runner `pytest` | 12.11 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 113 passing |
| Green | head | 113 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 933 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/rich/mutants/39ee57dfe706-empty-assert.json`

<sub>noproof 0.1.0 | tree `6988f996d711` | sha256:9299a3f74928</sub>
