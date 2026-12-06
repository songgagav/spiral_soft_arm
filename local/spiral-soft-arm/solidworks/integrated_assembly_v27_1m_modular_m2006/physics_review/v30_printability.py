"""THE V30's **PRINTABILITY** CHECKS: *** CAN THE DESIGN POINT ACTUALLY
BE PRINTED? ***

*** (2026-12-05) *** THIS MODULE EXISTS BECAUSE OF A REAL DEFECT THAT
*** NOTHING CAUGHT. *** *** THE DESIGN POINT's **CORE** WAS SCALED TO
*** **0.45**, *** AND AT THAT SCALE THE **TIP's CORE** IS **0.4553 mm** IN
*** DIAMETER -- *** **1.1** LINE WIDTHS OF A **0.4 mm** NOZZLE. *** *** AND
*** A **SINGLE LINE** OF FILAMENT IS **NOT A CORE**: *** IT IS A STRAND,
*** AND IT CARRIES **NOTHING**. *** *** AND THE WHOLE ARM's BENDING
*** STIFFNESS LIVES IN **THAT** CORE. ***

*** *** AND THE REASON NOTHING CAUGHT IT IS THE **SHAPE** OF THE DEFECT:
*** *** THE SWEEP's FOUR CONSTRAINTS (*** THE STRAIN, THE DRIVE, THE
*** *** AXIAL, THE WALL ***) ARE ALL **PHYSICAL** CONSTRAINTS, *** AND
*** **NONE** OF THEM IS A **MANUFACTURING** CONSTRAINT. *** *** AND
*** **0.45** WAS THE **LOWER BOUND** OF THE SWEEP's SCALE LIST, *** I.E.
*** THE OPTIMUM SAT **ON THE EDGE**, *** AND THE EDGE WAS **NEVER
*** TESTED**. *** *** SEE [[v30-the-core-is-too-thin-to-print]].

*** *** SO THE CHECKS ARE **HERE**, *** AS A MODULE, *** AND NOT AS A NOTE
*** *** IN THE DESIGN's DOCSTRING: *** A CONSTRAINT THAT LIVES ONLY IN A
*** *** PROSE NOTE IS NOT ENFORCED. *** *** SEE
*** *** [[a-check-that-is-not-counted-is-not-a-check]].

Run:  python.exe -X utf8 v30_printability.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v30_check as ck  # noqa: E402
import v30_const as vc  # noqa: E402


def the_core_diameters(n_units=None, theta_deg=None, scale=None):
    """THE CORE's DIAMETER AT EVERY STATION, AND THE SMALLEST ONE.

    *** THE CORE's LAW IS **LINEAR IN x** AND **GROWS** TOWARDS THE
    *** ROOT, *** SO THE **TIP** IS THE **THINNEST** CORE ON THE ARM, *** AND
    *** THE TIP IS WHERE THE **PRINTABILITY** FLOOR BITES. *** *** SEE
    *** [[v30-the-core-is-too-thin-to-print]].
    """
    import _v30_design3 as dz
    n = vc.N_UNITS_AUTHOR if n_units is None else n_units
    th = vc.DTHETA_AUTHOR if theta_deg is None else theta_deg
    sc = vc.CORE_SCALE_AUTHOR if scale is None else scale
    st = dz.the_stations(n, th)
    r = dz.the_core_sizes(st, sc)
    return st, r


def the_nozzle():
    """THE NOZZLE's DIAMETER, IN mm."""
    return vc.NOZZLE_MM


def the_floor():
    """THE **MINIMUM** CORE DIAMETER THAT CAN BE PRINTED, IN mm.

    *** A PRINTED CORE MUST BE **AT LEAST TWO LINE WIDTHS** TO BE A
    *** **CLOSED** SECTION WITH ANY REAL SECTION MODULUS. *** *** ONE LINE
    *** WIDTH IS A **STRAND**; *** TWO IS A **TUBE**; *** AND THE TUBE IS
    *** WHAT CARRIES THE ARM's BENDING MOMENT.
    """
    return vc.NOZZLE_MM * vc.CORE_MIN_PERIMETERS


