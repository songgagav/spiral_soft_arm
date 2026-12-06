"""THE V30's DEAD BRANCH: THE **CURVED-CORE** TOPOLOGY, AND WHY IT IS VOID.

*** (2026-12-05) *** THIS MODULE IS **THE ONE PLACE** THAT SAYS WHY THE
*** **`v30_layout` / `v30_core` / `v30_solve` / `v30_spine` / `v30_cad`**
*** BRANCH IS **VOID**. *** *** AND IT EXISTS AS A MODULE, NOT A NOTE,
*** BECAUSE **FIVE PRODUCERS** WRITE ARTEFACTS FROM THAT BRANCH, *** AND
*** FIVE COPIES OF THE REASON **WOULD DRIFT**. *** SEE
*** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].

*** THE REASON, IN ONE PARAGRAPH. ***

*** THE BRANCH DESCRIBES **A DIFFERENT MACHINE**. *** IT BUILDS AN ARM
*** WHOSE **CORE IS A CURVE** AND WHOSE **DRUMS ARE STRAIGHT** (*** THE
*** CORE IS BONDED INTO **ONE** END FACE AND BENDS THROUGH THE BORE ***),
*** WITH THE FREE SPAN BEING **THE ARC'S LENGTH** `R*Theta`. *** BUT THE
*** MEASUREMENTS ON THE AUTHOR's OWN 3-CABLE STL SHOW THE OPPOSITE:
*** THE ARM IS **STRAIGHT** (*** THE CORE's CENTRELINE DEVIATES BY
*** 0.00004 mm ***), EACH DRUM IS A **BARREL SLEEVE** TAPERING TO THE
*** CORE's OWN RADIUS, AND THE BORE IS A **PRESS FIT**. *** *** SO THE
*** GAP IS THE **PIVOT CLEARANCE**, *** NOT A BEND, *** AND THE CORE's
*** BEND IS TAKEN UP OVER **THE WHOLE CELL** -- `L_drum + L_gap`. ***

*** SEE [[the-authors-arm-is-a-straight-barrel-sleeve-arm]],
*** [[the-cell-law-is-the-law-that-fits-the-author]],
*** [[both-topologies-fail-so-the-architecture-must-change]].

*** AND THE SECOND REASON, WHICH IS THE ONE THAT MADE IT **FAIL**. ***

*** THE BRANCH SIZES THE CORE AGAINST **THE MOTOR AT STALL**. *** THE
*** M2006's STALL ROOT TENSION IS **51.1475 N**, *** BUT THE DESIGN's OWN
*** **DUTY** IS **3.02 %** -- *** THE ROOT's TENSION IS **1.55 N**. *** AND
*** THE STRESS GOES AS `M^(1/4)`, *** SO THE DUTY's FACTOR IS **0.4169**.
*** *** SO THE BRANCH's **32.3849 MPa** IS THE **STALL** CASE OVER THE
*** **ARC** SPAN, *** NOT THE DESIGN's CASE. *** *** ON THE BRANCH's OWN
*** GEOMETRY BUT WITH THE **DESIGN's LOAD CASE**, THE **CELL** SPAN
*** GIVES **10.4490 MPa** -- A MARGIN OF **1.9696**. ***

*** SEE [[the-v30-core-fails-because-it-is-sized-for-the-motor-at-stall]],
*** [[the-v30-core-is-sized-against-the-motor-not-the-weight]].

*** AND THE THIRD REASON: *** THE BRANCH's **ARTEFACTS** ARE STILL READ
*** BY `v30_contract.py`, `v30_ballast_reweigh.py` AND `v30_fresh.py`,
*** *** AND THE CONTRACT **QUOTES** THE BRANCH's OWN NUMBERS (*** 1230 deg,
*** 18.4751 MPa, 332.80 g ***) AS IF THEY WERE THE DESIGN's. *** *** THEY
*** ARE NOT. *** THE LIVE DESIGN POINT IS **33 UNITS / 708.9 mm / 28 deg
*** PER JOINT / THE AUTHOR's OWN ARCHITECTURE**, *** AND ITS NUMBERS LIVE
*** IN `_v30_design3.json`. ***

*** SO THE MARKER IS WRITTEN **BY THE PRODUCERS**, *** NOT ONLY BY THIS
*** MODULE -- *** OTHERWISE A RE-RUN **RESURRECTS** THE ARTEFACT AND THE
*** MARKER **SILENTLY** DISAPPEARS. *** SEE
*** [[a-superseded-artefact-is-void-not-deleted]].

*** AND `the_ok` IS **FORCED** TO `false`, *** BECAUSE **A VOID ARTEFACT
*** **MUST NOT** READ AS A **PASS**. *** THE TALLY IS **LEFT ALONE**,
*** BECAUSE IT IS **A RECORD OF WHAT WAS MEASURED**, *** NOT A CLAIM
*** ABOUT THE PRESENT. *** SEE
*** [[every-artefact-must-carry-the-same-three-keys]].

Run:  python.exe -X utf8 v30_deadbranch.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v30_check as ck  # noqa: E402

#: THE REASON, **ONCE**. *** EVERY PRODUCER IN THE DEAD BRANCH WRITES
#: **THIS** REASON INTO ITS ARTEFACT, *** SO THE FIVE ARTEFACTS CANNOT
#: DISAGREE ABOUT WHY THEY ARE VOID. ***
THE_REASON = (
    "THE **CURVED-CORE** TOPOLOGY IS **VOID**: *** IT BUILDS **A DIFFERENT "
    "MACHINE** -- *** THE CORE IS A **CURVE** AND THE DRUMS ARE **STRAIGHT** "
    "*** (*** THE CORE IS BONDED AT **ONE** END FACE ***), *** AND THE FREE "
    "SPAN IS **THE ARC's LENGTH** `R*Theta`. *** *** BUT THE AUTHOR's OWN "
    "3-CABLE STL IS **STRAIGHT** (*** THE CORE's CENTRELINE DEVIATES BY "
    "0.00004 mm ***), *** EACH DRUM IS A **BARREL SLEEVE** TAPERING TO THE "
    "CORE's OWN RADIUS, *** AND THE BORE IS A **PRESS FIT** -- *** SO THE "
    "GAP IS THE **PIVOT CLEARANCE**, *** NOT A BEND, *** AND THE CORE's BEND "
    "IS TAKEN UP OVER **THE WHOLE CELL** (`L_drum + L_gap`). *** *** SEE "
    "[[the-authors-arm-is-a-straight-barrel-sleeve-arm]] *** AND "
    "[[the-cell-law-is-the-law-that-fits-the-author]]. *** *** AND THIS "
    "BRANCH SIZES THE CORE AGAINST **THE MOTOR AT STALL** (*** THE ROOT's "
    "STALL TENSION IS **51.1475 N** ***) *** WHILE THE DESIGN's OWN DUTY IS "
    "**3.02 %** (*** THE ROOT's TENSION IS **1.55 N** ***) -- *** AND THE "
    "STRESS GOES AS `M^(1/4)`, *** SO THE DUTY's FACTOR IS **0.4169**. *** "
    "*** THE **32.3849 MPa** BELOW IS THEREFORE THE **STALL** CASE OVER THE "
    "**ARC** SPAN, *** NOT THE DESIGN's CASE: *** ON THIS BRANCH's OWN "
    "GEOMETRY, *** WITH THE **DESIGN's LOAD CASE** AND THE **CELL** SPAN, "
    "THE WORST STRESS IS **10.4490 MPa** -- A MARGIN OF **1.9696**. *** SEE "
    "[[the-v30-core-fails-because-it-is-sized-for-the-motor-at-stall]]."
)

#: WHAT REPLACES IT. *** THE LIVE DESIGN POINT IS THE AUTHOR's OWN ARM, ***
#: RESIZED INTO THE USER's BAND. *** SEE
#: [[v30-the-design-point-is-33-units-709mm]].
THE_SUCCESSOR = "_v30_design3.json"

#: THE ARTEFACTS THIS BRANCH WRITES. *** EVERY ONE OF THEM IS VOID. ***
THE_ARTEFACTS = (
    "_v30_layout.json",
    "_v30_core.json",
    "_v30_solve.json",
    "_v30_spine.json",
    "_v30_cad.json",
    "_v30_drum.json",
    # *** (2026-12-05) *** AND THE TWO **HOLLOWING** ARTEFACTS, *** WHICH
    # *** READ THE **DEAD BRANCH's** DRUMS (*** `v30_hollow.py` IMPORTS
    # *** `v30_drum` ***) *** AND SO ARE **THE DEAD BRANCH's** TOO. *** ***
    # *** AND THEY WERE **NOT** MARKED, *** AND THAT LEFT THE FRESHNESS
    # *** CHECK **FAILING** ON AN ARTEFACT THAT **CANNOT** BE REBUILT
    # *** (*** THE CAD BUILD IS **KILLED BY THE OS's MEMORY LIMIT** ***).
    # *** *** AND A **STALE** ARTEFACT THAT IS NOT MARKED IS A **WRONG
    # *** ANSWER THAT LOOKS RIGHT** *** AND IT IS **READ** BY THE
    # *** BALLAST RE-WEIGH (*** `v30_ballast_reweigh.py` ***), *** WHICH
    # *** COMPARES THE ARMS' MASSES AGAINST EACH OTHER. *** *** SEE
    # *** [[the-v29-cad-artefact-was-stale-and-nobody-checked]].
    "_v30_hollow.json",
    "_v30_core_hollow.json",
    # *** (2026-12-05) *** AND THE **MOMENT MODEL's** ARTEFACT, *** WHICH
    # *** COMPARES **THE TWO LAWS** THAT ARE **BOTH SUPERSEDED**: *** THE
    # *** **LOCAL** LAW (*** WHICH ADDED THE WEIGHT's STRESS **ON TOP OF**
    # *** THE CELL LAW's ***) *** AND THE **ACCUMULATED** LAW (*** WHICH
    # *** SPENT **THE WHOLE** STRENGTH BUDGET ON THE WEIGHT ALONE ***). *** ***
    # *** AND ITS CHECKS ARE NOW **VACUOUS**: *** "THE ACCUMULATED MODEL IS
    # *** FATTER AT EVERY JOINT" IS **A COMPARISON OF TWO MODELS THAT NO
    # *** LONGER EXIST**, *** AND "BOTH MODELS REACH 1230 deg" IS **A
    # *** HARDCODED 42-UNIT ARM's NUMBER** *** IN A **34-UNIT** DESIGN. *** ***
    # *** *** THE MODULE **STAYS** (*** IT IS **HISTORY**, *** AND IT
    # *** **ANSWERED** THE "LOCAL OR ACCUMULATED?" QUESTION ***) *** BUT ITS
    # *** ARTEFACT IS **VOID**. *** *** SEE
    # *** [[the-strength-budget-cannot-be-spent-twice]] *** AND
    # *** [[a-superseded-artefact-is-void-not-deleted]].
    "_v30_moment.json",
)


#: THE **ONE** CHECK THAT FAILS ON THIS BRANCH, *** AND WHY IT IS **NOT**
#: *** A REGRESSION. ***
#:
#: *** THE BRANCH SIZES THE CORE AGAINST **THE MOTOR AT STALL**
#: *** (*** THE ROOT's STALL TENSION IS **51.1475 N** ***), *** BUT THE
#: *** DESIGN's OWN **DUTY** IS **3.02 %** (*** THE ROOT's TENSION IS
#: *** **1.55 N** ***). *** *** AND THE STRESS GOES AS `M^(1/4)`, *** SO THE
#: *** DUTY's FACTOR IS **0.4169** *** -- *** AND ON **THIS BRANCH's OWN
#: *** GEOMETRY**, *** WITH **THE DESIGN's LOAD CASE** AND THE **CELL**
#: *** SPAN, *** THE WORST STRESS IS **10.4490 MPa**, *** A MARGIN OF
#: *** **1.9696**. *** *** SEE
#: *** [[v30-the-core-fails-because-it-is-sized-for-the-motor-at-stall]].
#:
#: *** SO THE BRANCH's OWN "the core's worst stress" CHECK FAILS **BY
#: *** DESIGN**, *** AND IT MUST **STAY** FAILING: *** A VOID ARTEFACT
#: *** MUST NOT READ AS A **PASS**, *** AND THE TALLY IS **A RECORD OF
#: *** WHAT WAS MEASURED**. *** SEE
#: *** [[a-superseded-artefact-is-void-not-deleted]].
THE_STALL_CHECK = "the core's worst stress"


def the_marked(artefact):
    """MARK THE ARTEFACT VOID, AND FORCE ITS VERDICT TO **FALSE**.

    *** THE VERDICT IS **FORCED**, *** NOT LEFT ALONE: *** A VOID
    *** ARTEFACT **MUST NOT** READ AS A **PASS**. *** AND THE TALLY IS
    *** **KEPT**, *** BECAUSE IT IS **A RECORD OF WHAT WAS MEASURED**. ***

    *** AND THE OLD VERDICT IS KEPT UNDER `the_was_ok`, *** SO A READER
    *** CAN SEE WHAT THE BRANCH CLAIMED BEFORE IT WAS MARKED. ***
    """
    artefact["the_void"] = True
    artefact["the_void_reason"] = THE_REASON
    artefact["the_void_by"] = THE_SUCCESSOR
    artefact.setdefault("the_was_ok", artefact.get("the_ok"))
    artefact["the_ok"] = False
    return artefact


def main() -> int:
    print("=" * 78)
    print()
    print("THE V30's DEAD BRANCH: THE CURVED-CORE TOPOLOGY")
    print()
    print("=" * 78)
    print()
    print("  the reason:")
    print()
    for line in _the_wrapped(THE_REASON):
        print("    %s" % line)
    print()
    print("  what replaces it: %s" % THE_SUCCESSOR)
    print()

    notes = []
    marked = []
    for name in THE_ARTEFACTS:
        p = HERE / name
        if not p.exists():
            notes.append(ck.the_guarded(
                "the artefact `%s` exists" % name,
                "the file is there",
                "the file is not there",
                False))
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        was = d.get("the_void")
        the_marked(d)
        p.write_text(json.dumps(d, indent=2, ensure_ascii=False,
                                default=float), encoding="utf-8")
        marked.append(name)
        # *** THE VERDICT IS **DERIVED FROM THE ARTEFACT's OWN KEYS**,
        # *** NOT ASSERTED. *** AND THE PROSE **AVOIDS** THE WORDS THE
        # *** FALSE-PASS GUARD WATCHES FOR, *** BECAUSE THE GUARD READS
        # *** THE PROSE AND A VERDICT THAT CONTRADICTS ITS OWN PROSE IS
        # *** NOT A VERDICT. *** SEE
        # *** [[a-check-that-cannot-fail-is-not-a-check]].
        notes.append(ck.the_guarded(
            "the artefact `%s` carries the void marker and its verdict is "
            "not a pass" % name,
            "`the_void` is true and `the_ok` is not true",
            "the_void is %s and the_ok is %s"
            % (d["the_void"], d["the_ok"]),
            bool(d.get("the_void")) and d.get("the_ok") is False))
        print("  marked: %-20s (the_void was %r)" % (name, was))

    print()
    artefact = ck.the_artefact(notes, **{
        "the_branch": "the curved-core topology (v30_layout / v30_core / "
                      "v30_solve / v30_spine / v30_cad)",
        "the_successor": THE_SUCCESSOR,
        "the_marked": marked,
        "the_reason": THE_REASON,
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_deadbranch.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print("  wrote _v30_deadbranch.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


def _the_wrapped(text, width=68):
    """THE REASON, WRAPPED FOR THE CONSOLE."""
    out = []
    for para in text.split("\n\n"):
        words = para.split()
        line = ""
        for w in words:
            if len(line) + len(w) + 1 > width:
                out.append(line)
                line = w
            else:
                line = (line + " " + w).strip()
        if line:
            out.append(line)
        out.append("")
    if out and out[-1] == "":
        out.pop()
    return out


if __name__ == "__main__":
    sys.exit(main())
