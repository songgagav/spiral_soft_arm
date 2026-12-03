"""V30's ARM, REBUILT ON THE AUTHOR's ARCHITECTURE.

*** (2026-12-04) *** THE ARM's GEOMETRY, FROM THE MEASUREMENTS. ***

*** *** THE SIX FACTS, ALL MEASURED ON THE AUTHOR's OWN 3-CABLE STL. ***

*** 1. THE ARM IS **STRAIGHT**: *** the core's centreline deviates from
***    its best-fit line by at most **0.00004 mm**, *** and the
***    cross-section does not rotate (0.0000 deg per unit). *** *** SO
***    THE ARM IS BUILT **STRAIGHT** AND IT **CURLS** WHEN THE CABLES
***    PULL. *** *** (THIS IS WHY EVERY "WIND IT ON THE BED" MODEL WAS
***    WRONG: *** THE PRINTED PART IS STRAIGHT.)
*** 2. EACH DRUM IS A **BARREL SLEEVE**: *** the outer radius tapers back
***    to the core's own radius at both ends (0.674 -> 4.036 -> 0.564 mm
***    on unit 0). *** *** THE DRUM's ENDS ARE **KNIFE EDGES ON THE
***    CORE**.
*** 3. THE BORE IS A **PRESS FIT** ON THE CORE (0.28 % .. 0.43 %
***    tighter).
*** 4. THE CORE IS **NOT** NECKED IN THE GAP.
*** 5. THE GAP IS `2*r_core*tan(dTheta/2)` TO WITHIN 2.7 % *** -- AND IT
***    IS THE **PIVOT CLEARANCE**, NOT A BEND: *** the core cannot bend
***    30 deg in a 0.28 mm gap with a 0.51 mm radius (that would need a
***    98 % surface strain), *** so the drum rotates about the core and
***    the core's bend is taken up over the **WHOLE CELL**.
*** 6. THE CABLE's CHANNEL IS CUT **DOWN TO THE CORE**: *** the slot's
***    floor radius is 0.4869 .. 1.7402 mm against the core's radius
***    0.5058 .. 1.7345 mm -- *** 0.08 % .. 3.7 %, AND CONVERGING. *** ***
***    SO THE CABLE RUNS **ON THE CORE**, *** AND THE CABLE's MOMENT ARM
***    IS `r_core + 0.875 mm`.

*** *** WHAT THIS MODULE BUILDS, AND WHY IT IS DIFFERENT FROM THE V30's
*** *** OLD DRUM (`v30_drum.build_v30_drum`). ***

*** THE OLD DRUM:
***   - had a **CIRCULAR** bore of radius `r_bore = r_core + sag + CLEAR`,
***     *** because the core CURVED THROUGH IT***,
***   - had the cable channel on the drum's **OWN** centreline offset to
***     `pos*r_out` (0.89 of the radius at the root),
***   - had a **flat** end face of radius `r_face = r_bore + WALL`,
***   - and the core was a **CURVED** rod lofted through it.

*** THE NEW DRUM:
***   - has a bore of radius **`r_core` EXACTLY** (the press fit), *** AND
***     THE CORE IS STRAIGHT***,
***   - has the cable channel cut **DOWN TO THE CORE**, *** at the
***     AUTHOR's SLOT GEOMETRY*** (the three-lobed star with three slots
***     whose floor IS the core's radius),
***   - has a **BARREL** profile (the ends taper to the core's radius),
***   - and the core is a **STRAIGHT CONE** (radius linear in x, exactly
***     as the author's is).

*** *** AND THE **JOINT**: *** THE AUTHOR's ARM HAS **NO** JOINT PARTS.
*** *** THE DRUM's ENDS ARE **TAPERED CONES** THAT TOUCH, *** AND THE
*** CABLE PASSES OVER THE TAPER IN THE SLOT. *** *** (THE V30's JOINT
*** WAS A COLLAR AND A SPIGOT, *** AND IT IS **NOT** NEEDED HERE.)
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

import v29_cad as cad
import v30_const as vconst

#: THE CABLE's RADIUS (the 1.75 mm filament's diameter).
CABLE_R = 0.875

#: THE CABLE's AZIMUTHS: THE SECTION's **LOBES**, AT 0/120/240 DEG. *** THIS
#: IS THE AUTHOR's OWN SECTION, *** MEASURED.
CABLE_AZIMUTHS_DEG = (0.0, 120.0, 240.0)

#: THE BARREL's END TAPER: THE FRACTION OF THE DRUM's LENGTH OVER WHICH
#: THE OUTER RADIUS FALLS FROM ITS MAXIMUM TO THE CORE's RADIUS. *** THE
#: AUTHOR's MEASURED PROFILE FALLS OVER ROUGHLY **15 %** OF THE DRUM at
#: THE TIP AND **20 %** AT THE ROOT, *** AND THE VALUE BELOW IS THE ONE
#: THAT MAKES THE ENDS MEET WITHOUT OVERLAPPING.
TAPER_FRAC = 0.16

#: THE GAP's CLEARANCE ON TOP OF THE WEDGE: THE AUTHOR's GAP IS EXACTLY
#: `2*r_core*tan(dTheta/2)`, *** AND THE MEASUREMENT CONFIRMS IT TO
#: 2.7 %, *** SO THE LAW IS USED AS IS.
GAP_EXTRA = 0.0


def the_barrel_radius(prof_max, r_core, xl, length, taper_frac=TAPER_FRAC):
    """THE BARREL's OUTER RADIUS AT `xl` INSIDE THE DRUM.

    *** THE AUTHOR's DRUM: *** THE OUTER RADIUS IS AT ITS MAXIMUM IN THE
    *** MIDDLE AND FALLS TO **THE CORE's OWN RADIUS** AT BOTH ENDS, *** SO
    *** THE DRUM's ENDS ARE **KNIFE EDGES ON THE CORE** AND THE CABLE's
    *** SLOT OPENS OUT AT THE ENDS. ***

    *** THE TAPER IS **COSINE-SMOOTHED**, *** SO THE ENDS MEET THE NEXT
    *** DRUM's ENDS WITHOUT A CORNER. *** *** AND THE PROFILE IS
    *** SYMMETRIC, *** WHICH IS WHAT THE MEASUREMENT SHOWS.
    """
    if length <= 0.0:
        return r_core
    t = max(0.0, min(1.0, xl / length))
    # the distance to the nearest end, normalised
    d = min(t, 1.0 - t) / max(1e-9, taper_frac)
    d = max(0.0, min(1.0, d))
    # a smooth ramp from the core's radius at the end to the maximum
    s = 0.5 - 0.5 * math.cos(math.pi * d)
    return r_core + (prof_max - r_core) * s


def the_section(r_out, r_core, r_cable=CABLE_R):
    """THE AUTHOR's SECTION: A **THREE-LOBED STAR** WITH THREE SLOTS.

    *** THE AUTHOR's OWN SECTION, *** MEASURED FROM HIS STL: *** THREE
    *** LOBES AT 0/120/240 (WHERE THE CABLES RUN) AND THREE FLATS AT
    *** 60/180/300, *** AND THE SECTION IS THE **CONCAVE TRIANGLE** (THE
    *** PROJECT'S OWN READING -- SEE
    *** [[spirobs-section-is-a-concave-triangle-not-a-hexagon]]).

    *** AND THE SLOTS ARE CUT **DOWN TO THE CORE**: *** THE SLOT's FLOOR
    *** IS AT `r_core + r_cable`, *** WHICH IS WHERE THE CABLE's CENTRE
    *** SITS. *** *** SO THE CABLE RUNS **ON THE CORE**. ***

    *** THE OUTLINE IS BUILT AS A POLYGON: *** THE THREE LOBES' TIPS AT
    *** `r_out`, *** THE THREE FLATS AT `r_out * FLAT_FRAC`, *** AND THE
    *** THREE SLOTS' FLOORS AT `r_core + r_cable`. *** *** THE FLAT's
    *** FRACTION IS THE AUTHOR's: *** THE MEASURED FLAT IS AT **0.477**
    *** OF THE LOBE's RADIUS.
    """
    flat = r_out * 0.477
    floor = r_core + r_cable
    pts = []
    n = 96
    for i in range(n):
        a = 2.0 * math.pi * i / n
        # the azimuth's phase relative to the nearest lobe
        k = round(a / (2.0 * math.pi / 3.0)) % 3
        a_lobe = k * (2.0 * math.pi / 3.0)
        a_flat = a_lobe + math.pi / 3.0
        # the radius: the lobe's tip at a_lobe, the flat at a_flat, and
        # the slot's floor in between -- the slot is a NARROW notch
        # centred on the lobe, so the profile is: the flat, then a
        # quick rise to the slot's floor, the floor, then a quick rise
        # to the lobe's tip.
        d_l = abs(((a - a_lobe + math.pi) % (2.0 * math.pi)) - math.pi)
        d_f = abs(((a - a_flat + math.pi) % (2.0 * math.pi)) - math.pi)
        if d_l < math.radians(10.0):
            # the slot: the floor, at the lobe's azimuth
            r = floor + (r_out - floor) * 0.0
        elif d_l < math.radians(30.0):
            f = (d_l - math.radians(10.0)) / math.radians(20.0)
            r = floor + (r_out - floor) * f
        elif d_f < math.radians(30.0):
            f = (d_f - math.radians(30.0)) / math.radians(60.0)
            r = flat + (r_out - flat) * (1.0 - f)
        else:
            f = (d_l - math.radians(30.0)) / math.radians(60.0)
            r = r_out + (flat - r_out) * f
        pts.append((r * math.cos(a), r * math.sin(a)))
    return pts


def build_barrel_drum(lay, j, r_core_j, r_core_j1=None):
    """THE AUTHOR's DRUM j, IN THE GLOBAL FRAME.

    *** THE PROFILE: *** THE BARREL, WITH THE OUTER RADIUS AT ITS
    *** MAXIMUM IN THE MIDDLE AND FALLING TO **THE CORE's RADIUS** AT
    *** BOTH ENDS.

    *** THE CORE's RADIUS: *** IT IS **LINEAR IN x**, *** EXACTLY AS THE
    *** AUTHOR's IS (measured: `r_core(x) = 0.005666*x + 2.674308`,
    *** rms 0.0228 mm). *** *** SO THE CORE IS A **CONE**, *** AND THE
    *** DRUM's BORE IS A **CONE** TOO (THE PRESS FIT).

    *** THE BORE IS **NOT** CUT: *** THE CORE IS **MERGED** INTO THE
    *** DRUM, *** BECAUSE THE AUTHOR's 3-CABLE ARM WAS PRINTED **AS ONE
    *** PIECE** PER SEGMENT, *** AND A MERGED CORE HAS NO BORE TO BIND
    *** AND NO SAG TO ALLOW FOR. *** *** THE BORE IS ONLY NEEDED FOR AN
    *** **ASSEMBLED** ARM, *** AND THE ASSEMBLY IS DONE AT THE **SEGMENT
    *** JOINTS** (the dovetail connectors), *** NOT AT EVERY UNIT.
    """
    u = lay.unit(j)
    n_st = 13
    wires = []
    for k in range(n_st):
        xl = u.length * k / (n_st - 1)
        x = u.x_start + xl
        r_core = r_core_j if r_core_j1 is None else (
            r_core_j + (r_core_j1 - r_core_j) * (xl / max(1e-9, u.length)))
        prof = u.outer_radius(xl)
        r_out = the_barrel_radius(prof, r_core, xl, u.length)
        wires.append(cad._wire(the_section(r_out, r_core), x))
    solid = cad.cq.Solid.makeLoft(wires, ruled=True)
    return solid


def the_core_radius_law(lay, r_core_tip, r_core_root):
    """THE CORE's RADIUS AS A **CONE**, LINEAR IN x.

    *** THE AUTHOR's OWN CORE IS A CONE: *** `r_core(x) = 0.005666*x +
    *** 2.674308`, *** rms 0.0228 mm. *** *** AND THE RATIO TO THE DRUM
    *** FALLS FROM 0.1253 AT THE TIP TO 0.1067 AT THE ROOT, *** SO A
    *** **CONSTANT FRACTION** IS NOT QUITE THE AUTHOR's LAW, *** BUT A
    *** CONE IS, *** AND THE CONE IS WHAT IS BUILT.
    """
    x0 = lay.unit(0).x_start
    x1 = lay.unit(lay.unit_count - 1).x_end
    k = (r_core_root - r_core_tip) / max(1e-9, (x1 - x0))

    def the_r(x):
        return r_core_tip + k * (x - x0)
    return the_r


def main():
    print("=== THE AUTHOR's ARM, REBUILT ===")
    print()
    print("  the six measured facts:")
    print("    1. the arm is STRAIGHT (the centreline is straight to 0.00004 mm)")
    print("    2. each drum is a BARREL SLEEVE (the ends taper to the core)")
    print("    3. the bore is a PRESS FIT on the core")
    print("    4. the core is NOT necked in the gap")
    print("    5. the gap is the PIVOT CLEARANCE, 2*r*tan(dTheta/2)")
    print("    6. the cable's slot is cut DOWN TO THE CORE")
    print()
    print("  so:")
    print("    the drum's profile: a BARREL, the ends at the core's radius")
    print("    the bore: **MERGED** -- no bore, no sag, no clearance")
    print("    the section: the 3-lobed star with three slots to the core")
    print("    the cable's arm: r_core + 0.875 mm")
    print("    the core: a CONE, linear in x")
    print("    the joint: NONE -- the tapered ends simply touch")
    return 0


if __name__ == "__main__":
    sys.exit(main())
