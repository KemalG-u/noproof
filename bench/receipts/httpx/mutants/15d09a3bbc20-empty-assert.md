### noproof: NO-PROOF

Base `7d7c4f15b8` -> head `f37d3c4b63` | runner `pytest` | 15.34 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 54 passing |
| Green | head | 54 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 816 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/httpx/mutants/15d09a3bbc20-empty-assert.json`

<sub>noproof 0.1.0 | tree `3644fd9e6d22` | sha256:69ddcc060654</sub>
