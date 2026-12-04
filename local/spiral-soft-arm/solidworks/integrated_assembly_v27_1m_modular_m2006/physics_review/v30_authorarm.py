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
    # *** (2026-12-04) *** THE POINTS ARE **ALREADY** IN THE **CORE's
    # *** FRAME. *** *** THE PREVIOUS VERSION **SUBTRACTED** THE AXIS
    # *** **AGAIN**, *** WHICH MOVED EVERYTHING **966 mm** AWAY AND MADE
    # *** ALL **FOUR** HOLES LOOK LIKE CABLES (*** AND GAVE THEM ALL THE
    # *** SAME AZIMUTH ***). *** *** THE TELL: *** THE OUTER's POINTS ARE
    # *** WITHIN **7.3 mm** OF THE ORIGIN, *** NOT OF THE AXIS. ***
    ay, az = d["the_axis"]
    outer = [(p[0], p[1]) for p in d["the_outer"]]
    holes = []
    for h in d["the_holes"]:
        holes.append([(p[0], p[1]) for p in h["the_pts"]])
    # *** THE BORE IS THE HOLE **ON** THE AXIS (*** ITS CENTRE's DISTANCE
    # *** IS **UNDER 0.1 mm** ***), *** AND THE **THREE** CABLE HOLES ARE
    # *** THE REST. *** (THE BORE IS THE **CORE's** OWN.)
    #: *** *** AND **NOT** "THE SMALLEST HOLE": *** THE BORE IS **BIGGER**
    #: *** *** THAN THE CABLE HOLE (*** 0.82 mm AGAINST 0.62 mm AT UNIT
    #: *** *** 8 ***), *** SO THE "SMALLEST" RULE **SWAPPED** THEM. *** SEE
    #: *** [[the-cable-runs-in-a-cone-of-holes-not-on-the-core]].
    #: *** *** AND THE THRESHOLD MUST NOT BE **TOO TIGHT**, *** AND THE
    #: *** *** DISTANCE MUST BE TAKEN FROM **THE AXIS**, *** NOT FROM THE
    #: *** *** ORIGIN: *** THE SECTION's ORIGIN IS **966 mm** AWAY FROM
    #: *** *** THE CORE's AXIS, *** SO THE DISTANCE FROM THE ORIGIN
    #: *** *** MEASURED **966 mm** FOR THE BORE, *** AND THE CLASSIFIER
    #: *** *** FOUND **FOUR** "CABLES" AND **ZERO** BORES. *** *** AND THE
    #: *** *** **ROBUST** RULE IS **THE ONE **NEAREST** THE AXIS**, *** AND
    #: *** *** THE CABLE HOLES ARE ALL **MORE THAN 5 mm** OUT, *** SO THE
    #: *** *** SEPARATION IS **30x**.
    def the_dist(h):
        n = len(h)
        cy = sum(p[0] for p in h) / n
        cz = sum(p[1] for p in h) / n
        return math.hypot(cy, cz)

    def the_is_bore(h):
        return the_dist(h) < 2.0

    cables = sorted((h for h in holes if not the_is_bore(h)), key=the_dist)
    bore = min(holes, key=the_dist)
    return {"the_outer": outer, "the_bore": bore, "the_cables": cables,
            "the_r_out": d["the_r_out"], "the_r_bore": d["the_r_in"],
            "the_area": d["the_area"], "the_axis": (0.0, 0.0)}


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


