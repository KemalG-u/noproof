### noproof: NO-PROOF

Base `293b0229b9` -> head `686244b966` | runner `go` | 11.12 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 1619 passing, 4 failing |

> tests-only change and the tests do not pass: github.com/urfave/cli/v3::TestHelpCommand_NestedPath, github.com/urfave/cli/v3::TestHelpCommand_NestedPath/help_flag_with_a_subcommand_path, github.com/urfave/cli/v3::TestHelpCommand_NestedPath/help_with_a_subcommand_alias_in_the_path, github.com/urfave/cli/v3::TestHelpCommand_NestedPath/help_with_a_subcommand_path

Replay: `noproof replay bench/receipts/cli/mutants/1d8baf6f2622-drop-fix.json`

<sub>noproof 0.1.0 | tree `41b8fb2c32b4` | sha256:ef927b30fa8d</sub>
