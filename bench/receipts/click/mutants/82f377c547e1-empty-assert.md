### noproof: NO-PROOF

Base `648d7c4038` -> head `a6a6c7fc52` | runner `pytest` | 12.3 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 730 passing |
| Green | head | 730 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 1632 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/click/mutants/82f377c547e1-empty-assert.json`

<sub>noproof 0.1.0 | tree `b95c79a3a40f` | sha256:7735a634b687</sub>
