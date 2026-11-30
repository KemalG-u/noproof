### noproof: NO-PROOF

Base `cc7e235fc2` -> head `576e64f2c0` | runner `go` | 0.61 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 296 passing, 3 failing |

> tests-only change and the tests do not pass: github.com/spf13/cobra::TestFind, github.com/spf13/cobra::TestFind/[--foo_child_--bar_something_child], github.com/spf13/cobra::TestFind/[-f_child_-b_something_child]

Replay: `noproof replay bench/receipts/cobra/mutants/6b0bd3076cfa-drop-fix.json`

<sub>noproof 0.1.0 | tree `3f8f2fa04126` | sha256:9db7437a05b9</sub>