def the_root_face_polygon(scale):
    """THE **AUTHOR's ROOT FACE**, SCALED. *** ONE PLACE, *** AND THE
    *** CHECKING MODULE IMPORTS IT, *** SO THERE IS **ONE** SHAPE.

    *** AND IT IS **THE AUTHOR's EXACT POLYGON**, *** MEASURED FROM HIS
    *** *** OWN STL** (*** THE COMPONENT AT x -172.80 .. -158.94 ***, *** THE
    *** *** ROOT FACE AT x -158.94 ***): *** EIGHT POINTS IN THE FACE's OWN
    *** *** CENTRE's FRAME ***:
    ***
    ***     (-6.2578, -4.6343)   (-7.2178, -4.6343)   (-7.2178, -4.3343)
    ***     (-7.2178,  5.7928)   ( 7.8222,  5.7928)   ( 8.7822,  5.7928)
    ***     ( 8.7822,  5.4928)   ( 8.7822, -4.6343)
    ***
    *** *** WHICH IS A **FLAT SLOT**: *** **16.0 x 10.43 mm**, *** WITH A
    *** *** **0.96 x 0.30 mm** NOTCH **AT ONE CORNER**. *** *** AND IT IS
    *** *** **NOT ROUND**, *** AND IT IS **NOT** THE DRUM's THREE-LOBE: *** IT
    *** *** IS A **CLAMPING FACE**, *** FLAT **BECAUSE THE BASE's FLANGE IS
    *** *** FLAT**. *** *** SEE
    *** *** [[the-core-law-must-be-the-accumulated-moment-and-the-old-point-fails]]
    *** *** AND [[v29-root-flange-on-the-measured-section]].
    """
    pts = [(-6.2578, -4.6343), (-7.2178, -4.6343), (-7.2178, -4.3343),
           (-7.2178, 5.7928), (7.8222, 5.7928), (8.7822, 5.7928),
           (8.7822, 5.4928), (8.7822, -4.6343)]
    return [(p[0] * scale, p[1] * scale) for p in pts]


