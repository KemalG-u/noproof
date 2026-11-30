### noproof: PROVEN

Base `adf2bb21e5` -> head `21cdbfd4a4` | runner `go` | 30.13 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 4 failing, 1607 passing |
| Green | head | 1611 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 1610 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/urfave/cli/v3::TestExtFlagDefaultNotAccepted`
- `github.com/urfave/cli/v3::TestExtFlagKeepsProgramValue`
- `github.com/urfave/cli/v3::TestExtFlagResetOnRerun`
- `github.com/urfave/cli/v3::TestExtFlagRootAndSubcommand`

> 4 test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/cli/21cdbfd4a43c.json`

<sub>noproof 0.1.0 | tree `208f7e93debf` | sha256:fe968b1355cb</sub>
