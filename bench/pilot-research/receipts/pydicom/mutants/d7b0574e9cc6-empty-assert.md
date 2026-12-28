### noproof: PROVEN

Base `b206fe1469` -> head `af3440f214` | runner `pytest` | 113.7 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 2 failing, 44 passing |
| Green | head | 46 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 3908 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_util.TestCodify::test_code_file_empty_values`
- `tests.test_util.TestCodify::test_code_file_multi_value_at`

> 2 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/pydicom/mutants/d7b0574e9cc6-empty-assert.json`

<sub>noproof 0.1.0 | tree `b8aed4c96ea0` | sha256:7dbf50073c9d</sub>
