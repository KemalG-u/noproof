### noproof: NO-PROOF

Base `2318fd822c` -> head `fbfe95b92e` | runner `pytest` | 12.53 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 55 passing |
| Green | head | 55 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 845 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/httpx/mutants/3b9060ee1121-empty-assert.json`

<sub>noproof 0.1.0 | tree `7d86c54928b0` | sha256:f6a1ca49973e</sub>
