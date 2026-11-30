### noproof: PROVEN

Base `53e632c521` -> head `8942c564d7` | runner `pytest` | 19.37 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 3 failing, 64 passing |
| Green | head | 67 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 1326 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_converters.TestConverter::test_works_as_adapter`
- `tests.test_setattr.TestSetAttr::test_pipe`
- `tests.test_setattr.TestSetAttr::test_setattr_converter_piped`

> 3 test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/attrs/mutants/6fda0a4e086b-empty-assert.json`

<sub>noproof 0.1.0 | tree `03c00066d15c` | sha256:c6c9b5dcf088</sub>
