### noproof: NO-PROOF

Base `f9abbbbb48` -> head `a58a42209a` | runner `pytest` | 1.37 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 20 passing, 2 failing |

> tests-only change and the tests do not pass: tests.test_asgi::test_asgi_exc_no_raise[asyncio], tests.test_asgi::test_asgi_exc_no_raise[trio]

Replay: `noproof replay bench/receipts/httpx/mutants/a682f6f1c7f1-drop-fix.json`

<sub>noproof 0.1.0 | tree `88b66efdee5a` | sha256:5a11c8bc86c3</sub>
