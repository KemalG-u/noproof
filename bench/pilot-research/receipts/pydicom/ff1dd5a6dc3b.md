### noproof: PROVEN

Base `652ec68a24` -> head `ff1dd5a6dc` | runner `pytest` | 124.85 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 2 failing, 706 passing |
| Green | head | 708 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 3873 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_dataelem.TestDataElement::test_equality_ds_decimal_nan`
- `tests.test_valuerep.TestDSdecimal::test_comparison_with_nan`

> 2 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/pydicom/ff1dd5a6dc3b.json`

<sub>noproof 0.1.0 | tree `08766e9062d3` | sha256:12fd366ef0c1</sub>
