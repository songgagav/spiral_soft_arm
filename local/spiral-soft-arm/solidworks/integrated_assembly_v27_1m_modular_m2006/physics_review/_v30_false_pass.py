"""THE FALSE-PASS SCANNER: **NO ARTEFACT MAY SAY "FAILED" AND PASS**.

*** *** (2026-12-05) *** TWO OF THE PROJECT's ARTEFACTS **SAID, IN PROSE,
*** *** THAT SOMETHING FAILED, *** AND THEIR VERDICT SAID **PASS**. *** THE
*** *** CAUSE WAS **THE NUMBERS IN THE PROSE**: *** "9 OF 20 DRUMS ARE TOO
*** *** SMALL" CARRIES **9** AND **20**, *** AND THE CHECK WAS
*** *** `min(9, 20) > 0.875` — *** WHICH IS **TRUE**. *** *** SO **A COUNT
*** *** WAS COMPARED AGAINST A **RADIUS**, *** AND A PART THAT **FAILS** READ
*** *** AS A **PASS**.

*** *** AND THE FIX IS **IN THE CHECK** (`v30_check.the_measured`), *** BUT A
*** *** FIX IN THE CHECK **ONLY** PROTECTS THE ARTEFACTS THAT ARE **RE-RUN**
*** *** AFTER IT. *** *** AND THE ARTEFACTS **ALREADY ON DISK** CARRY THE
*** *** FALSE PASS, *** AND **A READER READS THE ARTEFACT**, *** NOT THE CODE.

*** *** SO THIS SCANNER **READS EVERY ARTEFACT** AND REPORTS EVERY ENTRY
*** *** WHOSE **PROSE** SAYS IT FAILED **WHILE ITS VERDICT** SAYS IT PASSED.

*** *** AND THE SCANNER IS ITSELF **A NEGATIVE CONTROL**: *** IT IS GIVEN
*** *** THE TWO KNOWN FALSE PASSES AND IT MUST **FIND** THEM, *** AND IT IS
*** *** GIVEN CLEAN ARTEFACTS AND IT MUST **FIND NOTHING**. *** *** A
*** *** SCANNER THAT FINDS NOTHING IS INDISTINGUISHABLE FROM A BROKEN ONE.
"""

import sys
import json
import io
import glob
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8",
                              errors="replace")

HERE = Path(__file__).resolve().parent

#: THE WORDS THAT MEAN "THE MEASUREMENT SAYS IT FAILED".
FAILURE_WORDS = (
    "failed", "failure", "did not", "didn't", "not measured",
    "too small", "too big", "too large", "too tight", "mismatch",
    "wrong", "refuted", "cannot", "no longer", "is void",
)


#: THE PROSE THAT SAYS "**ZERO** FAILURES", *** WHICH IS **SUCCESS**. ***
_ZERO_FAILURE_PROSE = (
    "0 failures", "0 failed", "no failures", "none failed",
    "0 failure", "0 of 0",
)


def the_prose_reports_a_failure(got) -> bool:
    """DOES THE **PROSE** REPORT A **FAILURE**?

    *** *** (2026-12-05) *** AND THE **FIRST** VERSION OF THIS SCANNER
    *** *** REPORTED **TWO** FALSE POSITIVES: *** "0 FAILURES AT []" AND
    *** *** "0 FAILED" ARE **SUCCESS**, *** NOT FAILURE. *** *** AND A
    *** *** SCANNER THAT FIRES ON **SUCCESS** IS **NO BETTER** THAN ONE
    *** *** THAT FIRES ON **NOTHING**: *** IT IS **NOISE**, *** AND A
    *** *** READER WILL IGNORE IT. ***

    *** AND THE **ZERO** CASES ARE **EXCLUDED BY NAME**, *** NOT BY A
    *** *** REGEX OVER THE NUMBERS, *** BECAUSE "0 OF 20 DRUMS ARE TOO
    *** *** SMALL" IS **NOT** A ZERO CASE *** AND "0 FAILURES" **IS**. ***
    """
    s = str(got).lower()
    for z in _ZERO_FAILURE_PROSE:
        if z in s:
            return False
    return any(w in s for w in FAILURE_WORDS)


def the_scan(root: Path):
    """THE SCAN: EVERY ARTEFACT, EVERY ENTRY."""
    hits = []
    n_artefacts = 0
    n_entries = 0
    for path in sorted(root.glob("_v30_*.json")):
        try:
            d = json.load(open(path, encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        sc = d.get("the_self_check")
        if not isinstance(sc, list):
            continue
        n_artefacts += 1
        for e in sc:
            if not isinstance(e, dict):
                continue
            n_entries += 1
            if e.get("the_pass") is not True:
                continue
            if the_prose_reports_a_failure(e.get("the_got", "")):
                hits.append({"the_file": path.name,
                             "the_check": e.get("the_check"),
                             "the_got": e.get("the_got"),
                             "the_how": e.get("the_how")})
    return n_artefacts, n_entries, hits


def the_negative_control() -> bool:
    """THE CONTROL: THE SCANNER MUST **FIND** A KNOWN FALSE PASS.

    *** AND IT MUST **NOT** FIRE ON A CLEAN ENTRY. *** A SCANNER THAT
    *** FINDS NOTHING IS INDISTINGUISHABLE FROM A BROKEN ONE, *** SO IT IS
    *** GIVEN A FALSE PASS AND IT MUST REPORT IT. ***
    """
    the_bad = {"the_check": "the hole passes the filament",
               "the_expect": "the radius over 0.875 everywhere",
               "the_got": "9 of 20 drums are too small",
               "the_pass": True}
    the_good = {"the_check": "the bore follows the core's law",
                "the_expect": "the residual under 0.02 mm",
                "the_got": "max 0.01803 mm",
                "the_pass": True}
    found = the_prose_reports_a_failure(the_bad["the_got"])
    clean = not the_prose_reports_a_failure(the_good["the_got"])
    return found and clean


def main():
    print("=" * 78)
    print()
    print("THE FALSE-PASS SCANNER")
    print()
    print("=" * 78)
    print()
    ok = the_negative_control()
    print("  the NEGATIVE CONTROL: the scanner finds a known false pass "
          "and leaves a clean entry alone: %s" % ("YES" if ok else "NO"))
    print()
    if not ok:
        print("  *** THE SCANNER ITSELF IS BROKEN ***")
        return 1
    n_artefacts, n_entries, hits = the_scan(HERE)
    print("  %d artefacts, %d entries" % (n_artefacts, n_entries))
    print()
    if not hits:
        print("  *** NO FALSE PASSES: *** no entry's prose reports a "
              "failure while its verdict says it passed")
        print()
        return 0
    for h in hits:
        print("  *** %s ***" % h["the_file"])
        print("     the check: %s" % h["the_check"])
        print("     the got:   %s" % h["the_got"])
        print("     the how:   %s" % h["the_how"])
        print()
    print("  *** %d FALSE PASS(ES) ***" % len(hits))
    print()
    return 1


if __name__ == '__main__':
    sys.exit(main())
