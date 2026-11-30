### noproof: NO-PROOF

Base `08a7bc6d2a` -> head `4a290cc967` | runner `pytest` | 9.37 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 8 passing |
| Green | head | 8 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 2000 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/click/mutants/fc518e41218b-empty-assert.json`

<sub>noproof 0.1.0 | tree `092f23b4abed` | sha256:74d8485844a9</sub>
