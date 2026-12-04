"""THE CONTRACT's NUMBERS MUST MATCH THE ARTEFACTS.

*** WHY THIS EXISTS. *** The contract says, in §(J3):

> **表里的数是历史，不是契约；契约里的数必须读产物。**
> ("The numbers in the table are history, not contract; the contract's
> numbers must be read from the artefacts.")

**So this module READS THE ARTEFACTS AND CHECKS THE CONTRACT AGAINST
THEM.** It is the only thing that makes that sentence true rather than
an intention.

*** AND IT MUST BE ABLE TO FAIL. *** A cross-check that has never
rejected anything is a decoration. So the control perturbs one of the
contract's claims and requires the checker to reject it.

*** AND THE CLAIMS COME FROM THE ARTEFACTS' OWN FIELDS, NOT FROM A
HAND-TYPED TABLE. *** A hand-typed table is a second copy of every
number, and it drifts. The claims below are (a) a pointer to the
artefact's key and (b) the value the contract quotes -- so there is
exactly ONE place in the code where a number is typed, and the contract
document is checked against it.

*** (2026-12-05) AND THE CLAIMS NOW POINT AT THE **LIVE** DESIGN POINT. ***

*** BEFORE: *** EVERY CLAIM QUOTED THE **DEAD** BRANCH's NUMBERS (*** THE
*** 1230 deg CURL, THE 18.4751 MPa STRESS, THE 332.80 g ROD ***), *** AND
*** EVERY ONE OF THOSE NUMBERS CAME FROM THE **CURVED-CORE** TOPOLOGY
*** THAT THE MEASUREMENTS OVERTURNED. *** *** SO THE CONTRACT WAS
*** CHECKING THE **HISTORY** AGAINST **HISTORY** -- *** AND IT COULD NOT
*** SEE THE DESIGN POINT AT ALL. ***

*** NOW: *** THE CLAIMS QUOTE THE **AUTHOR's ARCHITECTURE**'s POINT (*** 33
*** UNITS / 708.9 mm / 28 deg PER JOINT / 896 deg CURL / THE 2.72 STRAIN
*** MARGIN ***), *** WHICH IS THE **LIVE** POINT. *** *** (2026-12-05) ***
*** AND THE **CORE's SCALE** AND THE **CORE's MINIMUM DIAMETER** ARE
*** CONTRACT CLAIMS TOO, *** BECAUSE THE CORE's SIZE IS WHAT **CHOSE**
*** THE DESIGN POINT, *** AND A CLAIM ABOUT THE **CORE's SIZE** IS A
*** CLAIM ABOUT **PRINTABILITY**. *** *** SEE
*** [[v30-the-core-is-too-thin-to-print]]. *** *** AND THE DEAD
*** BRANCH's ARTEFACTS ARE **STILL CHECKED**, *** BUT AS **HISTORY**:
*** THEY ARE **VOID**, *** SO THE CHECK IS THAT THEY **STAY VOID** AND
*** THAT THEIR **RECORDED** NUMBERS STILL MATCH WHAT WAS MEASURED THEN
*** -- *** AND THE CHECK **REFUSES** A VOID ARTEFACT's `the_ok` AS A
*** CONTRACT CLAIM. *** SEE
*** [[a-superseded-artefact-is-void-not-deleted]] *** AND
*** [[the-v30-core-fails-because-it-is-sized-for-the-motor-at-stall]].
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

# *** THE CLAIMS. *** Each is: (the file, the key path, the value the
# *** CONTRACT QUOTES, the tolerance). *** The value is typed HERE --
# *** in ONE place -- and the contract document quotes the same one.
# *** The check is that the artefact still agrees.
#: *** THE **LIVE** CLAIMS: *** THE DESIGN POINT THE CONTRACT QUOTES,
#: *** AND IT LIVES IN `_v30_design3.json` -- *** THE AUTHOR's OWN
#: *** ARCHITECTURE, *** RESIZED INTO THE USER's BAND. *** SEE
#: *** [[v30-the-design-point-is-33-units-709mm]].
THE_CLAIMS = [
    ("_v30_design3.json", ("the_best", "the_n_units"), 34.0, 1e-9,
     "the arm has 34 units"),
    ("_v30_design3.json", ("the_best", "the_theta"), 14.0, 1e-9,
     "the joint's turn is 14 deg"),
    ("_v30_design3.json", ("the_best", "the_curl"), 462.0, 1e-9,
     "the total curl is 462 deg"),
    ("_v30_design3.json", ("the_best", "the_length"), 725.921, 0.01,
     "the straight arm is 725.92 mm long"),
    ("_v30_design3.json", ("the_best", "the_tip_dia"), 8.183, 0.01,
     "the tip is 8.18 mm in diameter"),
    ("_v30_design3.json", ("the_best", "the_base_dia"), 87.099, 0.01,
     "the base is 87.10 mm in diameter"),
    ("_v30_design3.json", ("the_best", "the_reach"), 256.994, 0.01,
     "the reach is 257.0 mm"),
    ("_v30_design3.json", ("the_best", "the_worst_strain"), 2.5280, 0.001,
     "the strain margin is 2.53x"),
    # *** (2026-12-05) *** AND THE DUTY IS **THE M3508's**, *** THE DECIDED
    # *** MOTOR: *** UNDER **THE ONE LAW** THE DRIVE MUST BE SIZED FOR **THE
    # *** WORST ORIENTATION**, *** AND ON THE **M2006** THE DUTY IS **2.14**,
    # *** I.E. **THE M2006 CANNOT HOLD THE ARM**. *** *** SEE
    # *** [[the-drive-must-be-sized-for-the-worst-orientation]].
    ("_v30_design3.json", ("the_best", "the_duty_m3508"), 0.667513, 1e-6,
     "the duty is 66.8 % of the M3508's stall"),
    ("_v30_design3.json", ("the_best", "the_arm_mass_g"), 1022.798, 0.01,
     "the arm is 1022.80 g"),
    # *** (2026-12-05) *** AND THE **CORE's SCALE** AND ITS **MINIMUM
    # *** DIAMETER** ARE **CONTRACT CLAIMS** NOW, *** BECAUSE THE CORE's
    # *** SCALE IS WHAT **CHOSE** THE DESIGN POINT, *** AND A CLAIM
    # *** ABOUT THE **CORE's SIZE** IS A CLAIM ABOUT **PRINTABILITY**.
    #: *** *** SEE [[v30-the-core-is-too-thin-to-print]].
    ("_v30_design3.json", ("the_best", "the_scale"), 1.80, 1e-9,
     "the core's scale is 1.80 of the author's own core law"),
    ("_v30_design3.json", ("the_best", "the_core_min_dia"), 1.8211, 0.001,
     "the core's minimum diameter is 1.82 mm, two line widths of a "
     "0.4 mm nozzle"),
    # *** (2026-12-05) *** AND THE **TWO NEW** CLAIMS, *** WHICH ARE **THE
    # *** ONES THAT DECIDED THE POINT**: *** THE WEIGHT's **SHARE** OF THE
    # *** CELL's MOMENT BUDGET (*** THE LIMIT IS **1.000** ***) *** AND THE
    # *** CORE's **REAL END** (*** WHERE THE CABLE's MOMENT LANDS ***). *** ***
    # *** SEE [[the-strength-budget-cannot-be-spent-twice]].
    ("_v30_design3.json", ("the_best", "the_worst_share"), 0.679097, 1e-6,
     "the weight's share of the cell's moment budget is 0.679, under 1.000"),
    ("_v30_design3.json", ("the_best", "the_core_end_stress"), 9.50917, 0.001,
     "the core's real end carries 9.51 MPa of the 20.58 the material gives"),
]

#: *** THE DEAD BRANCH's CLAIMS, KEPT **AS HISTORY**. *** *** THESE ARE
#: *** THE NUMBERS THE CONTRACT QUOTED BEFORE THE **CURVED-CORE** TOPOLOGY
#: *** WAS VOID, *** AND THEY ARE STILL WHAT THE DEAD BRANCH's ARTEFACTS
#: *** RECORD. *** *** THEY ARE **NOT** THE DESIGN's NUMBERS, *** AND THE
#: *** CHECK BELOW SAYS SO EXPLICITLY: *** A VOID ARTEFACT's `the_ok` IS
#: *** **NOT** A CONTRACT CLAIM. *** SEE
#: *** [[a-superseded-artefact-is-void-not-deleted]].
THE_VOID_CLAIMS = [
    ("_v30_core.json", ("the_total_curl_deg",), 896.0, 1e-6,
     "the dead branch's total curl is 896 deg"),
    ("_v30_core.json", ("the_worst_stress_mpa",), 32.3849, 0.001,
     "the dead branch's worst stress is 32.38 MPa"),
    ("_v30_core.json", ("the_margin",), 0.6355, 0.001,
     "the dead branch's margin is 0.64x"),
    ("_v30_core.json", ("the_rod_mass_g",), 117.965, 0.01,
     "the dead branch's core rod is 117.97 g"),
    ("_v30_core.json", ("the_bond_mass_g",), 14.967, 0.001,
     "the dead branch's straight bond is 14.97 g"),
    ("_v30_core.json", ("the_bond_share_pct",), 12.687, 0.001,
     "the dead branch's bond is 12.69 % of the rod"),
]


def the_value(d, path):
    for k in path:
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


def main() -> int:
    notes = []
    ok = True

    def add(check, expect, got, verdict):
        nonlocal ok
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(verdict)})
        print("     [%s] %s" % ("PASS" if verdict else "FAIL", check))
        if not verdict:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)
        return verdict

    print("=" * 78)
    print("V30: THE CONTRACT's NUMBERS MUST MATCH THE ARTEFACTS")
    print("=" * 78)
    print()

    cache = {}
    for fname, path, claimed, tol, what in THE_CLAIMS:
        if fname not in cache:
            cache[fname] = json.loads(
                (HERE / fname).read_text(encoding="utf-8"))
        got = the_value(cache[fname], path)
        good = (got is not None
                and abs(float(got) - claimed) <= tol)
        add("the CONTRACT says %s -- %.4f -- and the artefact `%s`'s `%s` "
            "must agree" % (what, claimed, fname, path[-1]),
            "%.4f +/- %.4f" % (claimed, tol),
            "MISSING" if got is None else "%.6f" % float(got),
            good)

    # *** AND THE **LIVE** ARTEFACT MUST NOT BE **VOID**. *** A CONTRACT
    # *** CLAIM POINTED AT A **SUPERSEDED** MODEL IS A CONTRACT POINTED
    # *** AT HISTORY, *** AND IT WOULD PASS WHILE THE DESIGN's ACTUAL
    # *** NUMBERS WENT UNCHECKED. *** SEE
    # *** [[a-superseded-artefact-is-void-not-deleted]].
    for fname in sorted(set(c[0] for c in THE_CLAIMS)):
        d = cache[fname]
        add("the artefact `%s` is the LIVE one -- a contract claim pointed "
            "at a superseded model is a claim pointed at history" % fname,
            "the artefact is not marked void",
            "the artefact carries the void marker"
            if d.get("the_void") else "the artefact is live",
            not d.get("the_void"))

    # *** AND THE DEAD BRANCH's NUMBERS ARE CHECKED **AS HISTORY**: *** THE
    # *** ARTEFACT MUST **STAY VOID**, *** AND THE NUMBERS IT RECORDED
    # *** MUST STILL BE WHAT WAS MEASURED THEN. *** *** AND ITS `the_ok`
    # *** IS **NOT** A CONTRACT CLAIM: *** A VOID ARTEFACT SAYS FALSE ON
    # *** PURPOSE, *** AND THAT IS **NOT** A DISAGREEMENT WITH THE
    # *** CONTRACT. *** SEE
    # *** [[a-superseded-artefact-is-void-not-deleted]].
    for fname, path, claimed, tol, what in THE_VOID_CLAIMS:
        if fname not in cache:
            cache[fname] = json.loads(
                (HERE / fname).read_text(encoding="utf-8"))
        got = the_value(cache[fname], path)
        good = (got is not None
                and abs(float(got) - claimed) <= tol)
        add("the dead branch's HISTORY says %s -- %.4f -- and the artefact "
            "`%s`'s `%s` must still record it" % (what, claimed, fname,
                                                  path[-1]),
            "%.4f +/- %.4f" % (claimed, tol),
            "MISSING" if got is None else "%.6f" % float(got),
            good)
    for fname in sorted(set(c[0] for c in THE_VOID_CLAIMS)):
        d = cache[fname]
        add("the artefact `%s` stays VOID -- a superseded model keeps "
            "reporting its own verdict" % fname,
            "the artefact carries the void marker and says False",
            "the artefact carries the void marker and says %s"
            % d.get("the_ok"),
            bool(d.get("the_void")) and d.get("the_ok") is False)

    # *** AND THE ARTEFACT MUST BE FRESH. *** A contract checked

    # *** AND THE ARTEFACT MUST BE FRESH. *** A contract checked
    # *** against a STALE artefact is a contract checked against
    # *** history -- which is the very thing the contract says not to
    # *** do. *** So the freshness guard is part of the check, not a
    # *** separate concern.
    import v30_fresh as vfresh
    for fname in sorted(set(c[0] for c in THE_CLAIMS)):
        producer = fname.replace(".json", ".py")
        okf, _a, _s, why = vfresh.the_freshness(producer)
        add("the artefact `%s` must be FRESH -- the contract's numbers "
            "must be read from the artefacts, and a stale artefact is "
            "history" % fname,
            "the artefact is newer than its producer", why, okf)

    # *** AND THE NEGATIVE CONTROL. *** Perturb ONE **LIVE** claim and
    # *** require the checker to reject it. *** AND IT PERTURBS THE
    # *** **LIVE** CLAIM, *** NOT A DEAD BRANCH's: *** A CONTROL ON THE
    # *** DEAD PATH PROVES NOTHING ABOUT THE LIVE ONE. *** SEE
    # *** [[a-check-that-cannot-fail-is-not-a-check]].
    import copy
    # *** (2026-12-05) *** AND THE PERTURBED CLAIM IS NOW THE **CORE's
    # *** DIAMETER**, *** NOT THE STRAIN. *** *** THE CORE's DIAMETER IS
    # *** THE **PRINTABILITY** CLAIM, *** AND IT IS THE ONE THAT WAS
    # *** **SILENTLY WRONG** FOR THE WHOLE OF THE PROJECT's LIFE: *** THE
    # *** DESIGN POINT's CORE WAS **0.4553 mm** -- *** **1.1** LINE
    # *** WIDTHS -- *** AND **NOTHING CHECKED IT**. *** *** SEE
    # *** [[v30-the-core-is-too-thin-to-print]].
    # ***
    # *** *** AND THE **CLAIMED VALUE** AND THE **TOLERANCE** ARE **READ
    # *** FROM THE CLAIMS TABLE**, *** NOT TYPED AGAIN HERE: *** THE OLD
    # *** VERSION HAD **0.8599** IN **THREE** PLACES (*** THE TABLE ***,
    # *** THE CONTROL ***, *** AND THE CONTROL's POSITIVE HALF ***), *** AND
    # *** WHEN THE TABLE's VALUE MOVED (*** AND IT DID, *** TO **1.8211** ***)
    # *** THE CONTROL **KEPT THE OLD ONE** *** AND FAILED. *** *** SEE
    # *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    _fname, _path, _claimed, _tol, _what = next(
        c for c in THE_CLAIMS if c[1] == ("the_best", "the_core_min_dia"))
    _ctl = copy.deepcopy(cache)
    _ctl[_fname]["the_best"]["the_core_min_dia"] = 0.4553
    _got = the_value(_ctl[_fname], ("the_best", "the_core_min_dia"))
    _bad = abs(float(_got) - _claimed) > _tol
    _ctl_note = ("the NEGATIVE CONTROL: the checker must REJECT a claim "
                 "the artefact disagrees with -- a contract checked "
                 "against a stale artefact is a contract checked against "
                 "history")
    add(_ctl_note, "the checker rejects the perturbed claim",
        "the checker rejected it (the artefact says %.4f, the contract "
        "claims %.4f)" % (_got, _claimed) if _bad
        else "the checker ACCEPTED it", _bad)

    # *** AND THE OTHER WAY: THE UNPERTURBED CLAIM MUST PASS. *** A
    # *** checker that rejects everything is just as useless.
    _good = abs(float(the_value(cache[_fname],
                                ("the_best", "the_core_min_dia")))
                - _claimed) <= _tol
    _ctl_note2 = ("the NEGATIVE CONTROL: the checker must ACCEPT the "
                  "unperturbed claim -- a checker that rejects "
                  "everything is just as useless as one that accepts "
                  "everything")
    add(_ctl_note2, "the checker accepts it",
        "the checker accepted it" if _good
        else "the checker rejected it", _good)

    n_fail = sum(1 for n in notes if not n["the_pass"])
    out = {"the_self_check": notes,
           "the_ok": n_fail == 0,
           "the_n_checks": len(notes),
           "the_n_failures": n_fail}
    (HERE / "_v30_contract.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print()
    print("     %d checks, %d failures" % (len(notes), n_fail))
    print()
    print("  written: _v30_contract.json")
    print()
    print("  *** %s ***" % ("ALL GREEN" if n_fail == 0
                           else "SOMETHING FAILED"))
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
