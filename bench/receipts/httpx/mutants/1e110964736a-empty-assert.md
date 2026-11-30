### noproof: NO-PROOF

Base `90538a3b46` -> head `e799c107f3` | runner `pytest` | 12.52 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 35 passing |
| Green | head | 35 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 844 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/httpx/mutants/1e110964736a-empty-assert.json`

<sub>noproof 0.1.0 | tree `c202c278ae8b` | sha256:6d072ce70707</sub>
