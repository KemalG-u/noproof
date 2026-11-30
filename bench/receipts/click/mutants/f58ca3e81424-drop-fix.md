### noproof: NO-PROOF

Base `420c8fb44e` -> head `a02a9fa43e` | runner `pytest` | 0.47 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 7 passing, 3 failing |

> tests-only change and the tests do not pass: tests.test_utils.test_sentinel::test_parameter_duplication[pickle], tests.test_utils.test_sentinel::test_sentinel_duplication_preserves_identity[pickle-Sentinel.FLAG_NEEDS_VALUE], tests.test_utils.test_sentinel::test_sentinel_duplication_preserves_identity[pickle-Sentinel.UNSET]

Replay: `noproof replay bench/receipts/click/mutants/f58ca3e81424-drop-fix.json`

<sub>noproof 0.1.0 | tree `a9429f121b51` | sha256:01156fd34a99</sub>
