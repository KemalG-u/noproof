### noproof: PROVEN

Base `f9abbbbb48` -> head `8f20b49518` | runner `pytest` | 105.93 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 2 failing, 20 passing |
| Green | head | 22 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 825 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_asgi::test_asgi_exc_no_raise[asyncio]`
- `tests.test_asgi::test_asgi_exc_no_raise[trio]`

> 2 test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/httpx/mutants/a682f6f1c7f1-empty-assert.json`

<sub>noproof 0.1.0 | tree `73d859181429` | sha256:c883b46a096c</sub>
