### noproof: NO-PROOF

Base `7925a3410d` -> head `afab4e2027` | runner `pytest` | 0.77 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 62 passing, 38 failing |

> tests-only change and the tests do not pass: tests.test_utils.test_style::test_styling[styles44-\x1b[38;5;0mx y\x1b[0m], tests.test_utils.test_style::test_styling[styles45-\x1b[48;5;0mx y\x1b[0m], tests.test_utils.test_style::test_styling_invalid_color[-1-bg], tests.test_utils.test_style::test_styling_invalid_color[-1-fg], tests.test_utils.test_style::test_styling_invalid_color[-bg]

Replay: `noproof replay bench/receipts/click/mutants/07c909f23f0f-drop-fix.json`

<sub>noproof 0.1.0 | tree `4efc04512471` | sha256:912e7fc82d57</sub>
