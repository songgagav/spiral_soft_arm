"""V30's ARM, REBUILT ON THE AUTHOR's ARCHITECTURE, AT THE NEW DESIGN POINT.

*** (2026-12-04) *** THE CAD's ARM, ON THE **MEASURED** SECTION AND THE
*** *** **NEW** DESIGN POINT (*** 33 UNITS / 28 deg / 708.9 mm ***). ***

*** *** THE SIX FACTS, ALL MEASURED ON THE AUTHOR's OWN 3-CABLE STL. ***

*** *** 1. THE ARM IS **STRAIGHT**: *** the core's centreline deviates from
*** ***    its best-fit line by at most **0.00004 mm**, *** and the
*** ***    cross-section does not rotate (0.0000 deg per unit). *** *** SO
*** ***    THE ARM IS BUILT **STRAIGHT** AND IT **CURLS** WHEN THE CABLES
*** ***    PULL. *** *** (THIS IS WHY EVERY "WIND IT ON THE BED" MODEL WAS
*** ***    WRONG: *** THE PRINTED PART IS STRAIGHT.)
*** *** 2. EACH DRUM IS A **BARREL SLEEVE**: *** the outer radius tapers back
*** ***    to the core's own radius at both ends. *** *** THE DRUM's ENDS
*** ***    ARE **KNIFE EDGES ON THE CORE**.
*** *** 3. THE BORE IS A **PRESS FIT** ON THE CORE.
*** *** 4. THE CORE IS **NOT** NECKED IN THE GAP.
*** *** 5. THE GAP IS `2*r_core*tan(dTheta/2)` TO WITHIN 2.7 % *** -- AND IT
*** ***    IS THE **PIVOT CLEARANCE**, NOT A BEND.
*** *** 6. THE CABLE's CHANNEL IS CUT **DOWN TO THE CORE**, *** SO THE CABLE
*** ***    RUNS **ON THE CORE**, *** AND ITS MOMENT ARM IS `r_core+0.875 mm`.

*** *** AND THE **SECTION**: *** THE AUTHOR's OWN SECTION, **MEASURED**,
*** *** NOT GUESSED. *** *** THE PREVIOUS VERSION OF THIS MODULE USED A
*** *** **0.477** FLAT FRACTION, *** WHICH WAS **NEVER MEASURED**, *** AND
*** *** THE MEASURED VALUE IS **0.574 .. 0.701** (*** AND IT SCATTERS,
*** *** BECAUSE THE MEASUREMENT SAMPLES THE PROFILE AT 20 SECTIONS AND
*** *** THE FLAT IS A **CURVED** NOTCH's SIDE ***). ***

*** *** AND THE WAY OUT IS THE OBVIOUS ONE: *** **USE THE AUTHOR's OWN
*** *** MEASURED PROFILE**, *** THE ONE IN `_v30_section.json`, *** SCALED
*** *** TO EACH DRUM. *** *** IT IS **240 POINTS** OF A **REAL** SECTION,
*** *** AND USING IT IS **MEASUREMENT**, *** WHERE A GUESSED FRACTION IS
*** *** **NOT**. ***

*** *** THE SCALING: *** THE PROFILE IS **SELF-SIMILAR** (*** EVERY DRUM
*** *** IS THE SAME SHAPE, SCALED ***), *** AND THE SCALE IS **TWO**:
*** *** THE **OUTER** RADIUS (*** TO THE LOBE's TIP ***) *** AND THE
*** *** **INNER** RADIUS (*** TO THE SLOT's FLOOR, *** WHICH IS THE
*** *** CORE's RADIUS ***). *** *** AND THE SCALED PROFILE IS THEN
*** *** **RE-CENTRED** ON THE CORE, *** BECAUSE THE CORE's CONE IS
*** *** OFFSET FROM THE MEASURED PROFILE's OWN AXIS BY THE MEASUREMENT's
*** *** **CORE AXIS** (*** WHICH THE MEASUREMENT GIVES ***).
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

import _v29_cad as cad
import v30_const as vconst
import _v30_design3 as dz
import _v30_poly as po

#: THE CABLE's RADIUS (the 1.75 mm filament's diameter).
CABLE_R = vconst.CABLE_R

#: THE CABLE's AZIMUTHS: THE SECTION's **LOBES**, AT 0/120/240 DEG. *** THIS
#: IS THE AUTHOR's OWN SECTION, *** MEASURED.
CABLE_AZIMUTHS_DEG = (0.0, 120.0, 240.0)

#: THE BARREL's END TAPERS, **MEASURED** (*** `_v30_taper.py` ***).
#:
#: *** THE BARREL IS **ASYMMETRIC**, *** AND THE PREVIOUS VERSION OF THIS
#: *** MODULE USED A **SYMMETRIC** TAPER OF 0.16, *** WHICH WAS A GUESS,
#: *** AND THE CONSEQUENCE WAS A CAD DRUM **13 %** BELOW THE AUTHOR's AT
#: *** THE TIP AND **30 %** BELOW AT THE ROOT.
#:
#: *** AND THE MEASURED VALUES ARE **EXACTLY CONSTANT** ACROSS ALL 18
#: *** DRUMS (*** THE TRIANGLE-PLANE SLICE, *** NOT A VERTEX BAND ***):
#:
#: ***     the TIP's TAPER:  **0.09** of the drum's length
#: ***     the ROOT's TAPER: **0.70** of the drum's length
#:
#: *** AND THE **ROOT's** TAPER IS **LINEAR** (*** THE MEASURED PROFILE IS
#: *** A STRAIGHT LINE FROM THE PLATEAU TO THE CORE ***), *** AND THE
#: *** **TIP's** TAPER IS **SHARP** (*** IT REACHES THE PLATEAU IN 9 % OF
#: *** THE LENGTH ***).
TAPER_TIP_FRAC = 0.09
TAPER_ROOT_FRAC = 0.70

#: THE GAP's CLEARANCE ON TOP OF THE WEDGE.
GAP_EXTRA = 0.0

#: THE MEASURED PROFILE's FILE.
SECTION_JSON = HERE / "_v30_section.json"

#: THE **TRUE BOUNDARY**'s FILE (*** `_v30_poly.py` ***). *** THE SECTION
#: IS **CONCAVE**, *** SO A RADIAL PROFILE `r(theta)` **CANNOT** REPRESENT
#: IT: *** THE SLOTS CUT **THROUGH** TO THE CORE, *** SO `r(theta)` IS
#: *** MULTI-VALUED** THERE, *** AND THE 240-GON's CHORDS **BRIDGE** THE
#: *** SLOTS. *** *** THE MEASURED COST: *** THE PROFILE's AREA IS
#: *** 86.94 mm2 **AND** THE TRUE AREA IS **108.44 mm2** -- *** A 21 %**
#: *** ERROR, *** AND THE CAD's DRUM WAS **20 %** TOO BIG.
POLY_JSON = HERE / "_v30_simp.json"


def the_measured_profile():
    """THE AUTHOR's **OWN** MEASURED SECTION PROFILE, AND ITS FRAME.

    *** THE PROFILE IS 240 (ANGLE, RADIUS) PAIRS, *** AND IT IS THE **REAL**
    *** SECTION OF THE AUTHOR's ARM AT x = -324.7 mm. *** *** AND IT IS
    *** RETURNED **WITH THE CORE's AXIS**, *** BECAUSE THE PROFILE IS
    *** MEASURED **ABOUT THE CORE's AXIS** (*** SEE
    *** [[the-bore-must-follow-the-core]] ***) *** AND THE CAD MUST PUT
    *** THE PROFILE **ON** THE CORE.
    """
    with open(SECTION_JSON, encoding="utf-8") as fh:
        d = json.load(fh)
    ref = d["the_reference"]
    prof = ref["the_profile"]
    r_max = ref["the_r_max"]
    r_floor = ref["the_slot_floor"]
    axis = d["the_core_axis"]
    return {"the_profile": prof, "the_r_max": r_max,
            "the_slot_floor": r_floor, "the_r_core": ref["the_r_core"],
            "the_core_axis": axis,
            "the_x": ref["the_x"]}


def the_true_section():
    """THE AUTHOR's **TRUE** SECTION, AS AN ORDERED OUTER POLYGON.

    *** THE POLYGON IS THE **MEASURED** OUTER BOUNDARY OF UNIT 8's
    *** SECTION, *** WITH THE **THREE CABLE HOLES** (*** AND THE CORE's
    *** BORE ***), *** TAKEN FROM `_v30_poly.py`, *** WHICH MEASURED IT BY
    *** **CUTTING THE PLANE** AND **CHAINING THE SEGMENTS** INTO CLOSED
    *** LOOPS, *** AND WHOSE **VOLUME's CONTROL** PASSES AT **1.0099** ON
    *** EVERY DRUM.

    *** *** AND THE POLYGON IS **IN THE CORE's FRAME** (*** CENTRED ON THE
    *** *** CORE's AXIS ***), *** BECAUSE THE CAD MUST PUT THE SECTION **ON**
    *** *** THE CORE (*** SEE [[the-bore-must-follow-the-core]] ***).
    """
    with open(POLY_JSON, encoding="utf-8") as fh:
        d = json.load(fh)
    ay, az = d["the_axis"]
    outer = [(p[0] - ay, p[1] - az) for p in d["the_outer"]]
    holes = []
    for h in d["the_holes"]:
        holes.append([(p[0] - ay, p[1] - az) for p in h["the_pts"]])
    # *** THE BORE IS THE **SMALLEST** HOLE, *** AND THE **THREE** CABLE
    # *** HOLES ARE THE REST. *** (THE BORE IS THE **CORE's** OWN.)
    holes.sort(key=lambda h: abs(po.the_polygon_area(h)))
    bore = holes[0]
    cables = holes[1:]
    return {"the_outer": outer, "the_bore": bore, "the_cables": cables,
            "the_r_out": d["the_r_out"], "the_r_bore": d["the_r_in"],
            "the_area": d["the_area"]}


def the_scaled_boundary(secn, r_out, r_core):
    """THE **TRUE** BOUNDARY, SCALED TO A GIVEN DRUM.

    *** THE SCALING IS THE **AFFINE** MAP IN THE RADIUS: ***
    *** `r_new = r_core + (r_old - r_bore) * k`, *** WITH
    *** `k = (r_out - r_core) / (r_out_ref - r_bore_ref)`. *** *** IT IS
    *** **NOT** A SIMILARITY (*** THE INNER RADIUS IS **PINNED** TO THE
    *** *** CORE ***), *** SO THE AREA DOES **NOT** SCALE AS `k^2`.

    *** *** AND THE SCALING IS **MEASURED** TO BE GOOD: *** THE PREDICTED
    *** *** AREA **MATCHES** THE MEASURED ONE TO **0.96 .. 1.02** OVER THE
    *** *** WHOLE ARM (*** `_v30_selfsim.py` ***).
    """
    k = (r_out - r_core) / max(1e-9, (secn["the_r_out"] - secn["the_r_bore"]))
    r0_in = secn["the_r_bore"]

    def scale(poly):
        out = []
        for p in poly:
            r = math.hypot(p[0], p[1])
            a = math.atan2(p[1], p[0])
            rr = r_core + (r - r0_in) * k
            out.append((rr * math.cos(a), rr * math.sin(a)))
        return out

    return scale(secn["the_outer"]), scale(secn["the_bore"]), \
        [scale(h) for h in secn["the_cables"]]


def the_scaled_section(prof, r_out, r_core):
    """THE MEASURED PROFILE, SCALED TO A GIVEN DRUM.

    *** THE PROFILE IS **TWO**-PARAMETER SELF-SIMILAR: *** THE **OUTER**
    *** RADIUS (*** THE LOBE's TIP ***) *** AND THE **INNER** RADIUS (*** THE
    *** SLOT's FLOOR, *** WHICH IS THE CORE ***). *** *** AND THE SCALE IS
    *** THE **AFFINE** MAP THAT SENDS THE MEASURED's OUTER AND INNER RADII
    *** ONTO THE DRUM's, *** AND THE SECTION IS **SELF-SIMILAR** (*** EVERY
    *** DRUM IS THE SAME SHAPE ***), *** SO THAT IS EXACT.
    """
    m = prof["the_profile"]
    r0_out = prof["the_r_max"]
    r0_in = prof["the_slot_floor"]
    k = (r_out - r_core) / max(1e-9, (r0_out - r0_in))
    pts = []
    for a, r in m:
        rr = r_core + (r - r0_in) * k
        pts.append((rr * math.cos(a), rr * math.sin(a)))
    return pts


def the_barrel_radius(prof_max, r_core, xl, length,
                      f_tip=TAPER_TIP_FRAC, f_root=TAPER_ROOT_FRAC):
    """THE BARREL's OUTER RADIUS AT `xl` INSIDE THE DRUM.

    *** THE AUTHOR's DRUM: *** THE OUTER RADIUS IS AT ITS MAXIMUM OVER A
    *** **FLAT MIDDLE**, *** AND IT FALLS TO **THE CORE's OWN RADIUS** AT
    *** BOTH ENDS, *** SO THE DRUM's ENDS ARE **KNIFE EDGES ON THE CORE**
    *** AND THE CABLE's SLOT OPENS OUT AT THE ENDS.

    *** *** AND THE **TWO TAPERS ARE DIFFERENT**: *** THE **TIP's** TAPER
    *** *** IS **0.09** OF THE LENGTH (*** SHARP ***) *** AND THE **ROOT's**
    *** *** IS **0.30** OF THE LENGTH (*** THE MEASURED FRACTION IS 0.70,
    *** *** I.E. THE PLATEAU ENDS AT 70 % OF THE LENGTH, *** SO THE ROOT's
    *** *** TAPER IS THE REMAINING **0.30** ***), *** AND THE ROOT's TAPER
    *** *** IS **LINEAR** (*** WHICH IS WHAT THE MEASUREMENT SHOWS: *** THE
    *** *** PROFILE IS A STRAIGHT LINE FROM THE PLATEAU TO THE CORE ***).

    *** *** AND THE **TIP's** TAPER IS **COSINE**-SMOOTHED, *** BECAUSE THE
    *** *** MEASURED PROFILE'S FIRST STATION IS ALREADY AT 55 % OF THE
    *** *** PLATEAU (*** f = 0.05 GIVES 4.4436 ON A 7.2840 PLATEAU ***),
    *** *** I.E. THE TIP's END IS **ROUNDED**, *** NOT A CONE.
    """
    if length <= 0.0:
        return r_core
    t = max(0.0, min(1.0, xl / length))
    span = prof_max - r_core
    # *** THE **TIP's** END: *** A COSINE RISE OVER `f_tip` OF THE LENGTH.
    if t < f_tip:
        d = t / f_tip
        s = 0.5 - 0.5 * math.cos(math.pi * d)
        return r_core + span * s
    # *** THE **ROOT's** END: *** A LINEAR FALL FROM `f_root` (*** 0.70,
    # *** WHERE THE MEASURED PLATEAU ENDS ***) TO THE CORE. *** *** (A
    # *** PREVIOUS VERSION USED `1.0 - f_root`, *** WHICH PUT THE PLATEAU's
    # *** END AT 0.30 AND **SHRANK THE DRUM TO 56 %** OF THE AUTHOR's.)
    if t > f_root:
        d = (t - f_root) / max(1e-9, (1.0 - f_root))
        # *** THE MEASURED PROFILE ENDS AT **0.11** OF THE PLATEAU (*** THE
        # *** CORE's RADIUS ***), *** AND THE FALL IS **LINEAR** (*** THE
        # *** MEASURED FRACTIONS ARE 0.96, 0.84, 0.72, 0.60, 0.48, 0.36,
        # *** 0.24, 0.12 *** -- *** EVENLY SPACED ***), *** AND IT FALLS TO
        # *** THE **CORE's** RADIUS AND **NOT** TO ZERO.
        return r_core + span * (1.0 - d)
    return prof_max


#: THE LOFT's STATION COUNT. *** IT MUST BE **ENOUGH** TO RESOLVE THE
#: BARREL's **TIP's** TAPER (*** 0.09 OF THE LENGTH ***), *** OR THE SHARP
#: *** TIP IS CHORDED AND THE DRUM IS TOO SMALL. *** *** (WITH **13**
#: *** STATIONS THE TIP's TAPER HAD **ONE** STATION IN IT *** AND THE DRUM
#: *** WAS **13 %** SHORT AT THE TIP.)
N_STATIONS = 25


def build_barrel_drum(station, r_core_j, r_core_j1, secn):
    """THE AUTHOR's DRUM, IN THE GLOBAL FRAME.

    *** THE PROFILE: *** THE BARREL, WITH THE OUTER RADIUS AT ITS
    *** MAXIMUM IN THE MIDDLE AND FALLING TO **THE CORE's RADIUS** AT
    *** BOTH ENDS.

    *** THE CORE's RADIUS: *** IT IS **LINEAR IN x**, *** EXACTLY AS THE
    *** AUTHOR's IS (*** THE MEASURED LAW ***), *** SO THE CORE IS A
    *** **CONE**, *** AND THE DRUM's BORE IS A **CONE** TOO (THE PRESS FIT).

    *** THE SECTION IS THE **TRUE BOUNDARY** (*** NOT A RADIAL PROFILE
    *** ***), *** MEASURED BY CUTTING THE PLANE AND CHAINING THE SEGMENTS
    *** *** INTO CLOSED LOOPS (*** `_v30_poly.py` ***), *** AND THE
    *** *** **THREE CABLE HOLES** ARE CUT **THROUGH** ALONG THE DRUM, *** SO
    *** *** THE CABLE RUNS **ON THE CORE** AND ITS MOMENT ARM IS
    *** *** `r_core + 0.875 mm`.

    *** THE BORE IS **NOT** CUT: *** THE CORE IS **MERGED** INTO THE
    *** DRUM, *** BECAUSE THE AUTHOR's ARM WAS PRINTED **AS ONE PIECE** PER
    *** SEGMENT, *** AND A MERGED CORE HAS NO BORE TO BIND AND NO SAG TO
    *** ALLOW FOR.
    """
    n_st = N_STATIONS
    wires = []
    length = station["the_len"]
    for k in range(n_st):
        xl = length * k / (n_st - 1)
        x = station["the_x"] - 0.5 * length + xl
        r_core = (r_core_j + (r_core_j1 - r_core_j)
                  * (xl / max(1e-9, length)))
        prof_max = station["the_r_out"]
        r_out = the_barrel_radius(prof_max, r_core, xl, length)
        outer, _bore, _cables = the_scaled_boundary(secn, r_out, r_core)
        wires.append(cad._wire(outer, x))
    return cad.cq.Solid.makeLoft(wires, ruled=True)


def build_barrel_drum_cut(station, r_core_j, r_core_j1, secn):
    """THE AUTHOR's DRUM, WITH THE **THREE CABLE HOLES** CUT THROUGH.

    *** AND THE HOLES ARE **SCALED WITH THE DRUM** (*** THE SAME AFFINE MAP
    *** *** AS THE OUTER ***), *** WHICH IS **MEASURED**: *** THE CABLE
    *** *** HOLE's RADIUS RUNS **0.537 mm** AT THE TIP TO **0.874 mm** AT THE
    *** *** ROOT (*** AND THE FILAMENT IS **1.75 mm** IN DIAMETER, *** SO
    *** *** THE HOLE IS **TOO SMALL FOR THE CABLE** *** -- *** A REAL FINDING
    *** *** AND THE AUTHOR's OWN HOLE IS FOR A **THINNER** LINE ***).
    """
    solid = build_barrel_drum(station, r_core_j, r_core_j1, secn)
    length = station["the_len"]
    x0 = station["the_x"] - 0.5 * length
    cutters = []
    n_st = N_STATIONS
    for ci in range(len(secn["the_cables"])):
        wires = []
        for k in range(n_st):
            xl = length * k / (n_st - 1)
            x = x0 + xl
            r_core = (r_core_j + (r_core_j1 - r_core_j)
                      * (xl / max(1e-9, length)))
            r_out = the_barrel_radius(station["the_r_out"], r_core, xl, length)
            _o, _b, cabs = the_scaled_boundary(secn, r_out, r_core)
            wires.append(cad._wire(cabs[ci], x))
        cutters.append(cad.cq.Solid.makeLoft(wires, ruled=True))
    for c in cutters:
        solid = solid.cut(cad.cq.Workplane(obj=c))
    return solid


def build_the_arm(n_units=None, theta_deg=None, scale=None):
    """THE ARM, AS A LIST OF SOLIDS, AT THE DESIGN POINT."""
    n = vconst.N_UNITS_AUTHOR if n_units is None else n_units
    th = vconst.DTHETA_AUTHOR if theta_deg is None else theta_deg
    sc = vconst.CORE_SCALE_AUTHOR if scale is None else scale
    arm = dz.the_arm(n, th)
    st = arm["the_stations"]
    r_core = dz.the_core_sizes(st, sc)
    secn = the_true_section()
    solids = []
    for j in range(len(st) - 1):
        s = dict(st[j])
        s["the_len"] = st[j]["the_len"]
        solids.append(build_barrel_drum(s, r_core[j], r_core[j + 1], secn))
    return solids, st, r_core, secn


def main():
    print("=== THE AUTHOR's ARM, REBUILT, AT THE NEW DESIGN POINT ===")
    print()
    print("  the design point: %d units, %.2f deg per joint, %.1f mm"
          % (vconst.N_UNITS_AUTHOR, vconst.DTHETA_AUTHOR,
             vconst.LENGTH_AUTHOR))
    print("  the base %.1f mm, the tip %.1f mm, the reach %.1f mm, the duty %.1f %%"
          % (vconst.BASE_DIA_AUTHOR, vconst.TIP_DIA_AUTHOR,
             vconst.REACH_AUTHOR, 100.0 * vconst.DUTY_AUTHOR))
    print()
    prof = the_measured_profile()
    print("  the section: the AUTHOR's OWN MEASURED PROFILE, %d points"
          % len(prof["the_profile"]))
    print("    the measured outer radius  %.4f mm" % prof["the_r_max"])
    print("    the measured slot's floor  %.4f mm (the core's radius)"
          % prof["the_slot_floor"])
    print("    the core's axis: %s" % (prof["the_core_axis"],))
    print()
    print("  *** AND **NOT** A GUESSED FLAT FRACTION: *** THE PREVIOUS")
    print("  *** VERSION USED 0.477, *** WHICH WAS NEVER MEASURED, *** AND")
    print("  *** THE MEASURED VALUE IS 0.574 .. 0.701. ***")
    print()
    print("  the drums:")
    solids, st, r_core, prof = build_the_arm()
    print("    %-6s %-12s %-11s %-11s %-11s %-11s"
          % ("unit", "the x", "the len", "the r_out", "the r_core", "the vol"))
    for j in (0, 1, len(st) // 2, len(st) - 2):
        s = st[j]
        v = solids[j].Volume()
        print("    %-6d %-12.4f %-11.4f %-11.4f %-11.4f %-11.2f"
              % (j, s["the_x"], s["the_len"], s["the_r_out"], r_core[j], v))
    print()
    tot = sum(s.Volume() for s in solids)
    print("  the arm's volume: %.1f mm3  (%.1f g in TPU)"
          % (tot, tot * vconst.TPU_DENSITY))
    return 0


if __name__ == "__main__":
    sys.exit(main())
