### noproof: NO-PROOF

Base `cc7e235fc2` -> head `d7c37a87d7` | runner `go` | 1.92 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 299 passing |
| Green | head | 299 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 285 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/cobra/mutants/6b0bd3076cfa-empty-assert.json`

<sub>noproof 0.1.0 | tree `26917dbfb849` | sha256:8744d3a43397</sub>
