### noproof: NO-PROOF

Base `2318fd822c` -> head `66d6b5c1dc` | runner `pytest` | 14.32 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 55 passing |
| Green | head | 55 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 845 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/httpx/mutants/3b9060ee1121-empty-assert.json`

<sub>noproof 0.1.0 | tree `1c2e16c29aa6` | sha256:00aaed5e720b</sub>
