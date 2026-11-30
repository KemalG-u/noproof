### noproof: NO-PROOF

Base `735ae2b87f` -> head `d991276070` | runner `go` | 13.21 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 80 passing |
| Green | head | 80 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 77 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/chi/mutants/aba86186a274-empty-assert.json`

<sub>noproof 0.1.0 | tree `360b1128b1f2` | sha256:241f8f832896</sub>
