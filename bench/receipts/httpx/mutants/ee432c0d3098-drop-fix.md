### noproof: NO-PROOF

Base `df5dbc0558` -> head `0805231391` | runner `pytest` | 8.8 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 33 passing, 2 failing |

> tests-only change and the tests do not pass: tests.test_urlparse::test_path_percent_encoding, tests.test_urlparse::test_query_percent_encoding

Replay: `noproof replay bench/receipts/httpx/mutants/ee432c0d3098-drop-fix.json`

<sub>noproof 0.1.0 | tree `1a3684ad5eea` | sha256:b7070b0690a9</sub>
