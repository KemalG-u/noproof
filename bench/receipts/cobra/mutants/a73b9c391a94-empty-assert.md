### noproof: PROVEN

Base `df547f5fc6` -> head `351f1c3ac3` | runner `go` | 2.06 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 355 passing |
| Green | head | 356 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 355 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/spf13/cobra::TestPlugin`

> 1 test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/cobra/mutants/a73b9c391a94-empty-assert.json`

<sub>noproof 0.1.0 | tree `79e1a602277e` | sha256:5c3026e382d6</sub>
