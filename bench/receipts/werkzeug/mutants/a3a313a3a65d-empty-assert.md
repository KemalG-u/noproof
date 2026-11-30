### noproof: PROVEN

Base `3712c7b245` -> head `700c783c6d` | runner `pytest` | 27.76 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 58 passing |
| Green | head | 59 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 926 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_test::test_environ_builder_empty_file`

> 1 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/werkzeug/mutants/a3a313a3a65d-empty-assert.json`

<sub>noproof 0.1.0 | tree `a4f983792450` | sha256:fd7da101a219</sub>
