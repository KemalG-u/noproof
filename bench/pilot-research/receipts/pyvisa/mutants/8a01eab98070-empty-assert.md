### noproof: PROVEN

Base `d0fce604cd` -> head `ae61343b1f` | runner `pytest` | 4.29 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 24 passing |
| Green | head | 25 passing, 0 failing |
| Regression | base vs head, `pyvisa` | 0 newly failing of 122 passing on base |

Tests that fail before the fix and pass after it:
- `pyvisa.testsuite.test_highlevel.TestHighlevel::test_open_resource_attr[a@b]`

> 1 changed test(s) fail before the fix and pass after it; no regressions
> 1 test id(s) from base run under a new id on head (cases were inserted and pytest's positional auto-id shifted, or the test gained a parameter whose cases all pass): pyvisa.testsuite.test_highlevel.TestHighlevel::test_open_resource_attr

Replay: `noproof replay bench/receipts/pyvisa/mutants/8a01eab98070-empty-assert.json`

<sub>noproof 0.1.0 | tree `b76214b0c3cb` | sha256:926db5c3fda7</sub>
