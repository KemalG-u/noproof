### noproof: NO-PROOF

Base `eccd966d80` -> head `809de1a656` | runner `pytest` | 1.67 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 405 passing, 2 failing |

> tests-only change and the tests do not pass: tests.test_functional.TestFunctional::test_frozen_instance[FrozenToo], tests.test_functional.TestFunctional::test_frozen_instance[Frozen]

Replay: `noproof replay bench/receipts/attrs/mutants/ce89f5d11feb-drop-fix.json`

<sub>noproof 0.1.0 | tree `d7cefce263e7` | sha256:c0d72cca29b6</sub>
