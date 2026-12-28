### noproof: NO-PROOF

Base `102a60b8f1` -> head `184b4feb24` | runner `pytest` | 1.83 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 33 passing, 7 failing |

> tests-only change and the tests do not pass: tests.test_util.TestCodify::test_code_dataelem_without_keyword[1572961-DS-1.5], tests.test_util.TestCodify::test_code_dataelem_without_keyword[1610821-OB-12], tests.test_util.TestCodify::test_code_dataelem_without_keyword[2621472-OB-12], tests.test_util.TestCodify::test_code_dataelem_without_keyword[524802-OB-12], tests.test_util.TestCodify::test_code_dataelem_without_keyword[67109653-FL-1.5]

Replay: `noproof replay bench/receipts/pydicom/mutants/b3732c80e0fe-drop-fix.json`

<sub>noproof 0.1.0 | tree `42857e359fac` | sha256:ab07d62a63fc</sub>
