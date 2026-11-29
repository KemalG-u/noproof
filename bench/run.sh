#!/usr/bin/env bash
# Replay merged bug fixes of a well-known repo through `noproof prove`.
#
#   bash bench/run.sh --repo click --limit 3
#   bash bench/run.sh --repo click --case c53d3732b98c
#
# Clones into $NOPROOF_BENCH_DIR (default: bench/work), pins the SHA from
# bench/repos.json, picks cases with bench/select.py, writes bench/results.json
# and one receipt per case under bench/receipts/<repo>/.
# Runs other people's test suites: use a sandbox or a throwaway VM.
set -euo pipefail
cd "$(dirname "$0")/.."
PY="${PYTHON:-python3}"
exec "$PY" bench/run_cases.py "$@"