def main() -> int:
    print("=" * 78)
    print()
    print("THE V30's PRINTABILITY: CAN THE DESIGN POINT BE PRINTED?")
    print()
    print("=" * 78)
    print()

    n = vc.N_UNITS_AUTHOR
    th = vc.DTHETA_AUTHOR
    sc = vc.CORE_SCALE_AUTHOR
    st, r = the_core_diameters()
    dia = [2.0 * x for x in r]
    floor = the_floor()
    nozzle = the_nozzle()

    print("  the design point: %d units, %.2f deg, the core's scale %.2f"
          % (n, th, sc))
    print("  the nozzle: %.2f mm,  so the core's floor is %.2f mm "
          "(%d perimeters)"
          % (nozzle, floor, vc.CORE_MIN_PERIMETERS))
    print()

    notes = []

    # ---- (1) THE CORE's SMALLEST DIAMETER MUST CLEAR THE FLOOR -----
    notes.append(ck.the_guarded(
        "the core's smallest diameter must clear the printability floor "
        "-- a single line of filament is a strand, not a core",
        "the core's minimum diameter is %.4f mm, at or above the floor "
        "of %.4f mm" % (min(dia), floor),
        "the core's minimum diameter is %.4f mm, below the floor of "
        "%.4f mm" % (min(dia), floor),
        min(dia) >= floor))
    print("  [%s] the core's minimum diameter %.4f mm vs the floor "
          "%.4f mm"
          % ("PASS" if min(dia) >= floor else "FAIL", min(dia), floor))

    # ---- (2) THE TIP IS THE WORST, AND THE LAW SAYS SO -----------
    tip = dia[0]
    notes.append(ck.the_guarded(
        "the tip must be the thinnest core -- if it is not, the floor "
        "is being measured in the wrong place",
        "the tip's core is %.4f mm and it is the arm's thinnest"
        % tip,
        "the tip's core is %.4f mm, but a thinner one exists"
        % tip,
        tip == min(dia)))
    print("  [%s] the tip is the thinnest core: %.4f mm"
          % ("PASS" if tip == min(dia) else "FAIL", tip))

    # ---- (3) THE CORE's SCALE MUST NOT SIT ON THE SWEEP's EDGE ----
    # *** THE DEFECT's SHAPE: *** THE OPTIMUM SAT ON THE **BOUND** OF THE
    # *** SCALE LIST, *** AND THE BOUND WAS **NEVER TESTED**. *** *** A
    # *** DESIGN POINT ON THE EDGE OF ITS OWN SEARCH IS NOT A RESULT, IT
    # *** IS A **TRUNCATED** ONE. *** *** SEE
    # *** [[v30-the-core-is-too-thin-to-print]].
    import _v30_design3 as dz
    # *** (2026-12-05) *** AND THE **SWEPT RANGE** IS **THE SOLVER's
    # *** SCALES**, *** NOT A COPY: *** THE OLD LIST HERE WAS (*** 0.45 ..
    # *** 1.00 ***), *** WHICH IS **THE OLD LAW's** GRID, *** AND THE DESIGN's
    # *** SCALE IS NOW **1.80** -- *** **OUTSIDE** THAT LIST ***, *** SO THE
    # *** CHECK WAS **PASSING FOR THE WRONG REASON** (*** IT WAS CHECKING
    # *** AGAINST A RANGE THAT DOES NOT CONTAIN THE ANSWER ***). *** *** SEE
    # *** [[the-strength-budget-cannot-be-spent-twice]] *** AND
    # *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    import v30_equilibrium as _eq
    scale_list = tuple(_eq.SCALES)
    on_edge = (sc == min(scale_list) or sc == max(scale_list))
    notes.append(ck.the_guarded(
        "the core's scale must not sit on the edge of the swept range "
        "-- a design point on the edge of its own search is a truncated "
        "search, not a result",
        "the scale %.2f is interior to the swept range %.2f .. %.2f"
        % (sc, min(scale_list), max(scale_list)),
        "the scale %.2f is on the edge of the swept range %.2f .. %.2f"
        % (sc, min(scale_list), max(scale_list)),
        not on_edge))
    print("  [%s] the scale %.2f is interior to the swept range %.2f .. "
          "%.2f" % ("PASS" if not on_edge else "FAIL", sc,
                    min(scale_list), max(scale_list)))

    # ---- (3b) THE FATTER CORE MUST STILL CLEAR THE CABLE HOLES -----
    # *** (2026-12-05) *** THE **NEW** SCALE IS A **NEW** RISK: *** THE
    # *** CORE IS FATTER, *** AND THE CABLE HOLES ARE AT A **MEASURED**
    # *** RADIUS, *** SO THE CORE COULD **NOW** REACH THEM. *** *** AND IT
    # *** DOES NOT: *** AT SCALE **0.85** THE SMALLEST CLEARANCE IS
    # *** **1.3410 mm** (*** AT THE TIP ***). *** *** AND THE **WALL** IS
    # *** UNCHANGED (*** 0.8175
    # *** mm ***), *** BECAUSE THE WALL IS SET BY THE **HOLE**, *** NOT BY
    # *** THE CORE.
    import _v30_design3 as _dz
    worst_clear = 1e9
    worst_wall = 1e9
    for _j in range(len(st)):
        _x = st[_j]["the_x"]
        _inner = (vc.CABLE_ARM_K * _x + vc.CABLE_ARM_C
                  - vc.the_cable_hole_radius(_x))
        # *** (2026-12-05) *** AND THE CORE's **RADIUS**, *** NOT ITS
        # *** **DIAMETER**: *** THE CLEARANCE IS **A DISTANCE FROM THE
        # *** AXIS**, *** AND `_inner` IS **A RADIUS** (*** THE HOLE's CENTRE
        # *** MINUS THE HOLE's OWN RADIUS ***). *** *** THE OLD CODE
        # *** COMPARED **THE DIAMETER** AGAINST **A RADIUS**, *** WHICH
        # *** UNDERSTATED THE CLEARANCE BY **THE CORE's OWN RADIUS** (*** AT
        # *** THE TIP, **0.9105 mm** ***) *** AND MADE THE CHECK **FAIL** ON
        # *** A CLEARANCE THAT IS ACTUALLY **1.2904 mm**. *** *** SEE
        # *** [[the-strength-budget-cannot-be-spent-twice]].
        worst_clear = min(worst_clear, _inner - r[_j])
        worst_wall = min(worst_wall,
                         st[_j]["the_r_out"]
                         - (vc.CABLE_ARM_K * _x + vc.CABLE_ARM_C
                            + vc.the_cable_hole_radius(_x)))
    notes.append(ck.the_guarded(
        "the core must still clear the cable holes -- a fatter core that "
        "reaches a cable hole is a hole that is not a hole",
        "the smallest clearance between the core and a cable hole is "
        "%.4f mm" % worst_clear,
        "the smallest clearance between the core and a cable hole is "
        "%.4f mm" % worst_clear,
        worst_clear > 0.5))
    print("  [%s] the core clears the cable holes: the smallest clearance "
          "%.4f mm" % ("PASS" if worst_clear > 0.5 else "FAIL",
                       worst_clear))
    notes.append(ck.the_guarded(
        "the drum's wall around the cable holes must stay positive -- the "
        "hole must not break out of the drum",
        "the smallest wall is %.4f mm" % worst_wall,
        "the smallest wall is %.4f mm" % worst_wall,
        worst_wall > 0.0))
    print("  [%s] the wall around the cable holes: the smallest %.4f mm"
          % ("PASS" if worst_wall > 0.0 else "FAIL", worst_wall))

    # ---- (4) THE ARTEFACT MUST AGREE WITH THE CONSTANTS -----------
    art_p = HERE / "_v30_design3.json"
    if art_p.exists():
        d = json.loads(art_p.read_text(encoding="utf-8"))
        best = d.get("the_best", {})
        notes.append(ck.the_guarded(
            "the design artefact's core scale must be the constant's "
            "scale -- two places that disagree are two answers",
            "the artefact says %.2f and the constant says %.2f"
            % (best.get("the_scale", -1), sc),
            "the artefact says %.2f and the constant says %.2f"
            % (best.get("the_scale", -1), sc),
            abs(float(best.get("the_scale", -1)) - sc) < 1e-9))
        print("  [%s] the artefact's scale agrees with the constant"
              % ("PASS" if abs(float(best.get("the_scale", -1)) - sc) < 1e-9
                 else "FAIL"))
        notes.append(ck.the_guarded(
            "the design artefact's minimum core diameter must be the "
            "measured one",
            "the artefact says %.4f mm and the model says %.4f mm"
            % (float(best.get("the_core_min_dia", -1)), min(dia)),
            "the artefact says %.4f mm and the model says %.4f mm"
            % (float(best.get("the_core_min_dia", -1)), min(dia)),
            abs(float(best.get("the_core_min_dia", -1)) - min(dia)) < 1e-3))
        print("  [%s] the artefact's minimum core diameter agrees"
              % ("PASS" if abs(float(best.get("the_core_min_dia", -1))
                              - min(dia)) < 1e-3 else "FAIL"))
    else:
        notes.append(ck.the_guarded(
            "the design artefact exists", "it is there",
            "it is not there", False))
        print("  [FAIL] _v30_design3.json is not there")

    # ---- (5) THE **NEGATIVE CONTROL**: THE CHECK MUST FIRE --------
    # *** A CHECK THAT CANNOT FIRE IS NOT A CHECK. *** *** SO THE FLOOR
    # *** IS **APPLIED** TO THE **OLD** SCALE, *** AND IT MUST **REJECT**
    # *** IT. *** *** THE OLD SCALE WAS **0.45**, *** AND ITS TIP CORE WAS
    # *** **0.4553 mm** -- *** BELOW THE FLOOR. *** *** SEE
    # *** [[a-negative-control-that-does-not-fire-usually-means-the-
    # *** geometry-is-wrong]].
    old = 0.45
    _st2, _r2 = the_core_diameters(scale=old)
    _old_min = 2.0 * min(_r2)
    _fired = _old_min < floor
    notes.append(ck.the_guarded(
        "the NEGATIVE CONTROL: the floor must REJECT the old scale of "
        "0.45 -- the check has to be able to fire",
        "the floor rejected the old scale (its tip core was %.4f mm, "
        "below the floor of %.4f mm)" % (_old_min, floor),
        "the floor ACCEPTED the old scale (its tip core was %.4f mm)"
        % _old_min,
        _fired))
    print("  [%s] the NEGATIVE CONTROL fired on the old scale 0.45 "
          "(tip core %.4f mm)" % ("PASS" if _fired else "FAIL", _old_min))

    artefact = ck.the_artefact(notes, **{
        "the_design_point": "%d units / %.2f deg / the scale %.2f"
                            % (n, th, sc),
        "the_core_min_dia": min(dia),
        "the_core_floor": floor,
        "the_nozzle_mm": nozzle,
        "the_ok": all(x["the_pass"] for x in notes),
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_printability.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_printability.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
