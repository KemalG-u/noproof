### noproof: PROVEN

Base `454fcfc92c` -> head `4ab9466ccd` | runner `pytest` | 11.42 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 3 failing, 53 passing |
| Green | head | 56 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 934 passing on base |

Tests that fail before the fix and pass after it:
- `test_cells::test_split_graphemes[\U0001f469\u200d\U0001f527-expected_spans5-2]`
- `test_cells::test_split_graphemes[a\U0001f469\u200d\U0001f527-expected_spans6-3]`
- `test_cells::test_split_graphemes[a\U0001f469\u200d\U0001f527b-expected_spans7-4]`

> 3 test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/rich/mutants/31930ddc842d-empty-assert.json`

<sub>noproof 0.1.0 | tree `035faa30d95d` | sha256:8df131209794</sub>
