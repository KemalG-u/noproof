### noproof: NO-PROOF

Base `9b6ddcddb9` -> head `d3b1cbb12c` | runner `go` | 26.92 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 189 passing, 5 failing |

> tests-only change and the tests do not pass: github.com/go-chi/chi/v5/middleware::TestCompressorWildcards, github.com/go-chi/chi/v5/middleware::TestCompressorWildcards/catch-all_wildcard_#1, github.com/go-chi/chi/v5/middleware::TestCompressorWildcards/catch-all_wildcard_#2, github.com/go-chi/chi/v5/middleware::TestCompressorWildcards/invalid_wildcard_#1, github.com/go-chi/chi/v5/middleware::TestCompressorWildcards/invalid_wildcard_#2

Replay: `noproof replay bench/receipts/chi/mutants/38939062c5df-drop-fix.json`

<sub>noproof 0.1.0 | tree `f48089cca518` | sha256:01d9e157ae55</sub>
