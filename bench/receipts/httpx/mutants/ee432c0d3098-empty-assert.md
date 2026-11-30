### noproof: NO-PROOF

Base `df5dbc0558` -> head `a48ac57fed` | runner `pytest` | 13.66 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 35 passing |
| Green | head | 35 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 823 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/httpx/mutants/ee432c0d3098-empty-assert.json`

<sub>noproof 0.1.0 | tree `bac42724eb58` | sha256:efd914c4e3ea</sub>
