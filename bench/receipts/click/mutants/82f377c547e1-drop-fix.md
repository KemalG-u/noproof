### noproof: NO-PROOF

Base `648d7c4038` -> head `74badebcb8` | runner `pytest` | 2.03 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 724 passing, 6 failing |

> tests-only change and the tests do not pass: tests.test_commands::test_deprecated_empty_help_no_leading_space[-True], tests.test_commands::test_deprecated_empty_help_no_leading_space[-USE OTHER COMMAND INSTEAD], tests.test_commands::test_deprecated_empty_help_no_leading_space[None-True], tests.test_commands::test_deprecated_empty_help_no_leading_space[None-USE OTHER COMMAND INSTEAD], tests.test_options::test_deprecated_empty_help_no_leading_space[-True-(DEPRECATED)]

Replay: `noproof replay bench/receipts/click/mutants/82f377c547e1-drop-fix.json`

<sub>noproof 0.1.0 | tree `19eda18e4e8b` | sha256:3b548403e633</sub>
