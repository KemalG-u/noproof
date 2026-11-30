### noproof: NO-PROOF

Base `6eb35881c0` -> head `9d9928181e` | runner `go` | 27.29 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 90 passing, 2 failing |

> tests-only change and the tests do not pass: github.com/go-chi/chi/v5/middleware::TestRouteHeaders, github.com/go-chi/chi/v5/middleware::TestRouteHeaders/empty_router_should_call_next_handler_exactly_once

Replay: `noproof replay bench/receipts/chi/mutants/05f1ef7bb50b-drop-fix.json`

<sub>noproof 0.1.0 | tree `861641c4695a` | sha256:98801b7b3f34</sub>
