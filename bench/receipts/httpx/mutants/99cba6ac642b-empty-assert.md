### noproof: NO-PROOF

Base `ca51b4532a` -> head `d3486f560a` | runner `pytest` | 20.11 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 8 passing |
| Green | head | 8 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 849 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/httpx/mutants/99cba6ac642b-empty-assert.json`

<sub>noproof 0.1.0 | tree `162bad60e488` | sha256:e6efd7bbdf1a</sub>
