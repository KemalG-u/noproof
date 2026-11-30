### noproof: NO-PROOF

Base `2e4d4f3896` -> head `75a4084fcc` | runner `go` | 7.63 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 462 passing |
| Green | head | 462 passing, 1 failing |
| Regression | base vs head, `.` | 0 newly failing of 459 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/gin/mutants/293ad7edebb3-empty-assert.json`

<sub>noproof 0.1.0 | tree `22c4b89ad144` | sha256:802f813f5c08</sub>
