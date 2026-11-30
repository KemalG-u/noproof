### noproof: PROVEN

Base `37f5b058ee` -> head `03c080cd90` | runner `pytest` | 4.93 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 21 passing |
| Green | head | 22 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 842 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_inheritance.TestInheritance::test_invalid_required`

> 1 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/jinja/mutants/051df10c7b95-empty-assert.json`

<sub>noproof 0.1.0 | tree `9f03f6c4f779` | sha256:c9e3c91af31b</sub>
