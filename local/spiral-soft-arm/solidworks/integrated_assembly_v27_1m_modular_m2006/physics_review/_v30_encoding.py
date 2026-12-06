"""THE ENCODING GUARD: NO MARKDOWN MAY CARRY A REPLACEMENT CHARACTER.

*** *** (2026-12-05) *** THE README CARRIED **ELEVEN** U+FFFD **REPLACEMENT
*** *** CHARACTERS **IN FIVE PLACES**, *** AND THE BALL-SEAT DESIGN CARRIED
*** *** **TWO** MORE. *** *** AND **NOTHING FLAGGED THEM**: *** A CHINESE
*** *** SENTENCE THAT **LOSES A CHARACTER** TO AN ENCODING ROUND-TRIP
*** *** **STILL READS AS CHINESE**, *** SO A HUMAN SKIM DOES NOT SEE IT,
*** *** AND A TEST THAT ONLY CHECKS "THE FILE IS UTF-8" **PASSES**.

*** *** AND THIS IS THE **SAME SHAPE** OF DEFECT AS THE PROJECT's OTHER
*** *** RULES: *** A CHECK MUST **MEASURE AGAINST THE LAW IT VERIFIES**, ***
*** *** AND A CHECK THAT **CANNOT FAIL** IS NOT A CHECK. *** *** A
*** *** BYTE-ORDER CHECK CANNOT FAIL **ON A FILE THAT DECODED FINE**, *** SO
*** *** THE CHECK IS ON THE **CODE POINT**: *** U+FFFD IS THE UNICODE
*** *** "REPLACEMENT CHARACTER", *** AND IT **IS** THE SIGN THAT A
*** *** DECODING **FAILED** SOMEWHERE EARLIER IN THE PIPELINE.

*** *** AND THE SCAN MUST COVER **EVERY** MARKDOWN FILE, *** NOT JUST THE
*** *** README: *** THE BALL-SEAT DESIGN IS **NOT** IN THE README, *** AND IT
*** *** HAD THE SAME DEFECT.
"""

import sys
import io
import glob
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]

#: THE FILE PATTERNS THE SCAN COVERS.
PATTERNS = ["**/*.md"]


def the_scan(root: Path):
    """THE SCAN: EVERY MARKDOWN FILE, AND EVERY U+FFFD IN IT."""
    hits = []
    n_files = 0
    for pat in PATTERNS:
        for path in root.glob(pat):
            # *** THE .git DIRECTORY IS NOT A SOURCE. ***
            if ".git" in path.parts:
                continue
            try:
                s = path.read_text(encoding="utf-8")
            except Exception as e:
                hits.append({"the_file": str(path), "the_n": -1,
                             "the_detail": "THE FILE DID NOT DECODE: %s" % e})
                continue
            n_files += 1
            n = s.count("�")
            if n:
                hits.append({"the_file": str(path), "the_n": n,
                             "the_detail": "U+FFFD"})
    return n_files, hits


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO
    n_files, hits = the_scan(root)
    print("THE ENCODING SCAN: %d markdown files under %s" % (n_files, root))
    print()
    if not hits:
        print("  *** NO REPLACEMENT CHARACTERS: *** every file decodes clean")
        print()
        return 0
    for h in hits:
        print("  *** %s: %d (%s) ***"
              % (h["the_file"], h["the_n"], h["the_detail"]))
    print()
    print("  *** %d FILE(S) WITH A REPLACEMENT CHARACTER ***" % len(hits))
    print()
    return 1


if __name__ == '__main__':
    sys.exit(main())
