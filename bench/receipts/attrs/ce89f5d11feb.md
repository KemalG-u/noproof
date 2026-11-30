### noproof: PROVEN

Base `eccd966d80` -> head `ce89f5d11f` | runner `pytest` | 24.17 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 2 failing, 405 passing |
| Green | head | 407 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 1373 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_functional.TestFunctional::test_frozen_instance[FrozenToo]`
- `tests.test_functional.TestFunctional::test_frozen_instance[Frozen]`

> 2 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/attrs/ce89f5d11feb.json`

<sub>noproof 0.1.0 | tree `7fda7cabe8e5` | sha256:1b651cd41771</sub>
