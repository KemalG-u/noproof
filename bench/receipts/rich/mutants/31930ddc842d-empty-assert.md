### noproof: WEAK

Base `454fcfc92c` -> head `70f74c1d5d` | runner `pytest` | 11.77 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 3 failing, 53 passing |
| Green | head | 56 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 934 passing on base |

> only tests the diff did not add or edit flip from fail to pass: test_cells::test_split_graphemes[\U0001f469\u200d\U0001f527-expected_spans5-2], test_cells::test_split_graphemes[a\U0001f469\u200d\U0001f527-expected_spans6-3], test_cells::test_split_graphemes[a\U0001f469\u200d\U0001f527b-expected_spans7-4]; a changed test must show the bug

Replay: `noproof replay bench/receipts/rich/mutants/31930ddc842d-empty-assert.json`

<sub>noproof 0.1.0 | tree `c062636d8688` | sha256:604ce0514a89</sub>
