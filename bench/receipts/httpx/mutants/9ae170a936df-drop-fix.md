### noproof: NO-PROOF

Base `15d09a3bbc` -> head `e5e4a37bbb` | runner `pytest` | 1.84 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 31 passing, 1 failing |

> tests-only change and the tests do not pass: tests.test_urlparse::test_param_with_existing_escape_requires_encoding

Replay: `noproof replay bench/receipts/httpx/mutants/9ae170a936df-drop-fix.json`

<sub>noproof 0.1.0 | tree `566a3af49016` | sha256:255cdbe31eb3</sub>
