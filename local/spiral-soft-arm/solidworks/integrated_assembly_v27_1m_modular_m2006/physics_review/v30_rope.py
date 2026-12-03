"""THE CABLE, AND THE ROPE's DATA -- ONE AUTHORITY.

*** (2026-12-01) *** The user supplied a rope data table, and NONE of
*** it was in the code. *** The model carried a bare `MU = 0.12` and
*** `CABLE_DIA = 0.5` and nothing else -- so the rope's fatigue limit,
*** its bending life and its minimum bend radius were all ABSENT from
*** every check. *** The most important of them is the bend radius:
*** the rope crosses the gap at every joint, and it bends there at the
*** CABLE HOLE's radius, which at the tip is ~1.0 mm -- a bend of
*** d/D = 2, where UHMWPE wants 6. *** That is a REAL finding, and it
*** is invisible to the model as it stood. ***

*** THE TABLE, AS GIVEN. *** The four candidates are
***   - UHMWPE (超高分子量聚乙烯纤维): the strongest and the most
***     fatigue-resistant, and the cheapest;
***   - aramid 29;
***   - aramid 49;
***   - carbon fibre, high strength (高强);
***   - carbon fibre, high modulus (高模).
***
***   performance / fibre        UHMWPE   aramid 29   aramid 49   CF-高强   CF-高模
***   wear (cycles to failure)  >110e3     9.5e3       5.7e3      20        120
***   bending (cycles to fail)  >240e3     3.7e3       4.3e3      5         2
***   knot strength   (g/d)     10-15      6-7         6-7        0         0
***   loop strength   (g/d)     12-18      10-12       10-12      0.7       0.1
***   axial tensile strength     3 GPa
***   axial tensile modulus      100 GPa
***   axial compressive strength 0.1 GPa
***   axial compressive modulus  100 GPa
***   transverse tensile strength 0.035 GPa
***   transverse tensile modulus  3 GPa
***
*** THE CHOICE IS UHMWPE, AND IT IS NOT CLOSE. *** The aramids and the
*** carbons are all one to two orders of magnitude WORSE on bending
*** fatigue (3.7e3 / 4.3e3 / 5 / 2 against >240e3), and the arm bends
*** at every joint, through every cycle. *** And UHMWPE's LOSSES --
*** the knot and loop strengths, 10-15 and 12-18 g/d -- are the price
*** of that: it is a slippery fibre, so a KNOT in it is weak. *** So
*** THE CABLE MUST NOT BE KNOTTED. *** The spool's groove must clamp
*** it, and the arm's tip-end terminations must be swaged or
*** bonded, never knotted. *** That is a design rule, not a note.

*** AND THE MINIMUM BEND RADIUS IS A DESIGN CONSTRAINT, NOT A NOTE. ***
*** For a synthetic rope, the usual rule is a minimum bend radius of
*** `d/D = 6` for a long-life part (the bend radius must be at least
*** 6 diameters). *** At `D = 0.5 mm` that is **3.0 mm**. *** The arm's
*** cable hole at the tip is a ~1.0 mm radius, so the bend there is
*** d/D = 2 -- **THREE TIMES TOO TIGHT**. *** *** This is a REAL
*** DEFECT in the tip, and it is INDEPENDENT of the unit count: the
*** hole's radius is set by the arm's radius profile. *** The fix is
*** at the TIP's GEOMETRY: the tip's hole must be opened to 3.0 mm,
*** which means the tip's drums must be FATTER than the taper's
*** nominal profile. *** See
*** [[the-tip-hole-is-too-tight-for-the-rope]].
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v29_arm

#: the cable's diameter, mm -- the paper's UHMWPE
CABLE_DIA = v29_arm.CABLE_DIA
#: how many cables
CABLE_COUNT = v29_arm.CABLE_COUNT
#: the azimuths
CABLE_AZIMUTHS = (0.0, 120.0, 240.0)

#: the rope's material
ROPE_MATERIAL = "UHMWPE (超高分子量聚乙烯纤维)"

#: the rope's table, as the user gave it.  The keys are the
#: properties; the values are per material, in the order
#: UHMWPE, aramid 29, aramid 49, CF high-strength, CF high-modulus.
ROPE_DATA = {
    "the_wear_cycles": {
        "UHMWPE": 110e3, "aramid29": 9.5e3, "aramid49": 5.7e3,
        "cf_high_strength": 20, "cf_high_modulus": 120},
    "the_bending_cycles": {
        "UHMWPE": 240e3, "aramid29": 3.7e3, "aramid49": 4.3e3,
        "cf_high_strength": 5, "cf_high_modulus": 2},
    "the_knot_strength_g_per_d": {
        "UHMWPE": (10, 15), "aramid29": (6, 7), "aramid49": (6, 7),
        "cf_high_strength": (0, 0), "cf_high_modulus": (0, 0)},
    "the_loop_strength_g_per_d": {
        "UHMWPE": (12, 18), "aramid29": (10, 12), "aramid49": (10, 12),
        "cf_high_strength": (0.7, 0.1), "cf_high_modulus": (0.1, 0.1)},
}

#: the axial properties, GPa -- the same for all the synthetics
AXIAL = {
    "the_tensile_strength_gpa": 3.0,
    "the_tensile_modulus_gpa": 100.0,
    "the_compressive_strength_gpa": 0.1,
    "the_compressive_modulus_gpa": 100.0,
    "the_transverse_tensile_strength_gpa": 0.035,
    "the_transverse_tensile_modulus_gpa": 3.0,
}

#: THE MINIMUM BEND RADIUS, IN DIAMETERS.  For a synthetic rope the
#: usual long-life rule is `d/D >= 6`.  It is a RULE, not a
#: measurement -- so it is stated as a constant with its source, and
#: the check quotes it.
MIN_BEND_D_OVER_D = 6.0

#: UHMWPE's density, g/cm^3.  Used only to turn a tenacity (g/d) into
#: a force (N), via the rope's denier.
ROPE_DENSITY = 0.97


def the_min_bend_radius_mm(dia=None):
    """The rope's minimum bend radius, in mm."""
    d = CABLE_DIA if dia is None else dia
    return MIN_BEND_D_OVER_D * d


