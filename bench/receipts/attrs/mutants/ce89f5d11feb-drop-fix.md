### noproof: NO-PROOF

Base `eccd966d80` -> head `0f8e468343` | runner `pytest` | 1.62 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 405 passing, 2 failing |

> tests-only change and the tests do not pass: tests.test_functional.TestFunctional::test_frozen_instance[FrozenToo], tests.test_functional.TestFunctional::test_frozen_instance[Frozen]

Replay: `noproof replay bench/receipts/attrs/mutants/ce89f5d11feb-drop-fix.json`

<sub>noproof 0.1.0 | tree `d7cefce263e7` | sha256:78f2d8f57b24</sub>
