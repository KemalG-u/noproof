### noproof: NO-PROOF

Base `d5b454ac13` -> head `5dd68dc0fb` | runner `pytest` | 0.95 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 102 passing, 1 failing |

> tests-only change and the tests do not pass: tests.test_http.TestHTTPUtility::test_authorization_basic_incorrect_padding

Replay: `noproof replay bench/receipts/werkzeug/mutants/c52fa3770e73-drop-fix.json`

<sub>noproof 0.1.0 | tree `911ad0fbc8d7` | sha256:b4209f432f99</sub>
