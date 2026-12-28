### noproof: NO-PROOF

Base `4b619464ca` -> head `31e70b88f0` | runner `pytest` | 2.65 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 58 passing, 3 failing |

> tests-only change and the tests do not pass: tests.test_charset.TestCharset::test_embedded_null_in_encoding, tests.test_charset.TestCharset::test_embedded_null_in_encoding_still_invalid, tests.test_charset.TestCharset::test_embedded_null_in_encoding_strict

Replay: `noproof replay bench/receipts/pydicom/mutants/102a60b8f1b0-drop-fix.json`

<sub>noproof 0.1.0 | tree `a49a1ba68309` | sha256:c10771b22ce1</sub>