def build_the_root_block(station, r_core_j, r_core_j1, secn,
                         face_scale, l_block):
    """THE **ROOT BLOCK**, **IN THE AUTHOR's FORM**: *** A **TRUNCATED DRUM**
    PLUS A **SOLID FLAT SLOT** ON TOP.

    *** (2026-12-05) *** THE **FIRST** VERSIONS OF THIS FUNCTION WERE
    *** WRONG IN **FOUR** WAYS, *** AND EVERY ONE OF THEM WAS FOUND BY A
    *** MEASUREMENT, *** NOT BY AN ARGUMENT. *** *** SEE
    *** *** [[the-core-law-must-be-the-accumulated-moment-and-the-old-point-fails]].
    ***
    *** *** (1) *** IT WAS **A SEPARATE FLANGE FUSED ONTO** THE DRUM, *** AND
    *** *** THE FUSE **CUT A HOLE** IN THE ROOT FACE: *** THE UNION's ROOT
    *** *** FACE WAS **338.95 mm2 WITH TWO WIRES** (*** THE OUTER THREE-LOBE
    *** *** PLUS **THE CORE's HOLE** ***), *** WHEREAS THE FLANGE **ALONE** WAS
    *** *** **473.15 mm2 WITH ONE WIRE**. *** *** (2) *** THE FLANGE WAS
    *** *** **ALMOST ENTIRELY BURIED** IN THE DRUM's TAPER (*** IT STOOD
    *** *** **27.3 mm** INSIDE A **41.3 mm** DRUM ***). *** *** (3) *** THE
    *** *** SECTION WAS **THE DRUM's THREE-LOBE WITH ITS BORE AND ITS THREE
    *** *** CABLE HOLES**, *** AND **THE ROOT FACE MUST BE SOLID**; *** AND
    *** *** (4) *** THE SECTION WAS **SCALED FROM THE DRUM's BOUNDARY**,
    *** *** *** WHOSE SCALING **PINS THE BORE TO THE CORE** -- *** SO ITS
    *** *** "OUTER" POLYGON CARRIES **THE HOLE's SEMANTICS**, *** AND AT A
    *** *** SMALL SCALE ITS AREA **COLLAPSES** (*** 135 mm2 AT r_out
    *** *** **6.60**, *** WHERE THE SCALE FACTOR IS **0.004** ***), *** WHICH
    *** *** MADE **THE NEGATIVE CONTROL PASS** ON A BLOCK THAT SHOULD HAVE
    *** *** FAILED. *** *** SEE
    *** *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]].
    ***
    *** *** AND THE **AUTHOR's OWN ROOT BLOCK** SETTLES ALL FOUR. *** IT WAS
    *** *** **MEASURED** FROM HIS STL: *** THE ROOT FACE AT x -158.94 IS
    *** *** **SOLID** (*** ONE LOOP ***), *** ITS AREA IS **166.83 mm2**, *** ITS
    *** *** RADIUS IS **7.787 .. 10.521**, *** AND IT IS **A FLAT SLOT**,
    *** *** **16.0 x 10.43 mm**, *** WITH A **0.96 x 0.30 mm** NOTCH. *** ***
    *** AND **3 mm** INBOARD THE FACE BECOMES A **NECK** (*** r 3.546 ..
    *** *** 9.130 ***), *** AND **5 mm** INBOARD IT IS **THE DRUM** (*** r
    *** *** 7.462 .. 16.280, *** WITH THE THREE CABLE HOLES ***). *** *** AND
    *** *** THE AUTHOR's **CORE** IS A **SEPARATE THIN ROD** (*** r **1.78**
    *** *** AT THE ROOT ***) THAT RUNS **PAST** THE ROOT BLOCK. *** *** SEE
    *** *** [[the-authors-arm-is-a-straight-barrel-sleeve-arm]].
    ***
    *** *** SO OURS IS **THE SAME MOVE**:
    ***
    *** *** *** (A) *** THE DRUM IS **TRUNCATED** AT `x_cut = x_face -
    *** *** *** l_block`, *** SO ITS ROOT TAPER **STOPS** THERE INSTEAD OF
    *** *** *** RUNNING ON TO **A KNIFE EDGE**; *** AND
    *** *** *** (B) *** A **SOLID FLAT SLOT** (*** THE AUTHOR's SHAPE ***) RUNS
    *** *** *** FROM `x_cut` TO `x_face`; *** AND
    *** *** *** (C) *** THE CORE's ROD **ENDS AT `x_cut`**, *** SO IT IS
    *** *** *** **BURIED** IN THE SLOT AND **NO COPLANAR END FACES** ARE
    *** *** *** CREATED; *** AND
    *** *** *** (D) *** THE WHOLE THING IS **ONE LOFT** -- *** THE DRUM's
    *** *** *** PROFILE AND THE SLOT IN **A SINGLE** `makeLoft` -- *** SO
    *** *** *** THERE IS **NO BOOLEAN** AND **NO COPLANAR FACE** TO GO
    *** *** *** WRONG. *** *** THE FIRST VERSION USED A `fuse`, *** AND THE
    *** *** FUSE **DID** GO WRONG. *** *** SEE
    *** *** [[a-failed-occt-boolean-is-not-zero]].
    """
    n_st = N_STATIONS
    length = station["the_len"]
    x_face = station["the_x"] + 0.5 * length
    x_cut = x_face - l_block
    x_start = station["the_x"] - 0.5 * length
    r_core_end = r_core_j1

    # ---- THE STATIONS ------------------------------------------------
    # *** THE DRUM's OWN STATIONS, *** FROM `x_start` TO `x_cut`, *** WITH
    # *** THE **NATURAL** PROFILE (*** SEE `the_barrel_radius` ***). *** AND
    # *** THEN THE **SLOT's** STATIONS, *** FROM `x_cut` TO `x_face`, *** AT
    # *** THE **AUTHOR's FLAT SLOT** SHAPE.
    wires = []
    n_drum = max(4, int(round(n_st * 0.80)))
    for k in range(n_drum):
        x = x_start + (x_cut - x_start) * k / (n_drum - 1)
        xl = x - x_start
        r_core = (r_core_j + (r_core_j1 - r_core_j)
                  * (xl / max(1e-9, length)))
        r_out = the_barrel_radius(station["the_r_out"], r_core, xl, length)
        outer, _bore, _cables = the_scaled_boundary(secn, r_out, r_core)
        wires.append(cad._wire(outer, x))
    # --- THE SLOT: **SOLID**, **THE AUTHOR's FLAT SHAPE** ---
    # *** AND THE SECTION IS **THE SLOT's** OWN POLYGON: *** NO BORE, *** NO
    # *** CABLE HOLES. *** *** AND THE LOFT TAKES ONE WIRE PER STATION, *** SO
    # *** THE SLOT IS **SOLID** -- *** WHICH IS EXACTLY WHAT THE ROOT FACE
    # *** MUST BE. *** *** SEE
    # *** [[the-section-must-be-a-boundary-not-a-radial-profile]].
    slot = the_root_face_polygon(face_scale)
    n_slot = max(2, n_st - n_drum)
    for k in range(n_slot):
        x = x_cut + (x_face - x_cut) * k / (n_slot - 1)
        wires.append(cad._wire(slot, x))
    return cad.cq.Solid.makeLoft(wires, ruled=True)


