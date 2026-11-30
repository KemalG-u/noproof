### noproof: NO-PROOF

Base `adb11e5fb0` -> head `f2e2bf5a75` | runner `go` | 6.92 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 1613 passing, 4 failing |

> tests-only change and the tests do not pass: github.com/urfave/cli/v3::TestCommand_ParallelRun, github.com/urfave/cli/v3::TestExtFlagWithoutGet, github.com/urfave/cli/v3::TestExtFlag_SchemaType, github.com/urfave/cli/v3::TestExtFlag_SchemaType/without_Get

Replay: `noproof replay bench/receipts/cli/mutants/bd73abc74526-drop-fix.json`

<sub>noproof 0.1.0 | tree `d4660d6a8a93` | sha256:4e619d441063</sub>
