### noproof: PROVEN

Base `de8429ffda` -> head `76311a1967` | runner `pytest` | 6.41 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 132 passing |
| Green | head | 133 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 492 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_basic::test_run_from_config[None-None-[::1]:8080-::1-8080]`

> 1 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/flask/mutants/7203feabf723-empty-assert.json`

<sub>noproof 0.1.0 | tree `bc6f785842bc` | sha256:2ad7a9b7b0dd</sub>
