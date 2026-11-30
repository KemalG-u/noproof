### noproof: NO-PROOF

Base `07c7d5730a` -> head `493b25dd7b` | runner `pytest` | 1.19 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 188 passing, 2 failing |

> tests-only change and the tests do not pass: tests.test_basic::test_server_name_matching[False-False-default-default-default], tests.test_basic::test_server_name_matching[False-True-default-abc-default]

Replay: `noproof replay bench/receipts/flask/mutants/4995a775df21-drop-fix.json`

<sub>noproof 0.1.0 | tree `54665b7070a8` | sha256:280531a01756</sub>
