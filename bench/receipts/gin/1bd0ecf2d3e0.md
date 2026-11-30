### noproof: NO-PROOF

Base `3b08cd7235` -> head `1bd0ecf2d3` | runner `go` | 7.91 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 484 passing |
| Green | head | 484 passing, 1 failing |
| Regression | base vs head, `.` | 0 newly failing of 483 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/gin/1bd0ecf2d3e0.json`

<sub>noproof 0.1.0 | tree `f3b5221766f5` | sha256:d3986a182fa5</sub>
