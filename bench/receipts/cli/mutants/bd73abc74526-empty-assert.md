### noproof: PROVEN

Base `adb11e5fb0` -> head `e713ebded7` | runner `go` | 21.41 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 3 failing, 1614 passing |
| Green | head | 1617 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 1615 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/urfave/cli/v3::TestExtFlag_SchemaType`
- `github.com/urfave/cli/v3::TestExtFlag_SchemaType/without_Get`

> 2 changed test(s) fail before the fix and pass after it; no regressions
> 1 untouched test(s) also flip from fail to pass (not counted as proof): github.com/urfave/cli/v3::TestCommand_ParallelRun

Replay: `noproof replay bench/receipts/cli/mutants/bd73abc74526-empty-assert.json`

<sub>noproof 0.1.0 | tree `bec0dc941ff5` | sha256:66ec295db61f</sub>
