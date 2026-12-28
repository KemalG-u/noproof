### noproof: NO-PROOF

Base `5eba2c87f3` -> head `a96283376f` | runner `pytest` | 12.97 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 578 passing, 2 failing |

> tests-only change and the tests do not pass: pint.testsuite.test_quantity.TestCompareNeutral::test_offset_zero_equal_offset_zero, pint.testsuite.test_quantity.TestCompareNeutral::test_offset_zero_equal_offset_zero_NP

Replay: `noproof replay bench/receipts/pint/mutants/12b327b1f55f-drop-fix.json`

<sub>noproof 0.1.0 | tree `573190116557` | sha256:9581ac71e044</sub>
