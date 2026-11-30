### noproof: PROVEN

Base `f9abbbbb48` -> head `a162a487ca` | runner `pytest` | 12.3 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 2 failing, 20 passing |
| Green | head | 22 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 827 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_asgi::test_asgi_exc_no_raise[asyncio]`
- `tests.test_asgi::test_asgi_exc_no_raise[trio]`

> 2 test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/httpx/mutants/a682f6f1c7f1-empty-assert.json`

<sub>noproof 0.1.0 | tree `73d859181429` | sha256:5f3d998286b5</sub>
