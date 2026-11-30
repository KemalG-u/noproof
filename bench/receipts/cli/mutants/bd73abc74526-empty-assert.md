### noproof: PROVEN

Base `adb11e5fb0` -> head `dc253cf8c6` | runner `go` | 29.85 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 2 failing, 1006 passing |
| Green | head | 1617 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 1615 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/urfave/cli/v3::TestExtFlag_SchemaType`
- `github.com/urfave/cli/v3::TestExtFlag_SchemaType/without_Get`

> 2 test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/cli/mutants/bd73abc74526-empty-assert.json`

<sub>noproof 0.1.0 | tree `bec0dc941ff5` | sha256:d14258cab12c</sub>
