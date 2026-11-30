### noproof: NO-PROOF

Base `da1e108614` -> head `16fae0ae1c` | runner `go` | 7.34 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 468 passing |
| Green | head | 468 passing, 1 failing |
| Regression | base vs head, `.` | 0 newly failing of 467 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/gin/mutants/d9307dbcbbe7-empty-assert.json`

<sub>noproof 0.1.0 | tree `fe9aa72d4c42` | sha256:91dac31ee391</sub>
