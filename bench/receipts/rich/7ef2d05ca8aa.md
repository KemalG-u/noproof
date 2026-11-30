### noproof: PROVEN

Base `19c67b9a34` -> head `7ef2d05ca8` | runner `pytest` | 13.07 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 7 passing |
| Green | head | 8 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 955 passing on base |

Tests that fail before the fix and pass after it:
- `test_markdown::test_inline_code_in_table_cells`

> 1 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/rich/7ef2d05ca8aa.json`

<sub>noproof 0.1.0 | tree `4981729a4430` | sha256:2986a7d2aaa0</sub>
