### noproof: NO-PROOF

Base `652ec68a24` -> head `5c74410d6c` | runner `pytest` | 2.73 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 706 passing, 2 failing |

> tests-only change and the tests do not pass: tests.test_dataelem.TestDataElement::test_equality_ds_decimal_nan, tests.test_valuerep.TestDSdecimal::test_comparison_with_nan

Replay: `noproof replay bench/receipts/pydicom/mutants/ff1dd5a6dc3b-drop-fix.json`

<sub>noproof 0.1.0 | tree `c39c7c592c40` | sha256:6a2d4ed83eef</sub>
