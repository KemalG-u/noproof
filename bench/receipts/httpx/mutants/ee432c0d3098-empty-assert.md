### noproof: NO-PROOF

Base `df5dbc0558` -> head `e66f3cde0c` | runner `pytest` | 197.51 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 35 passing |
| Green | head | 35 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 821 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/httpx/mutants/ee432c0d3098-empty-assert.json`

<sub>noproof 0.1.0 | tree `6f02153c469c` | sha256:a5710185ab23</sub>