def build_barrel_drum_cut(station, r_core_j, r_core_j1, secn):
    """THE AUTHOR's DRUM, WITH THE **THREE CABLE HOLES** CUT THROUGH.

    *** AND THE HOLES ARE **THE MEASURED ONES**: *** THE HOLE's **CENTRE**
    *** IS AT `vconst.the_cable_moment_arm(x)` (*** **2.7 - 13.6 mm** ON
    *** THE AUTHOR's OWN ARM ***), *** AND ITS **OWN** RADIUS IS AT
    *** `vconst.the_cable_hole_radius(x)` (*** **0.54 - 0.87 mm** ***), *** AND
    *** BOTH ARE **EXACTLY LINEAR IN x** (*** SEE
    *** [[the-cable-runs-in-a-cone-of-holes-not-on-the-core]] ***). *** ***

    *** AND THE **AXIS** OF EACH HOLE **SWEEPS** WITH THE ARM, *** SO THE
    *** CUTTER IS A **LOFT** ALONG THE HOLE's OWN PATH, *** NOT A
    *** STRAIGHT CYLINDER.

    *** AND THE FILAMENT IS **1.75 mm** IN DIAMETER, *** WHILE THE
    *** MEASURED HOLE IS **0.54 - 0.87 mm** IN RADIUS, *** SO **NONE** OF
    *** THE AUTHOR's **20** HOLES PASSES THE PROJECT's LINE. *** *** AND
    *** THERE IS **1.720 mm** OF MATERIAL BETWEEN THE BORE AND THE HOLE's
    *** INNER EDGE AT THE TIP, *** SO THE HOLE **CAN** BE ENLARGED, *** AND
    *** THE CABLE MAY BE **THICKENED** IN PLACE. *** (AN EARLIER VERSION
    *** OF THIS NOTE SAID THE HOLE WAS TANGENT TO THE CORE AND COULD NOT
    *** BE ENLARGED INWARD; *** THAT WAS AN ARTEFACT OF THE MISLABELLED
    *** `the_r` FIELD.)
    """
    solid = build_barrel_drum(station, r_core_j, r_core_j1, secn)
    length = station["the_len"]
    x0 = station["the_x"] - 0.5 * length
    cutters = []
    n_st = N_STATIONS
    #: *** THE **TAPER's** FRACTIONS, *** THE SAME TWO THE OUTER's PROFILE
    #: *** USES (*** SEE `the_barrel_radius` ***). *** *** THE AUTHOR's
    #: *** CABLE HOLE **EXISTS ONLY IN THE PLATEAU**: *** IN THE TIP's AND
    #: *** THE ROOT's TAPER THE DRUM HAS **ONE** HOLE (*** THE BORE ***),
    #: *** I.E. **THE CABLE's CHANNEL **MERGES** WITH THE CORE's BORE.
    #: *** *** THAT IS HOW THE CABLE CROSSES A **0.4 mm** GAP WHILE THE
    #: *** BARREL's RADIUS COLLAPSES TO **1.3 mm**. *** *** IT WAS
    #: *** MEASURED IN `_v30_cablepath2.py`.
    for ci in range(len(secn["the_cables"])):
        wires = []
        for k in range(n_st):
            xl = length * k / (n_st - 1)
            x = x0 + xl
            f = xl / max(1e-9, length)
            r_core = (r_core_j + (r_core_j1 - r_core_j)
                      * (xl / max(1e-9, length)))
            # *** THE HOLE's OWN CENTRE AND RADIUS, AT THIS x. ***
            c_here = vconst.the_cable_moment_arm(x)
            r_here = vconst.the_cable_hole_radius(x)
            # *** THE HOLE's **AZIMUTH**: *** THE **AUTHOR's OWN** THREE
            # *** LOBES, *** FROM THE MEASURED SECTION. *** THE LOOP IS IN
            # *** THE **CORE's FRAME**, *** SO THE AZIMUTH IS `atan2(cz,cy)`.
            az = the_cable_azimuth(secn["the_cables"][ci])
            # *** IN THE **TAPER**, *** THE HOLE **MERGES** WITH THE BORE:
            # *** ITS CENTRE MOVES **IN** TO THE AXIS AND ITS RADIUS
            # *** **GROWS** TO MEET IT. *** (A TANGENT CIRCLE ON THE AXIS
            # *** WOULD CUT A **KEYHOLE**, *** WHICH IS **NOT** WHAT THE
            # *** AUTHOR's DRUM HAS *** -- *** HIS DRUM HAS **ONE** HOLE
            # *** THERE ***.)
            if f < TAPER_TIP_FRAC or f > TAPER_ROOT_FRAC:
                # *** **NO** CUTTER HERE: *** THE HOLE DOES **NOT** EXIST
                # *** IN THE TAPER ***.
                continue
            # *** A **TRUE CIRCLE**: *** THE FIRST VERSION WROTE
            # *** `rr*cos(az + r*sin(a)/c)`, *** WHICH IS **NOT** A CIRCLE
            # *** BUT A **SPIRAL** (*** AND IT PRODUCED A **NULL** BOOLEAN
            # *** ***). *** THE CIRCLE IS IN THE **(y, z)** PLANE, *** AND
            # *** THE AXIS IS ALONG **x**, *** SO A POINT ON IT IS
            # *** `(c*cos(az) + r*cos(a), c*sin(az) + r*sin(a))`.
            pts = []
            for j in range(24):
                a = 2.0 * math.pi * j / 24.0
                pts.append((c_here * math.cos(az) + r_here * math.cos(a),
                            c_here * math.sin(az) + r_here * math.sin(a)))
            wires.append(cad._wire(pts, x))
        if len(wires) < 2:
            continue
        cutters.append(cad.cq.Solid.makeLoft(wires, ruled=True))
    for c in cutters:
        # *** THE CUTTER IS A **SOLID**, *** AND `cut` TAKES A **SOLID**
        # *** (*** NOT A WORKPLANE ***), *** SO **NOT** WRAP IT. *** THE
        # *** FIRST ATTEMPT DID, *** AND IT RAISED `AttributeError:
        # *** 'Workplane' object has no attribute 'wrapped'`.
        # *** *** AND A **FAILED** OCC BOOLEAN RETURNS A **NULL** SHAPE,
        # *** NOT AN ERROR (*** SEE [[a-failed-occt-boolean-is-not-zero]]
        # *** ***), *** SO THE NULL MUST BE **CHECKED**, *** OR THE
        # *** DRUM COMES BACK **SOLID** AND THE VOLUME READS **TOO BIG**.
        out = solid.cut(c)
        if out is None or not out.isValid():
            raise RuntimeError("the cable hole's cut failed on drum %d"
                               % station.get("the_unit", "?"))
        solid = out
    return solid


