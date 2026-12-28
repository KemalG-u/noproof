### noproof: PROVEN

Base `c2a61a9f54` -> head `d74e2bd3a1` | runner `pytest` | 200.95 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 255 passing |
| Green | head | 256 passing, 0 failing |
| Regression | base vs head, `pint` | 0 newly failing of 2808 passing on base |

Tests that fail before the fix and pass after it:
- `pint.testsuite.test_numpy.TestNumpyUnclassified::test_setitem_subclass`

> 1 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/pint/mutants/5eba2c87f340-empty-assert.json`

<sub>noproof 0.1.0 | tree `aa06ac2d3f21` | sha256:ad136ed289b7</sub>
