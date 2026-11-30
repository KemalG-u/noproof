### noproof: NO-PROOF

Base `735ae2b87f` -> head `85e276c3b2` | runner `go` | 3.16 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 77 passing, 3 failing |

> tests-only change and the tests do not pass: github.com/go-chi/chi/v5::TestMountingSelf, github.com/go-chi/chi/v5::TestMountingSelf/direct_self-mount, github.com/go-chi/chi/v5::TestMountingSelf/mount_of_inline_mux_sharing_the_same_tree

Replay: `noproof replay bench/receipts/chi/mutants/aba86186a274-drop-fix.json`

<sub>noproof 0.1.0 | tree `0c08a798274e` | sha256:c5076dbc8606</sub>