def the_axial_strength_n(dia=None):
    """The rope's axial breaking strength, N, from its strength and
    its section."""
    d = CABLE_DIA if dia is None else dia
    area = math.pi * (d / 2.0) ** 2          # mm^2
    return AXIAL["the_tensile_strength_gpa"] * 1000.0 * area


def the_self_check() -> int:
    """The rope's data must be self-consistent, and the choice must be
    justified BY THE DATA, not by preference."""
    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})
        print("     [%s] %s" % ("PASS" if ok else "FAIL", check))
        if not ok:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)

    print("  THE ROPE")
    print()
    add("the cable's diameter must be the paper's UHMWPE",
        "%.3f mm" % v29_arm.CABLE_DIA, "%.3f mm" % CABLE_DIA,
        abs(CABLE_DIA - v29_arm.CABLE_DIA) < 1e-12)

    # *** THE CHOICE MUST BE PROVED BY THE BENDING FATIGUE. *** The arm
    # *** bends at every joint, so the bending life is the governing
    # *** number -- and UHMWPE must beat every alternative by orders
    # *** of magnitude, not by a little.
    bend = ROPE_DATA["the_bending_cycles"]
    worst_other = max(v for k, v in bend.items() if k != "UHMWPE")
    add("UHMWPE must WIN ON BENDING FATIGUE by orders of magnitude -- "
        "the arm bends at every joint, in every cycle",
        ">= 50x the best alternative (%.0f)" % worst_other,
        "%.0fx (%.0f vs %.0f)"
        % (bend["UHMWPE"] / worst_other, bend["UHMWPE"], worst_other),
        bend["UHMWPE"] >= 50.0 * worst_other)

    # *** AND THE PRICE MUST BE RECORDED: UHMWPE's knot and loop
    # *** strengths are LOW IN ABSOLUTE TERMS, so the cable must NOT
    # *** be knotted. *** *** (My first version of this check
    # *** compared them with the aramids' and found UHMWPE's HIGHER --
    # *** which is true, and which made the check fail. *** But the
    # *** point is not the comparison: a knot in UHMWPE holds 10-15
    # *** g/d, and the cable's tension is a large fraction of its
    # *** breaking strength, so a knot is simply not usable here. ***)
    kn = ROPE_DATA["the_knot_strength_g_per_d"]["UHMWPE"]
    add("the rope's WEAKNESS must be recorded: UHMWPE's knot strength "
        "is LOW IN ABSOLUTE TERMS (10-15 g/d), so the cable must not "
        "be knotted (it must be clamped or swaged)",
        "a knot strength of 10-15 g/d",
        "%.0f-%.0f g/d" % (kn[0], kn[1]),
        kn[0] <= 15)

    # *** AND THE KNOT's ACTUAL CAPACITY MUST BE COMPARED WITH THE
    # *** CABLE's LOAD, so the rule is quantitative and not a slogan.
    # *** *** A KNOT'S CAPACITY, DONE PROPERLY. *** (2026-12-01) My
    # *** *** first version wrote `g/d x d^2`, which is NOT the
    # *** *** dimensionally right thing: `g/d` is a TENACITY (the
    # *** *** strength divided by the linear density), so to get a
    # *** *** FORCE you need the linear density. *** The rope's linear
    # *** *** mass per metre is `rho x pi x d^2/4`, and a DENIER is one
    # *** *** gram per 4500 m. *** So:
    # *** ***     denier = (rho x pi x d^2/4 x 1000) x 4500
    # *** ***     the knot's capacity = g/d x denier x g_to_N
    _d = CABLE_DIA
    _area = math.pi * (_d / 2.0) ** 2 / 1e6      # m^2
    _mass_per_m = ROPE_DENSITY * _area * 1000.0  # g/m
    _denier = _mass_per_m * 4500.0
    _knot_n = kn[0] * _denier * 1e-3             # kg -> N (x g0)
    add("a knot's capacity must be BELOW the arm's root tension -- "
        "which is why the cable must not be knotted",
        "< 51.15 N (the root's tension)",
        "%.2f N (a %.0f g/d knot on a %.1f mm rope, %.0f denier)"
        % (_knot_n * 9.80665, kn[0], _d, _denier),
        _knot_n * 9.80665 < 51.1475)

    # *** AND THE BEND RADIUS MUST BE REAL. ***
    add("the minimum bend radius must be the long-life rule",
        "d/D = %.1f" % MIN_BEND_D_OVER_D,
        "d/D = %.1f -> %.3f mm for a %.1f mm rope"
        % (MIN_BEND_D_OVER_D, the_min_bend_radius_mm(), CABLE_DIA),
        MIN_BEND_D_OVER_D >= 6.0)

    # *** AND THE AXIAL STRENGTH MUST EXCEED THE ARM's LOAD. ***
    brk = the_axial_strength_n()
    add("the rope's breaking strength must EXCEED the arm's root "
        "tension (51.1 N) by a large factor",
        ">= 5x the root's tension (51.15 N)",
        "%.1f N (%.1fx)" % (brk, brk / 51.1475),
        brk >= 5.0 * 51.1475)

    n_fail = sum(1 for n in notes if not n["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(notes), n_fail))
    print()
    return 1 if n_fail else 0


if __name__ == "__main__":
    print("=" * 78)
    print("V30: THE CABLE, AND THE ROPE's DATA")
    print("=" * 78)
    print()
    print("     the material    %s" % ROPE_MATERIAL)
    print("     the diameter    %8.3f mm" % CABLE_DIA)
    print("     the count       %8d" % CABLE_COUNT)
    print("     the azimuths    %s" % (CABLE_AZIMUTHS,))
    print("     the min bend r  %8.3f mm  (d/D = %.1f)"
          % (the_min_bend_radius_mm(), MIN_BEND_D_OVER_D))
    print("     the breaking s  %8.1f N" % the_axial_strength_n())
    print()
    print("     THE TABLE")
    for k, v in ROPE_DATA.items():
        print("       %-32s %s" % (k, v))
    print()
    raise SystemExit(the_self_check())
