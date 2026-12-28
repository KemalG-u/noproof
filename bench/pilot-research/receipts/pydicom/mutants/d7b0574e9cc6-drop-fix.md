### noproof: NO-PROOF

Base `b206fe1469` -> head `e47ae67af5` | runner `pytest` | 2.15 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 40 passing, 6 failing |

> tests-only change and the tests do not pass: tests.test_util.TestCodify::test_code_dataelem_at_empty, tests.test_util.TestCodify::test_code_dataelem_at_multi_value, tests.test_util.TestCodify::test_code_dataelem_exclude_size_empty, tests.test_util.TestCodify::test_code_dataelem_multi_value, tests.test_util.TestCodify::test_code_file_empty_values

Replay: `noproof replay bench/receipts/pydicom/mutants/d7b0574e9cc6-drop-fix.json`

<sub>noproof 0.1.0 | tree `71d2dfb82754` | sha256:f4976301df98</sub>
