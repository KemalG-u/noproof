### noproof: PROVEN

Base `6898360ab3` -> head `d6dd6db67c` | runner `go` | 14.65 s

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

<sub>noproof 0.1.0 | tree `b0037a3d6cdd` | sha256:a0104262f5c7</sub>
