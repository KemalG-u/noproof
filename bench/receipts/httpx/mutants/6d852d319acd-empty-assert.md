### noproof: NO-PROOF

Base `df5345140e` -> head `809e8d095b` | runner `pytest` | 25.35 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 10 passing |
| Green | head | 10 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 856 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/httpx/mutants/6d852d319acd-empty-assert.json`

<sub>noproof 0.1.0 | tree `bbaa94629053` | sha256:ff363aacd06f</sub>
