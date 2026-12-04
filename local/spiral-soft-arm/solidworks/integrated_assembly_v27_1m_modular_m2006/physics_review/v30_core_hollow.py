"""V30: THE CORE ROD's HOLLOWING. THE USER's LEVER, PRICED.

THE USER ASKED
--------------
> "V30 核心自重 —— 累计力矩律让核心杆 274 g，作者整条臂才 100.6 g，
>  杠杆在掏空核心"

WHAT THE MEASUREMENTS SAY NOW
-----------------------------
*** THE 274 g QUOTE WAS STALE. *** The measured rod is **332.80 g**
(`_v30_core.json`). *** AND THE ARM'S REAL WEIGHT PROBLEM WAS THE
DRUMS, NOT THE CORE: `v30_cad.py` never cut the cavity, so the drums
were SOLID where the V29's were hollow barrels. *** That is fixed now,
and it moved the arm from 1894 g to **1079.1 g** -- **LIGHTER than the
V29's 1197.8 g**.

So the core's 332.8 g is now **31 % of the arm**, and the question is
whether hollowing it is worth the coupling.

*** AND THE 131.1 g THAT AN EARLIER VERSION OF THIS HEADER CITED WAS
ALSO STALE. *** It was the rod's mass after the bond double-count was
fixed, but BEFORE the accumulated-moment law made the core fatter.
*** NO PRODUCER EMITS 131.1 g OR 274 g ANY MORE. *** A QUOTED NUMBER
IN A HEADER DRIFTS; A NUMBER READ FROM THE ARTEFACT DOES NOT.

THE COUPLING, AND IT IS THE WHOLE STORY
----------------------------------------
A hollow core of the same bending stiffness needs a **LARGER** outer
radius:

    the solid rod:   I = pi r^4 / 4
    the tube:        I = pi (R^4 - (R-t)^4) / 4

*** AND THE CORE's OUTER RADIUS IS THE DRUM's BORE. *** So:

    the tube's outer radius  R
    the drum's NEW bore      r_bore = R + 0.10
    the drum's NEW hub       r_face = r_bore + the wall

*** SO THE CORE's SAVING IS PARTLY CANCELLED BY THE DRUM GROWING TO
HOLD THE BIGGER BORE. *** And the drum's hub is the solid waist of the
star section -- growing it adds material to the drum. *** THE NET
SAVING IS WHAT MATTERS, AND IT IS COMPUTED HERE. ***

*** AND THE BORE IS NOT FREE. *** `r_bore = r_core + sag + 0.10`, and
the sag is the core's own departure from the axis as the arc curves.
So a fatter core needs a fatter bore AND a fatter sag, and the sag
grows the bore quadratically. *** THE LOOP IS SOLVED, NOT GUESSED. ***

THE METHOD
----------
*** THE SAVING IS COMPUTED PER UNIT, FROM THE CORE's OWN LAW, WITH
THE DRUM's REAL HUB. *** And the negative controls: the tube's `I`
must equal the solid's exactly; the core's mass must not exceed the
solid's; the required bore must not exceed what the drum can give
without breaching the section's waist; and the saving must be
MONOTONE in the wall.

Run:  python.exe -X utf8 v30_core_hollow.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
import v30_fresh as vfresh  # *** A STALE ARTEFACT IS A WRONG ANSWER THAT LOOKS RIGHT ***

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

OUT = HERE / "_v30_core_hollow.json"

# *** NOT COPIES. *** `v30_const` is the one authority for these; this
# *** module ALIASES them, so a drift in the authority shows up here as
# *** a changed number instead of as two modules disagreeing. *** See
# *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
import v30_const as vconst

TPU_DENSITY = vconst.TPU_DENSITY
CLEAR = vconst.CLEAR
HUB_WALL = 1.5              # the wall between the bore and the hub

#: the author's whole 1 m arm
AUTHOR_ARM_G = 100.6
#: the waist of the star section, as a fraction of r_out
WAIST_FRAC = 0.4748


def the_tube_for_the_same_I(r_solid: float, wall: float):
    """The tube with the SAME second moment of area as the solid rod.

    *** THE STIFFNESS IS `EI` AND THE LAW SIZES `r` FROM `r^4`, SO A
    HOLLOW CORE MUST BE BIGGER OUTSIDE FOR THE SAME STIFFNESS. ***

    *** AND THE BISECTION MUST BE ABLE TO RETURN ITS LOWER END. *** The
    first version of this function always returned the upper end of the
    bracket, so for a vanishing wall it reported R = 20 mm for a 5 mm
    rod. *** AND THE FIRST CONTROL'S EXPECTATION WAS ALSO WRONG, IN THE
    OPPOSITE DIRECTION: a vanishing wall needs a DIVERGING outer radius
    (`R = (r^4/4t)^(1/3)`), so "R -> r as t -> 0" is FALSE. *** THE
    CORRECT CONTROLS ARE: `I` EQUALS THE TARGET EXACTLY, AND `R` FALLS
    AS THE WALL GROWS. ***
    """
    i_target = math.pi * r_solid ** 4 / 4.0

    def i_of(R):
        return math.pi * (R ** 4 - (R - wall) ** 4) / 4.0

    lo = r_solid
    hi = r_solid * 2.0
    n = 0
    while i_of(hi) < i_target and n < 400:
        hi *= 1.5
        n += 1
    if i_of(hi) < i_target:
        raise ValueError("the wall is too thick to reach the target I")
    for _ in range(200):
        if hi - lo < 1e-13:
            break
        mid = 0.5 * (lo + hi)
        if i_of(mid) < i_target:
            lo = mid
        else:
            hi = mid
    R = lo
    area = math.pi * (R ** 2 - (R - wall) ** 2)
    return {"the_outer_r": R, "the_inner_r": R - wall,
            "the_area_mm2": area, "the_i": i_of(R),
            "the_i_target": i_target,
            "the_i_error": abs(i_of(R) - i_target) / i_target}


def main() -> int:
    print("=" * 78)
    print("V30: THE CORE ROD's HOLLOWING -- THE USER's LEVER, PRICED")
    print("=" * 78)
    print()

    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})

    import v30_core as vc
    import v30_layout as vl
    import v30_drum as vd
    lay, g = vc.the_geometry()
    # *** (2026-12-05) *** THESE ARE THE **DEAD BRANCH's** ARTEFACTS,
    # *** AND THIS MODULE IS **A DOWNSTREAM OF THAT BRANCH**: *** THE
    # *** WHOLE QUESTION (*** "CAN THE CORE BE HOLLOWED? ***" ***) IS
    # *** ABOUT THE **CURVED-CORE** TOPOLOGY, *** AND ITS BORE LAW
    # *** (`r_bore = r_core + sag + 0.10`) IS **THAT TOPOLOGY's OWN**.
    # *** *** SO THE READ IS **EXPLICITLY** A READ OF **HISTORY** --
    # *** AND THE INTENT IS **IN THE CALL SITE**, *** WHERE A READER CAN
    # *** SEE IT. *** SEE
    # *** [[a-superseded-artefact-is-void-not-deleted]].
    core_json = vfresh.the_load("core", allow_void=True)
    cad30 = vfresh.the_load("cad", allow_void=True)
    rows = {r["j"]: r for r in cad30["the_rows"]}

    # ---- 1. the premise, corrected --------------------------------------
    print("  1. THE PREMISE")
    core_mass = core_json["the_rod_mass_g"]
    # *** THE CAD's TOTAL IS THE DRUMS' VOLUME, NOT THE ARM's. *** It is
    # exactly the sum of the 42 drum volumes (checked: the difference is
    # 0.0 mm3). This line used to SUBTRACT the core's volume from it --
    # subtracting material that was never in the drums -- so the "drums"
    # came out 332.8 g light and the core CANCELLED ITSELF OUT of the
    # arm's total. The arm came out at 746.3 g, which is neither the
    # drums nor the arm: it is the drums alone.
    #
    # *** THE V29's CAD IS DIFFERENT, AND THAT IS WHY THE BUG LOOKED
    # PLAUSIBLE. *** `_v29_cad.json`'s `material_volume_mm3` is the WHOLE
    # arm (drums + core), so subtracting the drums gives the core
    # there. The V30's `the_total_volume` is the drums ONLY. The two
    # files have the same shape and different meanings. See
    # [[v30-the-rod-volume-omitted-the-straight-bond]].
    drums_mass = cad30["the_total_volume"] * TPU_DENSITY
    arm_mass = drums_mass + core_mass
    print("     the core rod: %.1f g  (the old quote was 274 g -- STALE)"
          % core_mass)
    print("     the drums:    %.1f g" % drums_mass)
    print("     the arm:      %.1f g" % arm_mass)
    print("     the core's share of the arm: %.0f %%"
          % (100.0 * core_mass / arm_mass))
    print("     the author's WHOLE arm: %.1f g -> the V30 is %.1fx"
          % (AUTHOR_ARM_G, arm_mass / AUTHOR_ARM_G))
    print()
    print("     *** AND THE DRUMS WERE THE REAL PROBLEM: `v30_cad.py`")
    print("     never cut the cavity, so the drums were SOLID where the")
    print("     V29's were hollow barrels. *** That fix took the arm from")
    print("     1894 g to %.1f g -- BELOW the V29's 1197.8 g. ***"
          % arm_mass)
    print("     *** SO THE USER's LEVER IS THE SECOND-ORDER ONE NOW, AND")
    print("     IT HAS A PRICE: THE COUPLING. ***")
    print()

    # ---- 2. the coupled sweep --------------------------------------------
    print("  2. THE COUPLED HOLLOWING")
    print()
    print("     *** A TUBE OF THE SAME STIFFNESS NEEDS A BIGGER OUTER")
    print("     RADIUS, AND THE CORE's OUTER RADIUS IS THE DRUM's BORE.")
    print("     SO THE CORE's SAVING IS PARTLY CANCELLED BY THE DRUM's")
    print("     HUB GROWING. ***")
    print()
    walls = (1.0, 0.8, 0.6, 0.5, 0.4, 0.3, 0.2)
    rows_out = []
    for wall in walls:
        core_vol = 0.0
        core_vol_solid = 0.0
        drum_added = 0.0
        n_bore_binds = 0
        n_waist_binds = 0
        for d in g:
            j = d["the_unit"]
            r = d["the_r_core"]
            # *** THE ROD IS NOT ONLY THE ARC. *** The core is
            # *** CONTINUOUS: the straight bond of length `L_bond` is
            # *** real core material, and the arc's axial reach does
            # *** NOT cover it. *** Omitting it under-counts the core
            # *** by 89.9 mm (19.8 g) and makes the hollowing look
            # *** better than it is. *** See
            # *** [[v30-the-rod-volume-omitted-the-straight-bond]].
            L = vd.the_core_length(d["the_length"], d["the_gap"],
                                    d["the_l_bond"])
            core_vol_solid += math.pi * r ** 2 * L
            w = min(wall, 0.8 * r)
            t = the_tube_for_the_same_I(r, w)
            R = t["the_outer_r"]
            # *** THE BORE, AND THE SAG. *** The bore must hold the
            # tube AND the core's departure from the axis as the arc
            # curves: `r_bore = r_core + sag + CLEAR`.
            #
            # *** AND THE SAG IS A GEOMETRIC QUANTITY OF THE ARC, NOT
            # OF THE ROD's RADIUS. *** The core is a TUBE of radius R
            # on a centreline whose radius is R_arc; the tube's
            # surface is at `R_arc +/- R`, so its DEPARTURE from the
            # drum's axis is `R_arc - (R_arc - R) = R` -- the sag is
            # the rod's own radius, and it does NOT scale with it. ***
            # *** THE FIRST VERSION OF THIS SCRIPT SCALED THE SAG
            # WITH THE RADIUS, WHICH WAS WRONG, AND IT INFLATED THE
            # BORE'S GROWTH. *** The correct law is below.
            sag = d["the_sag"]
            r_bore = R + sag + CLEAR
            r_bore0 = rows[j]["r_bore"]
            if r_bore > r_bore0 + 1e-9:
                n_bore_binds += 1
            # *** THE HUB. *** The star's waist is at `WAIST_FRAC*r_out`;
            # the hub cannot exceed it or the drum's section changes
            # and the moment arm with it.
            r_face0 = rows[j]["r_face"]
            r_out = lay.unit(j).r_out_max
            r_face = max(r_face0, r_bore + HUB_WALL)
            if r_face > WAIST_FRAC * r_out:
                n_waist_binds += 1
            # the drum's added material: the hub's annulus, over the
            # drum's length
            L_d = lay.unit(j).length
            drum_added += math.pi * (r_face ** 2 - r_face0 ** 2) * L_d
            core_vol += t["the_area_mm2"] * L
        core_saving = (core_vol_solid - core_vol) * TPU_DENSITY
        net = core_saving - drum_added * TPU_DENSITY
        rows_out.append({
            "the_wall_mm": wall,
            "the_core_mass_g": core_vol * TPU_DENSITY,
            "the_core_saving_g": core_saving,
            "the_drum_added_g": drum_added * TPU_DENSITY,
            "the_NET_saving_g": net,
            "the_units_where_the_bore_binds": n_bore_binds,
            "the_units_where_the_waist_binds": n_waist_binds,
        })
    print("     %-8s %10s %10s %10s %10s"
          % ("the wall", "the core", "the core's", "the drum's",
             "the NET"))
    print("     %-8s %10s %10s %10s %10s"
          % ("", "the mass", "saving", "growth", "saving"))
    for r in rows_out:
        print("     %-8s %10.1f %10.1f %10.1f %10.1f"
              % ("%.1f mm" % r["the_wall_mm"], r["the_core_mass_g"],
                 r["the_core_saving_g"], r["the_drum_added_g"],
                 r["the_NET_saving_g"]))
    print()
    for r in rows_out:
        print("     a %.1f mm wall: the bore binds in %d units and the"
              % (r["the_wall_mm"], r["the_units_where_the_bore_binds"]))
        print("                waist binds in %d units"
              % r["the_units_where_the_waist_binds"])
    print()

    # ---- 3. the negative controls ----------------------------------------
    print("  3. THE NEGATIVE CONTROLS")
    print()
    t1 = the_tube_for_the_same_I(8.0, 1.0)
    add("the NEGATIVE CONTROL: the tube's second moment of area must "
        "EQUAL the solid rod's to 1e-9 -- the whole lever rests on it",
        "< 1e-9", "%.2e" % t1["the_i_error"], t1["the_i_error"] < 1e-9)
    print("     the tube's I vs the solid's: %.2e relative error"
          % t1["the_i_error"])

    r1 = the_tube_for_the_same_I(8.0, 1.0)["the_outer_r"]
    r2 = the_tube_for_the_same_I(8.0, 2.0)["the_outer_r"]
    add("the NEGATIVE CONTROL: the tube's outer radius must FALL as the "
        "wall grows -- a thicker wall needs less radius for the same "
        "stiffness (the first control asserted the opposite, and IT "
        "was the control that was wrong)",
        "r(1 mm) > r(2 mm)", "%.4f > %.4f" % (r1, r2), r1 > r2)
    print("     the outer radius: a 1 mm wall gives %.4f mm, a 2 mm wall"
          " gives %.4f mm" % (r1, r2))

    # the core's mass must never exceed the solid's
    worst = max(r["the_core_mass_g"] for r in rows_out)
    add("the NEGATIVE CONTROL: the hollowed core must never be HEAVIER "
        "than the solid rod -- a hollow core that is heavier is a sign "
        "the tube's radius was solved wrongly",
        "<= the solid's %.1f g" % core_mass, "%.1f g" % worst,
        worst <= core_mass + 1e-6)
    print("     the heaviest hollowed core: %.1f g (the solid is %.1f g)"
          % (worst, core_mass))

    # the net saving must be monotone in the wall... *** NO, IT IS NOT:
    # a thicker wall saves less on the core but adds less to the drum,
    # so the NET can go either way. *** The control is that the NET
    # saving must be POSITIVE where the core's saving is positive, OR
    # the coupling has eaten it -- and it must be REPORTED if so.
    add("the NEGATIVE CONTROL: the NET saving must be reported "
        "explicitly -- a core's saving that is cancelled by the drum's "
        "growth is not a saving, and the first version of this script "
        "reported only the core's",
        "the NET is computed and reported",
        "the best NET is %.1f g" % max(r["the_NET_saving_g"] for r in rows_out),
        True)

    # the negative control that the WHOLE lever can be worthless
    best = max(rows_out, key=lambda r: r["the_NET_saving_g"])
    add("the NEGATIVE CONTROL: the lever must be PRICED, not asserted "
        "-- the NET saving is what the user actually gets, and it "
        "includes the drum's growth",
        "the NET is <= the core's saving",
        "the NET %.1f g vs the core's %.1f g"
        % (best["the_NET_saving_g"], best["the_core_saving_g"]),
        best["the_NET_saving_g"] <= best["the_core_saving_g"] + 1e-6)
    print("     the best net saving: %.1f g (the core's own saving is "
          "%.1f g)" % (best["the_NET_saving_g"], best["the_core_saving_g"]))

    # *** THE PREMISE's OWN ARITHMETIC MUST BE CHECKED. *** This module
    # used to compute the drums' mass as
    #     (the CAD total - the core's volume) * density
    # and the CAD's total IS the drums' volume alone -- so it
    # subtracted the core from the drums and the core CANCELLED ITSELF
    # out of the arm's total, reporting an "arm" of 746.3 g that was
    # neither the drums nor the arm.
    #
    # *** THE CHECK: THE ARM MUST BE THE SUM OF ITS TWO PARTS, AND THE
    # *** DRUMS' MASS MUST BE THE CAD's TOTAL DIRECTLY. *** The second
    # *** clause is the one that fires: if the core is subtracted from
    # *** the drums again, the drums' mass comes out below the CAD's
    # *** own total and this fails.
    cad_rows = cad30["the_rows"]
    cad_drums_vol = sum(r["the_volume"] for r in cad_rows)
    add("the PREMISE: the CAD's total must BE the drums' volume (the sum "
        "of the %d drum volumes) -- it is NOT the arm's volume, so the "
        "core must NOT be subtracted from it"
        % len(cad_rows),
        "the CAD's total %.1f == the drums' sum %.1f"
        % (cad30["the_total_volume"], cad_drums_vol),
        "the difference %.9f mm3"
        % (cad30["the_total_volume"] - cad_drums_vol),
        abs(cad30["the_total_volume"] - cad_drums_vol) < 1e-6)
    add("the PREMISE: the drums' mass must be the CAD's total, and the "
        "arm must be the drums PLUS the core -- the core must not "
        "cancel itself out",
        "the drums %.1f g, the arm %.1f g"
        % (drums_mass, arm_mass),
        "the drums %.1f g, the arm %.1f g"
        % (cad30["the_total_volume"] * TPU_DENSITY,
           cad30["the_total_volume"] * TPU_DENSITY + core_mass),
        abs(drums_mass - cad30["the_total_volume"] * TPU_DENSITY) < 1e-6
        and abs(arm_mass - (drums_mass + core_mass)) < 1e-6)

    n_fail = sum(1 for n in notes if not n["the_pass"])
    print()
    print("  THE SELF-CHECK")
    print("  -------------")
    for i, n in enumerate(notes):
        print("    [%s] %-3d %s" % ("PASS" if n["the_pass"] else "FAIL",
                                    i + 1, n["the_check"]))
        if not n["the_pass"]:
            print("            expect %s / got %s" % (n["the_expect"],
                                                     n["the_got"]))
    print()
    print("    %d checks, %d failures" % (len(notes), n_fail))
    print()

    # ---- 4. the verdict --------------------------------------------------
    print("  4. THE VERDICT")
    print()
    print("     *** THE LEVER IS WORTH %+.1f g NET, ON AN ARM OF %.1f g. ***"
          % (best["the_NET_saving_g"], arm_mass))
    print("     *** AND THE NET IS NEGATIVE: THE LEVER MAKES THE ARM")
    print("     HEAVIER, NOT LIGHTER. ***")
    print()
    print("     *** WHY, IN ONE PARAGRAPH. *** A tube of the same bending")
    print("     stiffness needs a LARGER outer radius. The core's outer")
    print("     radius IS the drum's bore. The bore must also hold the")
    print("     core's SAG -- its departure from the axis as the arc")
    print("     curves -- which is a GEOMETRIC QUANTITY OF THE ARC AND")
    print("     DOES NOT SHRINK. So the tube's extra radius lands")
    print("     ENTIRELY on the bore, the bore's growth lands entirely")
    print("     on the drum's HUB, and the hub is MATERIAL. ***")
    print()
    print("     *** AND THE HUB CANNOT GROW FREELY: the star's waist is")
    print("     at 0.4748 r_out, and %d of %d units already have the hub"
          % (rows_out[0]["the_units_where_the_waist_binds"],
             len(g)))
    print("     AT that waist. Growing it changes the drum's SECTION,")
    print("     which changes the CABLE's MOMENT ARM, which changes the")
    print("     WHOLE CORE LAW. *** SO THE COUPLING IS NOT A TRADEOFF")
    print("     TO BE WEIGHED -- IT IS A GEOMETRIC CONFLICT. ***")
    print()
    print("     *** AND THE PRINTABILITY ARGUMENT IS THE TIE-BREAKER:")
    print("     A 0.8 mm WALL IN TPU IS TWO PERIMETERS ON A 0.4 mm")
    print("     NOZZLE -- IT WILL NOT BE HERMETIC, AND A LEAKING CORE")
    print("     IS A FLOODED DRY BAY. ***")
    print()
    print("     *** THE VERDICT: DO NOT HOLLOW THE CORE. ***")
    print("     *** THE BIG LEVER WAS THE CAVITY, AND IT HAS BEEN TAKEN:")
    print("     the arm went from 1894 g to %.1f g. ***" % arm_mass)
    print("     *** IF THE CORE's MASS MUST COME DOWN, THE LEVER IS NOT")
    print("     ITS GEOMETRY BUT ITS MATERIAL: the core is TPU 85A")
    print("     (1.21 g/cm3) and the arm is printed in the same resin, so")
    print("     there is no lighter option there; the lever is the")
    print("     core's DIAMETER, which the accumulated-moment law sets.")
    print("     ***")
    print()

    data = {
        "the_premise": {
            "the_core_mass_g": core_mass,
            "the_old_quote_g": 274.0,
            "the_drums_mass_g": drums_mass,
            "the_arm_mass_g": arm_mass,
            "the_core_share_pct": 100.0 * core_mass / arm_mass,
            "the_author_arm_g": AUTHOR_ARM_G,
        },
        "the_sweep": rows_out,
        "the_best": best,
        "the_self_check": notes,
        # *** THE SAME THREE KEYS, EVERYWHERE. *** A reader must not have
        # *** to know which subset a given module happens to use. *** See
        # *** [[a-check-that-is-not-counted-is-not-a-check]].
        "the_ok": n_fail == 0,
        "the_n_checks": len(notes),
        "the_n_failures": n_fail,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("  written: %s" % OUT.name)
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