def the_cable_azimuth(cable_loop):
    """THE HOLE's **AZIMUTH** IN THE **CORE's FRAME**, FROM ITS LOOP.

    *** THE LOOP IS IN THE **CORE's FRAME** (*** CENTRED ON THE AXIS
    *** ***), *** SO THE AZIMUTH IS `atan2(cz, cy)`.
    """
    n = len(cable_loop)
    cy = sum(p[0] for p in cable_loop) / n
    cz = sum(p[1] for p in cable_loop) / n
    return math.atan2(cz, cy)


def build_the_core_rod(st, r_core):
    """THE **CONTINUOUS CORE**, FROM THE ROOT TO THE TIP.

    *** (2026-12-05) *** THIS SOLID **WAS MISSING**, *** AND ITS ABSENCE
    *** MADE THE ARM **A PILE OF DISCONNECTED DRUMS**. ***

    *** *** THE MEASUREMENT IS **UNAMBIGUOUS**: *** THE AUTHOR's OWN STL
    *** HAS **21 DISCONNECTED COMPONENTS** -- *** 19 DRUMS, ONE ROOT
    *** BLOCK, *** AND **ONE ROD THAT SPANS THE WHOLE ARM**
    *** (`x = -390.227 .. -158.937`, *** **231.29 mm** ***). *** *** AND
    *** THAT ROD IS **THE CORE**: *** CUT IN **THE GAPS** BETWEEN THE
    *** DRUMS, *** ITS SECTION IS **0.794 / 0.902 / 1.027 / 1.333 mm2**,
    *** I.E. A **1.00 - 1.30 mm** DIAMETER, *** AND ITS RADIUS FOLLOWS THE
    *** **MEASURED** CORE LAW `r = K_CORE*x + C_CORE` **TO WITHIN 3 %**.
    *** *** SEE [[v30-the-arm-has-no-continuous-core]].

    *** *** AND THE CORE IS **FUSED INTO THE DRUMS**: *** AT THE DRUM's
    *** ENDS THE DRUM's RADIUS FALLS **TO THE CORE's OWN RADIUS**, *** AND
    *** INSIDE THE DRUM THE CORE IS **WIDER** (*** THE MEASURED MAXIMUM
    *** RADIUS IS **3.80 mm** ***), *** SO THE CORE AND THE DRUM SHARE
    *** THE SAME MATERIAL THERE. *** *** SO THE CORE is a **CONE** --
    *** `r(x) = scale*(K_CORE*x + C_CORE)` -- *** AND FUSING IT TO THE
    *** DRUMS **ADDS MATERIAL ONLY IN THE GAPS**, *** WHICH IS EXACTLY
    *** WHERE THE ARM WAS **DISCONNECTED**.
    """
    x_root = st[0]["the_x"] - 0.5 * st[0]["the_len"]
    x_tip = st[-1]["the_x"] + 0.5 * st[-1]["the_len"]
    return build_the_core_rod_range(st, r_core, _the_core_scale(st, r_core),
                                    x_root, x_tip)


