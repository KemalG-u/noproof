### noproof: NO-PROOF

Base `21cdbfd4a4` -> head `8cb53e9d3e` | runner `go` | 5.74 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 1610 passing, 5 failing |

> tests-only change and the tests do not pass: github.com/urfave/cli/v3::TestExtFlagMutuallyExclusiveFlagWins, github.com/urfave/cli/v3::TestExtFlagParentFlagWins, github.com/urfave/cli/v3::TestExtFlagParentFlagWins/--verbose, github.com/urfave/cli/v3::TestExtFlagParentFlagWins/-v, github.com/urfave/cli/v3::TestExtFlagRootAndSubcommand

Replay: `noproof replay bench/receipts/cli/mutants/adb11e5fb018-drop-fix.json`

<sub>noproof 0.1.0 | tree `7ee6378816b8` | sha256:46a8ac9ce5de</sub>
