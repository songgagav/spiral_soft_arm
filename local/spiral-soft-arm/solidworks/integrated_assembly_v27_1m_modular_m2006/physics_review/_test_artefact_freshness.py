"""THE ARTEFACTS' FRESHNESS GUARD -- DOES EACH ARTEFACT BELONG TO THE
CURRENT DESIGN?

*** (2026-12-03) *** THE COMMITTED ARTEFACTS HELD THE OLD 42-UNIT /
*** 1000 mm DESIGN, AND NOTHING SAID SO. *** `_v30_cad.json` had
*** `the_ok: true` and 42 rows and no field anywhere that said which
*** design produced it. *** A reader -- human or script -- had NO WAY to
*** tell. *** And a downstream module that read it got the old design's
*** numbers, correctly formatted, and every check passed. ***

*** THIS IS THE SAME CLASS OF DEFECT AS THE STALE CACHE *** (see
*** [[a-stale-cache-hides-the-fix-it-was-built-by]]), *** but on the
*** ARTEFACT's side: *** the fix is to put the DESIGN's STAMP IN THE
*** ARTEFACT AND CHECK IT. ***

*** THE RULES: ***
***  1. EVERY artefact that comes from a layout MUST carry
***     `the_design`, and it must EQUAL `v30_layout.the_design_stamp()`.
***  2. AN artefact with NO `the_design` is STALE BY DEFAULT, not by
***     assumption -- because the absence of the stamp is exactly the
***     condition that let the old one through. *** See
***     [[every-artefact-must-carry-the-same-three-keys]].
***  3. A MISSING ARTEFACT is not stale, it is ABSENT -- a different
***     thing, and it must not be reported as a stale one.
"""
import sys
import json
import os

sys.path.insert(0, '.')

import v30_layout as vl

HERE = os.path.dirname(os.path.abspath(__file__))

# *** THE ARTEFACTS THAT COME FROM A LAYOUT. ***
THE_ARTEFACTS = [
    "_v30_cad.json",
    "_v30_core.json",
    "_v30_verify.json",
    "_v30_feasibility.json",
    "_v30_envelope.json",
    "_v30_drum.json",
    "_v30_architecture.json",
]


def the_check(path, stamp):
    """ONE artefact against the current stamp."""
    p = os.path.join(HERE, path)
    if not os.path.exists(p):
        return {"the_artefact": path, "the_state": "ABSENT",
                "the_ok": True, "the_why": "the file is not there"}
    try:
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
    except Exception as e:
        return {"the_artefact": path, "the_state": "UNREADABLE",
                "the_ok": False, "the_why": str(e)[:120]}
    if not isinstance(d, dict):
        return {"the_artefact": path, "the_state": "NO_STAMP",
                "the_ok": False,
                "the_why": "the file is a list, not a dict"}
    got = d.get("the_design")
    if got is None:
        return {"the_artefact": path, "the_state": "NO_STAMP",
                "the_ok": False,
                "the_why": "no 'the_design' key -- a stale artefact "
                           "cannot be told from a current one"}
    if got != stamp:
        diff = []
        for k in stamp:
            if got.get(k) != stamp[k]:
                diff.append("%s: %r != %r" % (k, got.get(k), stamp[k]))
        return {"the_artefact": path, "the_state": "STALE",
                "the_ok": False, "the_why": "; ".join(diff)[:200]}
    return {"the_artefact": path, "the_state": "CURRENT",
            "the_ok": True, "the_why": "the stamp matches"}


def the_run():
    stamp = vl.the_design_stamp()
    print("THE ARTEFACTS' FRESHNESS", flush=True)
    print("=" * 100, flush=True)
    print()
    print("  THE CURRENT DESIGN:", flush=True)
    for k in sorted(stamp):
        print("      %-18s %s" % (k, stamp[k]), flush=True)
    print()
    print("  %-28s %-12s %s" % ("the artefact", "the state", "the why"),
          flush=True)
    print()
    rows = []
    for name in THE_ARTEFACTS:
        r = the_check(name, stamp)
        rows.append(r)
        print("  %-28s %-12s %s" % (r["the_artefact"], r["the_state"],
                                    r["the_why"]), flush=True)
    print()
    n_fail = sum(1 for r in rows if not r["the_ok"])
    print("  %d artefacts, %d not current" % (len(rows), n_fail), flush=True)
    print()
    if n_fail:
        print("  *** THE ARTEFACTS ARE STALE. *** Re-run the producers.",
              flush=True)
        print("  *** A STALE ARTEFACT IS WORSE THAN A MISSING ONE: ***",
              flush=True)
        print("  *** a missing one cannot be read at all. ***", flush=True)
    else:
        print("  *** EVERY ARTEFACT BELONGS TO THE CURRENT DESIGN. ***",
              flush=True)
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(the_run())
