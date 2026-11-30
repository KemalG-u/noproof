### noproof: NO-PROOF

Base `21cdbfd4a4` -> head `fe0824f92e` | runner `go` | 9.51 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 1610 passing, 5 failing |

> tests-only change and the tests do not pass: github.com/urfave/cli/v3::TestExtFlagMutuallyExclusiveFlagWins, github.com/urfave/cli/v3::TestExtFlagParentFlagWins, github.com/urfave/cli/v3::TestExtFlagParentFlagWins/--verbose, github.com/urfave/cli/v3::TestExtFlagParentFlagWins/-v, github.com/urfave/cli/v3::TestExtFlagRootAndSubcommand

Replay: `noproof replay bench/receipts/cli/mutants/adb11e5fb018-drop-fix.json`

<sub>noproof 0.1.0 | tree `7ee6378816b8` | sha256:7489ae91be09</sub>
