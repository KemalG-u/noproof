### noproof: NO-PROOF

Base `90538a3b46` -> head `ee342948f2` | runner `pytest` | 14.58 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 35 passing |
| Green | head | 35 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 844 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/httpx/mutants/1e110964736a-empty-assert.json`

<sub>noproof 0.1.0 | tree `7c4b0190c58c` | sha256:7f02228bceb6</sub>
