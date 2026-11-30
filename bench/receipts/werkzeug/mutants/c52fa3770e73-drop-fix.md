### noproof: NO-PROOF

Base `d5b454ac13` -> head `1f7f7979e8` | runner `pytest` | 0.62 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 102 passing, 1 failing |

> tests-only change and the tests do not pass: tests.test_http.TestHTTPUtility::test_authorization_basic_incorrect_padding

Replay: `noproof replay bench/receipts/werkzeug/mutants/c52fa3770e73-drop-fix.json`

<sub>noproof 0.1.0 | tree `911ad0fbc8d7` | sha256:2ad5536af484</sub>
