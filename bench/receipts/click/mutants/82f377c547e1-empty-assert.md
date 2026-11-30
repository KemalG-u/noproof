### noproof: NO-PROOF

Base `648d7c4038` -> head `bb8c56b3e2` | runner `pytest` | 15.0 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 730 passing |
| Green | head | 730 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 1544 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/click/mutants/82f377c547e1-empty-assert.json`

<sub>noproof 0.1.0 | tree `2efe68b7b240` | sha256:26d77586b40f</sub>
