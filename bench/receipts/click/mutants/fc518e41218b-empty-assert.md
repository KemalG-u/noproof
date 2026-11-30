### noproof: NO-PROOF

Base `08a7bc6d2a` -> head `464dec1a9b` | runner `pytest` | 10.63 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 8 passing |
| Green | head | 8 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 2000 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/click/mutants/fc518e41218b-empty-assert.json`

<sub>noproof 0.1.0 | tree `f44d81416e0a` | sha256:ec18a13281fa</sub>
