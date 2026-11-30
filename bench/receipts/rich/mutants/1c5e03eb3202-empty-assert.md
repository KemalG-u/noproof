### noproof: NO-PROOF

Base `fe55a131c2` -> head `86bc51d540` | runner `pytest` | 11.64 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 22 passing |
| Green | head | 22 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 929 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/rich/mutants/1c5e03eb3202-empty-assert.json`

<sub>noproof 0.1.0 | tree `1242d83086f3` | sha256:ddc156f2e648</sub>
