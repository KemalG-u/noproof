### noproof: NO-PROOF

Base `da1e108614` -> head `f8995856e6` | runner `go` | 6.72 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 468 passing |
| Green | head | 468 passing, 1 failing |
| Regression | base vs head, `.` | 0 newly failing of 467 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/gin/mutants/d9307dbcbbe7-empty-assert.json`

<sub>noproof 0.1.0 | tree `fe9aa72d4c42` | sha256:8434bc17a77d</sub>
