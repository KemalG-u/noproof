"""noproof: no proof, no PR.

An agent's bug fix must show its test failing before the fix and passing
after it, with nothing else breaking, or the pull request never opens.
"""

__version__ = "0.1.0"

VERDICTS = ("PROVEN", "WEAK", "NO-PROOF", "TAMPERED", "ENV-ERROR")
# EXEMPT is not a verdict about proof; it marks diffs that need none
# (docs-only, tests-only that pass).
EXEMPT = "EXEMPT"
