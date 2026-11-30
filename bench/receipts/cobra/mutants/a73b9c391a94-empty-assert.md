### noproof: PROVEN

Base `df547f5fc6` -> head `77cfde8b42` | runner `go` | 5.21 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 355 passing |
| Green | head | 356 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 355 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/spf13/cobra::TestPlugin`

> 1 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/cobra/mutants/a73b9c391a94-empty-assert.json`

<sub>noproof 0.1.0 | tree `79e1a602277e` | sha256:ac7306ee1b48</sub>
