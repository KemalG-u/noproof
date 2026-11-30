### noproof: NO-PROOF

Base `2e4d4f3896` -> head `b6cf2b0e97` | runner `go` | 8.89 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 462 passing |
| Green | head | 462 passing, 1 failing |
| Regression | base vs head, `.` | 0 newly failing of 459 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/gin/mutants/293ad7edebb3-empty-assert.json`

<sub>noproof 0.1.0 | tree `22c4b89ad144` | sha256:e08c2d7adbf7</sub>
