### noproof: PROVEN

Base `ff7c561cf7` -> head `75cfb401f7` | runner `go` | 2.24 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 3 failing, 375 passing |
| Green | head | 378 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 377 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/spf13/cobra::TestPlugin`
- `github.com/spf13/cobra::TestPluginWithSubCommands`
- `github.com/spf13/cobra::TestVersionFlagExecutedDiplayName`

> 3 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/cobra/mutants/5bef9d8d87ad-empty-assert.json`

<sub>noproof 0.1.0 | tree `c371cb97fd98` | sha256:0ba25d752e75</sub>