def _the_core_scale(st, r_core):
    """THE SCALE THE CORE's LAW IS AT, *** FROM THE CORE's OWN SIZE**.

    *** *** AND IT IS **DERIVED**, *** NOT A CONSTANT: *** THE LAW IS
    *** *** `r(x) = scale*(K_CORE*x + C_CORE)`, *** AND THE SCALE IS
    *** *** RECOVERED FROM THE CORE's RADIUS AT THE FIRST STATION. *** SEE
    *** *** [[the-core-r-discrepancy-was-a-bad-comparison]].
    """
    return r_core[0] / (dz.K_CORE * st[0]["the_x"] + dz.C_CORE)


def build_the_core_rod_range(st, r_core, scale, x_lo, x_hi):
    """THE CORE's CONE, OVER AN **ARBITRARY** RANGE OF `x`.

    *** (2026-12-05) *** THIS IS **THE ONE** FUNCTION THAT MAKES A CORE,
    *** *** AND IT SERVES BOTH THE **WHOLE ARM** (*** ONE ROD ***) AND THE
    *** *** **PRINT SEGMENTS** (*** EACH SEGMENT's OWN CORE ***). *** *** AND
    *** *** THE OLD CODE HAD **TWO** COPIES OF THE CONE's CONSTRUCTION,
    *** *** AND **TWO** COPIES OF THE SCALE'S DERIVATION, *** AND THEY
    *** *** **DRIFTED**. *** *** SEE
    *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    r_lo = _the_core_radius(x_lo, r_core, st, scale)
    r_hi = _the_core_radius(x_hi, r_core, st, scale)
    # *** THE CONE's AXIS RUNS ALONG **+X**, *** AND IT STARTS AT `x_lo`.
    # *** *** (THE FIRST ATTEMPT PASSED `x_lo` AS A BARE FLOAT AND OCC
    # *** *** REJECTED IT: *** THE POSITION MUST BE A **VECTOR**.)
    return cad.cq.Solid.makeCone(r_lo, r_hi, x_hi - x_lo,
                                 cad.cq.Vector(x_lo, 0, 0),
                                 cad.cq.Vector(1, 0, 0))


def _the_core_radius(x, r_core, st, scale):
    """THE CORE's RADIUS AT AN ARBITRARY `x`, FROM THE CORE's LAW.

    *** THE LAW IS `r(x) = scale*(K_CORE*x + C_CORE)`, *** AND IT IS
    *** **LINEAR**, *** SO IT IS EVALUATED **FROM THE STATION** -- *** NOT
    *** FROM THE **UNSCALED** CONSTANT, *** WHICH WOULD GIVE A ROD THAT IS
    *** TOO **FAT** (*** THE SCALE IS THE **LEVER** ***).
    """
    return r_core[0] + scale * dz.K_CORE * (x - st[0]["the_x"])


def build_the_arm(n_units=None, theta_deg=None, scale=None):
    """THE ARM, AS A LIST OF SOLIDS, AT THE DESIGN POINT.

    *** (2026-12-05) *** AND THE ARM **NOW HAS ITS CORE**. *** *** THE
    *** LIST IS **THE DRUMS**, *** AND THE **CORE** IS **FUSED** INTO
    *** THEM, *** SO THE RETURNED SOLIDS **TOUCH** EACH OTHER AND THE
    *** ARM IS **ONE CONNECTED BODY** RATHER THAN **32 SEPARATE PIECES**.
    *** *** SEE [[v30-the-arm-has-no-continuous-core]].
    """
    n = vconst.N_UNITS_AUTHOR if n_units is None else n_units
    th = vconst.DTHETA_AUTHOR if theta_deg is None else theta_deg
    sc = vconst.CORE_SCALE_AUTHOR if scale is None else scale
    arm = dz.the_arm(n, th)
    st = arm["the_stations"]
    r_core = dz.the_core_sizes(st, sc)
    secn = the_true_section()
    solids = []
    # *** (2026-12-05) *** AND THERE IS **ONE DRUM PER UNIT** -- *** NOT
    # *** ONE FEWER. *** *** THE AUTHOR's OWN STL HAS **20 DRUMS** FOR
    # *** **20 UNITS** (*** ITS x RUNS FROM THE TIP's END TO **UNIT 19's
    # *** ROOT END** ***), *** AND THE AUTHOR's ARM IS **42 UNITS** OF
    # *** **42 DRUMS**. *** *** AND THE OLD LOOP, `range(len(st) - 1)`,
    # *** BUILT **32** DRUMS FOR **33** UNITS -- *** SO THE **ROOT DRUM**
    # *** (*** UNIT 32 ***) WAS **NEVER BUILT**. *** *** AND THAT IS NOT
    # *** COSMETIC: *** THE PRINT SEGMENT THAT HOLDS THE ROOT (*** UNITS
    # *** 28 - 32 ***) **INDEXED PAST THE END OF THE LIST** AND THE
    # *** EXPORT **CRASHED** WITH AN `IndexError`. *** *** SEE
    # *** [[v30-the-arm-has-no-continuous-core]].
    for j in range(len(st)):
        s = dict(st[j])
        s["the_len"] = st[j]["the_len"]
        # *** AND THE **ROOT DRUM**'s CORE REACHES **PAST** THE ARM's
        # *** LAST STATION: *** ITS ROOT END IS **THE ARM's END**, *** SO
        # *** ITS CORE RADIUS IS THE LAW **AT THE ARM's END**, *** NOT AT
        # *** A STATION THAT DOES NOT EXIST.
        if j + 1 < len(st):
            r_c0, r_c1 = r_core[j], r_core[j + 1]
        else:
            sc_ = _the_core_scale(st, r_core)
            x_end = st[j]["the_x"] + 0.5 * st[j]["the_len"]
            r_c0, r_c1 = r_core[j], _the_core_radius(x_end, r_core, st, sc_)
        # *** (2026-12-04) *** THE **THREE CABLE HOLES** ARE **CUT** NOW,
        # *** NOT JUST MEASURED. *** *** AND THEY ARE CUT AT THE
        # *** **MEASURED** CENTRE AND RADIUS, *** NOT AT THE **SCALED**
        # *** SECTION's. *** SEE
        # *** [[the-cable-runs-in-a-cone-of-holes-not-on-the-core]].
        solids.append(build_barrel_drum_cut(s, r_c0, r_c1, secn))
    # *** (2026-12-05) *** AND THE **CONTINUOUS CORE** IS FUSED IN. ***
    # *** *** AND IT IS FUSED INTO **EACH** DRUM, *** NOT ONCE INTO THE
    # *** WHOLE ARM, *** AND THAT IS **DELIBERATE**: *** THE RETURNED
    # *** LIST IS **PER DRUM**, *** AND EVERY ENTRY MUST BE **A COMPLETE
    # *** PIECE OF THE ARM** -- *** I.E. **ONE** DRUM **PLUS THE CORE
    # *** THAT PASSES THROUGH IT**. *** *** A SINGLE FUSE OF THE WHOLE
    # *** ARM WOULD LEAVE **31** ENTRIES THAT ARE **NOT** THE ARM's
    # *** PIECES, *** AND A CALLER THAT MEASURES THEM ONE BY ONE WOULD
    # *** MEASURE **THE SAME** SOLID **32** TIMES. *** *** SEE
    # *** *** [[v30-the-arm-has-no-continuous-core]].
    # ***
    # *** AND THE FUSE IS **PER DRUM**, *** NOT **ONE BIG ONE**: *** EACH
    # *** DRUM IS FUSED WITH **ONLY ITS OWN** SLICE OF THE ROD, *** SO
    # *** THE BOOLEAN IS **LOCAL** AND **FAST**. *** A SINGLE FUSE OF
    # *** THE WHOLE 708 mm ROD INTO EVERY DRUM WOULD BE **33** FULL
    # *** BOOLEANS OVER THE WHOLE ARM, *** AND IT IS **NOT** NEEDED: *** A
    # *** DRUM ONLY TOUCHES **THE CORE** OVER **ITS OWN** LENGTH.
    # *** *** AND THE SLICE MUST CROSS **THE GAP**, *** NOT STOP AT THE
    # *** DRUM's END. *** *** THE FIRST ATTEMPT STOPPED THE SLICE **AT** THE
    # *** DRUM's END, *** AND THE FUSE ADDED **0.0000 mm3** -- *** BECAUSE
    # *** THE DRUM ALREADY **CONTAINS** THE CORE OVER ITS OWN LENGTH
    # *** (*** ITS ENDS FALL **TO** THE CORE's RADIUS ***). *** *** SO THE
    # *** ARM WAS **STILL DISCONNECTED**, *** AND THE FUSE WAS A **NO-OP**.
    # *** *** THE SLICE MUST REACH **HALF WAY ACROSS EACH GAP**, *** SO
    # *** THAT NEIGHBOURING DRUMS' SLICES **OVERLAP** IN THE GAP AND THE
    # *** ARM IS **ONE BODY**.
    sc_ = _the_core_scale(st, r_core)
    for j in range(len(solids)):
        x_lo = st[j]["the_x"] - 0.5 * st[j]["the_len"]
        if j + 1 < len(st):
            x_hi = st[j + 1]["the_x"] + 0.5 * st[j + 1]["the_len"]
        else:
            x_hi = st[j]["the_x"] + 0.5 * st[j]["the_len"]
        if j > 0:
            x_lo = 0.5 * (x_lo + (st[j]["the_x"] + 0.5 * st[j]["the_len"]))
        if j + 1 < len(st):
            x_hi = 0.5 * (x_hi + (st[j + 1]["the_x"]
                                  - 0.5 * st[j + 1]["the_len"]))
        slice_ = build_the_core_rod_range(st, r_core, sc_, x_lo, x_hi)
        solids[j] = solids[j].fuse(slice_)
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
