### noproof: PROVEN

Base `37f5b058ee` -> head `c4ff32e36f` | runner `pytest` | 10.77 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 21 passing |
| Green | head | 22 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 842 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_inheritance.TestInheritance::test_invalid_required`

> 1 test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/jinja/mutants/051df10c7b95-empty-assert.json`

<sub>noproof 0.1.0 | tree `a9c4e23f11a4` | sha256:edf1aa3de134</sub>
