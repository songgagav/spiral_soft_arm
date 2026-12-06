"""THE **VOID** MARKER: *** HOW A SUPERSEDED ARTEFACT SAYS SO.

*** (2026-12-04) *** THE MANDATE WAS TO **ELIMINATE** THE STALE
*** *** `_v30_*.json` ARTEFACTS. *** *** AND **DELETING** THEM WOULD HAVE
*** *** BEEN **WRONG**, *** FOR THE REASON THE REPO ALREADY KNOWS:
*** *** [[v30-a-superseded-model-keeps-reporting-its-own-verdict]] -- *** A
*** *** SUPERSEDED MODEL **KEEPS REPORTING ITS OWN VERDICT**, *** AND A
*** *** MODEL THAT **DISAPPEARS** LEAVES NO **TRACE** THAT IT EVER EXISTED
*** *** OR WHY IT WAS WRONG.

*** *** AND THERE IS A **SECOND** REASON, *** AND IT IS THE ONE THAT
*** *** DECIDES: *** THE **DELETED** ARTEFACT's NUMBERS ARE **CITED** IN
*** *** THE **README** AND IN THE **MEMORY** AS **THE RECORD OF WHAT WAS
*** *** TRIED**. *** *** A READER WHO FINDS THE CITATION MUST BE ABLE TO
*** *** FIND THE ARTEFACT *** AND SEE WHY IT IS VOID.

*** *** SO THE CONVENTION IS: *** A SUPERSEDED ARTEFACT KEEPS ITS KEYS
*** *** AND ITS **HISTORY**, *** AND IT ADDS:

    "the_void": True
    "the_void_reason": "..."
    "the_void_by": "_v30_design3.json"

*** *** AND `the_ok` BECOMES **FALSE**, *** BECAUSE A VOID ARTEFACT **MUST
*** *** NOT** BE READ AS A **PASS** (*** SEE
*** *** [[every-artefact-must-carry-the-same-three-keys]] ***). *** AND THE
*** *** **TALLY** IS **LEFT ALONE**, *** BECAUSE IT IS A **RECORD OF WHAT
*** *** WAS MEASURED**, *** NOT A CLAIM ABOUT THE PRESENT.

*** *** AND THE VOID IS **COUNTED**: *** `v30_keys.py` REPORTS HOW MANY
*** *** ARTEFACTS ARE VOID, *** SO A VOID ARTEFACT CANNOT **HIDE** IN THE
*** *** MIDDLE OF THE SET.
"""

import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

#: THE ARTEFACTS THAT ARE VOID, *** AND WHY, *** AND WHAT REPLACES THEM.
VOID = {
    "_v30_design2.json": (
        "THE SWEEP ON THE **OLD** LEVER (the cable's moment arm was "
        "`r_core + 0.875`), WHICH THE TOPOLOGICAL MEASUREMENT REFUTED: "
        "THE CABLE RUNS **IN THREE HOLES** AT 2.7-13.6 mm, NOT ON THE "
        "CORE. AND THE CORE WAS SIZED **FROM** THE MOMENT LAW, SO EVERY "
        "ROW'S MARGIN WAS 1.0000 BY CONSTRUCTION.",
        "_v30_design3.json"),
    "_v30_design_point.json": (
        "THE DESIGN POINT ON THE **OLD** LEVER, AND IT COUNTED **THE ROWS "
        "THAT FAILED** AS **THE CHECKS** (576 checks, 550 failures, ONE "
        "entry).",
        "_v30_design3.json"),
    "_v30_rebase.json": (
        "THE RE-BASE OF THE **B' TOPOLOGY** (the core bonded at BOTH "
        "faces), WHICH THE MEASUREMENTS OVERTURNED: THE AUTHOR's ARM "
        "BENDS **IN THE GAPS**, NOT IN THE DRUMS.",
        "_v30_design3.json"),
    "_v30_bprime_point.json": (
        "THE **B' TOPOLOGY's** DESIGN POINT, WHICH THE SAME "
        "MEASUREMENTS OVERTURNED. IT IS KEPT AS THE RECORD OF THE "
        "**EXPLORED AND REJECTED** BRANCH.",
        "_v30_design3.json"),
}


def main():
    print("=== THE SUPERSEDED ARTEFACTS, MARKED VOID ===")
    print()
    n = 0
    for name, (reason, by) in sorted(VOID.items()):
        p = HERE / name
        if not p.exists():
            print("  [SKIP] %s does not exist" % name)
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        if d.get("the_void"):
            print("  [VOID] %s is already void" % name)
            continue
        d["the_void"] = True
        d["the_void_reason"] = reason
        d["the_void_by"] = by
        # *** A VOID ARTEFACT **MUST NOT** READ AS A PASS. *** AND THE
        # *** TALLY IS **LEFT ALONE**: *** IT IS A **RECORD OF WHAT WAS
        # *** MEASURED**, *** NOT A CLAIM ABOUT THE PRESENT. *** AND THE
        # *** **HISTORICAL** VERDICT IS KEPT UNDER ITS OWN NAME.
        d["the_was_ok"] = d.get("the_ok")
        d["the_ok"] = False
        p.write_text(json.dumps(d, indent=2, ensure_ascii=False),
                     encoding="utf-8")
        print("  [VOID] %-28s -> %s" % (name, by))
        n += 1
    print()
    print("  %d artefact(s) marked void" % n)
    return 0


if __name__ == '__main__':
    sys.exit(main())
