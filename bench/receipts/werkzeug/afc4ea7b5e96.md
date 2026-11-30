### noproof: PROVEN

Base `d1f60d68ac` -> head `afc4ea7b5e` | runner `pytest` | 32.26 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 119 passing |
| Green | head | 120 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 939 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_datastructures.TestEnvironHeaders::test_str`

> 1 test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/werkzeug/afc4ea7b5e96.json`

<sub>noproof 0.1.0 | tree `7ae4146eff7a` | sha256:8379f057d513</sub>
