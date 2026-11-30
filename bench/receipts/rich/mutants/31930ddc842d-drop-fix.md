### noproof: NO-PROOF

Base `454fcfc92c` -> head `d6ccdb6a27` | runner `pytest` | 1.45 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 52 passing, 4 failing |

> tests-only change and the tests do not pass: test_cells::test_split_graphemes[\U0001f469\u200d\U0001f527-expected_spans5-2], test_cells::test_split_graphemes[a\U0001f469\u200d\U0001f527-expected_spans6-3], test_cells::test_split_graphemes[a\U0001f469\u200d\U0001f527b-expected_spans7-4], test_cells::test_zwj

Replay: `noproof replay bench/receipts/rich/mutants/31930ddc842d-drop-fix.json`

<sub>noproof 0.1.0 | tree `9b1dc494afaf` | sha256:dbaa100851b9</sub>
