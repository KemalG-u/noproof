### noproof: NO-PROOF

Base `bc02284e9d` -> head `77e86fdcb1` | runner `go` | 12.59 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 76 passing |
| Green | head | 76 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 71 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/chi/mutants/29164f023bf9-empty-assert.json`

<sub>noproof 0.1.0 | tree `27d814a2b6f5` | sha256:fd7b917599f8</sub>
