### noproof: PROVEN

Base `6898360ab3` -> head `8205746bb3` | runner `go` | 16.63 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 2 failing, 1618 passing |
| Green | head | 1620 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 1619 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/urfave/cli/v3::TestFishCompletion`
- `github.com/urfave/cli/v3::TestHelpOutput`

> 2 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/cli/mutants/7b834860b8af-empty-assert.json`

<sub>noproof 0.1.0 | tree `b0037a3d6cdd` | sha256:f9e792b7296c</sub>
