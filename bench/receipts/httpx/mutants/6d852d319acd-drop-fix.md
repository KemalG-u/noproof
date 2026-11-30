### noproof: NO-PROOF

Base `df5345140e` -> head `98aef9e464` | runner `pytest` | 3.73 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 8 passing, 2 failing |

> tests-only change and the tests do not pass: tests.test_timeouts::test_async_client_new_request_send_timeout[asyncio], tests.test_timeouts::test_async_client_new_request_send_timeout[trio]

Replay: `noproof replay bench/receipts/httpx/mutants/6d852d319acd-drop-fix.json`

<sub>noproof 0.1.0 | tree `51c46b0a1a0a` | sha256:915cfb67c20d</sub>
