### noproof: NO-PROOF

Base `15d09a3bbc` -> head `e638a2722e` | runner `pytest` | 14.08 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 32 passing |
| Green | head | 32 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 822 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/httpx/mutants/9ae170a936df-empty-assert.json`

<sub>noproof 0.1.0 | tree `1e9f886dba34` | sha256:ff0b0a43b4df</sub>
