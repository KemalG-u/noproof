### noproof: PROVEN

Base `102a60b8f1` -> head `d0f471771e` | runner `pytest` | 123.47 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 7 failing, 33 passing |
| Green | head | 40 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 3887 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_util.TestCodify::test_code_dataelem_without_keyword[1572961-DS-1.5]`
- `tests.test_util.TestCodify::test_code_dataelem_without_keyword[1610821-OB-12]`
- `tests.test_util.TestCodify::test_code_dataelem_without_keyword[2621472-OB-12]`
- `tests.test_util.TestCodify::test_code_dataelem_without_keyword[524802-OB-12]`
- `tests.test_util.TestCodify::test_code_dataelem_without_keyword[67109653-FL-1.5]`
- `tests.test_util.TestCodify::test_code_dataelem_without_keyword[805962037-OB-12]`
- `tests.test_util.TestCodify::test_code_dataelem_without_keyword[805963650-US-42]`

> 7 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/pydicom/mutants/b3732c80e0fe-empty-assert.json`

<sub>noproof 0.1.0 | tree `65204c9a0855` | sha256:794775e7a832</sub>
