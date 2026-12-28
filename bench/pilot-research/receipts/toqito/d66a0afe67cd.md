### noproof: PROVEN

Base `9e5d5bfa77` -> head `d66a0afe67` | runner `pytest` | 1093.55 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 75 passing |
| Green | head | 76 passing, 0 failing |
| Regression | base vs head, `toqito` | 0 newly failing of 5302 passing on base |

Tests that fail before the fix and pass after it:
- `toqito.state_opt.tests.test_state_exclusion::test_state_exclusion_ppt_unambiguous_product_states`

> 1 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/toqito/d66a0afe67cd.json`

<sub>noproof 0.1.0 | tree `0df42087c907` | sha256:e95ec288cb11</sub>
