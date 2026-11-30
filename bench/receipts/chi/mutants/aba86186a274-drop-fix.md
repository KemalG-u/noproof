### noproof: NO-PROOF

Base `735ae2b87f` -> head `41f930aa2a` | runner `go` | 4.03 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 77 passing, 3 failing |

> tests-only change and the tests do not pass: github.com/go-chi/chi/v5::TestMountingSelf, github.com/go-chi/chi/v5::TestMountingSelf/direct_self-mount, github.com/go-chi/chi/v5::TestMountingSelf/mount_of_inline_mux_sharing_the_same_tree

Replay: `noproof replay bench/receipts/chi/mutants/aba86186a274-drop-fix.json`

<sub>noproof 0.1.0 | tree `0c08a798274e` | sha256:2ab2f340c6e0</sub>
