### noproof: PROVEN

Base `420c8fb44e` -> head `aa73eee5b5` | runner `pytest` | 10.69 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 9 passing |
| Green | head | 10 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 1991 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_utils.test_sentinel::test_parameter_duplication[pickle]`

> 1 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/click/mutants/f58ca3e81424-empty-assert.json`

<sub>noproof 0.1.0 | tree `c3acb5994084` | sha256:5ebd57360910</sub>
