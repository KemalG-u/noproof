### noproof: PROVEN

Base `4b619464ca` -> head `24d33b8c1b` | runner `pytest` | 128.47 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 60 passing |
| Green | head | 61 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 3884 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_charset.TestCharset::test_embedded_null_in_encoding_still_invalid`

> 1 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/pydicom/mutants/102a60b8f1b0-empty-assert.json`

<sub>noproof 0.1.0 | tree `2f0851fa6072` | sha256:68d566d79d19</sub>
