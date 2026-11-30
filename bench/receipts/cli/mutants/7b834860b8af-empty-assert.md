### noproof: PROVEN

Base `6898360ab3` -> head `08fdec0387` | runner `go` | 15.49 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 2 failing, 1618 passing |
| Green | head | 1620 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 1619 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/urfave/cli/v3::TestFishCompletion`
- `github.com/urfave/cli/v3::TestHelpOutput`

> 2 test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/cli/mutants/7b834860b8af-empty-assert.json`

<sub>noproof 0.1.0 | tree `b0037a3d6cdd` | sha256:0bfc3493c94a</sub>
