"""PATCH THE VERIFY: ONE LIST OF SAMPLED INDICES, FOUR USES.

*** (2026-12-03) *** THE VERIFY SAMPLED THE DRUMS AT THE INDICES
*** *** (0, 10, 20, 30, 40, n-1) IN FOUR PLACES. *** *** THE LIST FIT THE
*** *** OLD 52 UNIT COUNT AND CRASHED WITH AN INDEXERROR AT 30. *** *** A
*** *** HARDCODED INDEX LIST IS A STALE CONSTANT, *** AND THE DESIGN's
*** *** UNIT COUNT IS A PARAMETER. *** *** AND FOUR COPIES OF THE SAME
*** *** LIST IS FOUR COPIES OF A CONSTANT, *** WHICH IS THE SIGNAL TO
*** *** MAKE IT AN IMPORT. *** *** SEE
*** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]]
*** *** AND [[the-design-point-is-a-parameter-not-a-constant]].

*** SO: *** ONE FUNCTION, *** CALLED BY EVERY SAMPLING SITE. *** AND THE
*** *** INDICES ARE THE FRACTIONS OF THE ARM, *** SO THE VERIFY CHECKS
*** *** THE TIP, THREE QUARTERS, THE MIDDLE AND THE ROOT WHATEVER THE
*** *** UNIT COUNT IS -- *** AND THEY NEVER REPEAT, *** because a check
*** *** that samples the same drum three times is one check wearing
*** *** three hats.
"""

import io

p = 'v30_verify.py'
raw = io.open(p, 'r', encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in raw else '\n'

# ---- THE HELPER, PLACED BEFORE "def main" ----
HELPER = (
    "def the_sampled_indices(n):" + nl +
    "    \"\"\"THE DRUMS THE CHECKS SAMPLE, DERIVED FROM THE UNIT COUNT." + nl +
    "" + nl +
    "    *** (2026-12-03) *** THIS USED TO BE THE HARD-CODED LIST" + nl +
    "    *** (0, 10, 20, 30, 40, n-1), IN FOUR PLACES. *** *** IT FIT THE" + nl +
    "    *** OLD 52 UNIT COUNT *** AND CRASHED WITH AN INDEXERROR AT 30" + nl +
    "    *** UNITS. *** *** THE DESIGN's UNIT COUNT IS A PARAMETER, *** so" + nl +
    "    *** THE INDICES MUST BE DERIVED FROM IT. ***" + nl +
    "" + nl +
    "    *** AND ONE LIST IN FOUR PLACES IS FOUR COPIES OF A CONSTANT, ***" + nl +
    "    *** WHICH IS THE SIGNAL TO MAKE IT AN IMPORT. ***" + nl +
    "" + nl +
    "    *** AND THEY NEVER REPEAT: *** A CHECK THAT SAMPLES THE SAME" + nl +
    "    *** DRUM THREE TIMES IS ONE CHECK WEARING THREE HATS." + nl +
    "    \"\"\"" + nl +
    "    _frac = (0.0, 0.25, 0.5, 0.75, 1.0)" + nl +
    "    return sorted(set(min(n - 1, int(round(f * (n - 1))))" + nl +
    "                      for f in _frac))" + nl +
    "" + nl +
    "" + nl +
    "def main() -> int:")

assert raw.count("def main() -> int:") == 1, raw.count("def main() -> int:")
raw = raw.replace("def main() -> int:", HELPER)

# ---- THE FOUR SAMPLING SITES ----
OLD = "    for j in (0, 10, 20, 30, 40, n - 1):"
NEW = "    for j in the_sampled_indices(n):"
n_sites = raw.count(OLD)
assert n_sites == 4, n_sites  # all four
raw = raw.replace(OLD, NEW)

io.open(p, 'w', encoding='utf-8', newline='').write(raw)
print("PATCHED: one helper, %d sites" % n_sites)
