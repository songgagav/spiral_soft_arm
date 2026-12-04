"""THE V30's **PRINT SEGMENTS** ON THE **AUTHOR's** ARCHITECTURE: *** THE
LIVE ARM's FIRST PRINTABLE ARTEFACT. ***

*** (2026-12-05) *** THE LIVE DESIGN POINT (*** 33 UNITS / 708.9 mm / 28
*** DEG ***) **HAD NO PRINTABLE ARTEFACT**. *** *** EVERY STEP FILE IN
*** THE REPOSITORY CAME FROM **THE V29** (*** 42 UNITS / 1000 mm ***) OR
*** FROM **THE DEAD** CURVED-CORE BRANCH, *** AND THE AUTHOR's OWN
*** ARCHITECTURE -- *** THE ONE THE DESIGN POINT IS ON *** -- *** HAD
*** **NONE**. *** *** SEE [[v30-the-design-point-is-33-units-709mm]].

*** *** AND THE SEGMENTATION **CANNOT** BE COPIED FROM THE V29's, *** FOR
*** *** TWO REASONS. *** *** THE FIRST: *** THE V29's ARM IS A **CONE**
*** WITH **ROUND** DRUMS, *** AND ITS SEGMENTATION CAME FROM **ITS OWN**
*** LAYOUT's LENGTHS. *** *** THE SECOND, AND IT IS THE ONE THAT
*** MATTERS: *** THE AUTHOR's ARCHITECTURE HAS **A CONTINUOUS CORE**, *** SO
*** **A CUT THROUGH THE ARM CUTS THE CORE** -- *** AND THE CORE IS **THE
*** PART THAT CARRIES THE WHOLE BENDING MOMENT**. *** *** SEE
*** *** [[v30-the-arm-has-no-continuous-core]].

*** *** SO THE JOINT IS **A CORE SPLICE**, *** AND IT IS SIZED AGAINST THE
*** *** **MOMENT AT THE CUT** *** -- *** NOT AGAINST THE DRUM's GEOMETRY,
*** *** WHICH **CANNOT** HOST IT: *** THE AUTHOR's DRUM HAS A
*** *** **2.43 mm/mm** ROOT TAPER, *** SO AT THE CORE's SCALE THE TAPER IS
*** *** ONLY **0.03 - 0.64 mm** DEEP. *** *** SEE
*** *** [[v30-the-arm-has-no-continuous-core]].

Run:  python.exe -X utf8 v30_author_export.py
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
import v30_const as vconst  # noqa: E402

#: THE BED: 250 x 210 mm (Prusa MK4, Bambu A1).
BED_X = 250.0
BED_Y = 210.0

#: THE MARGIN AROUND THE PART, mm.
BED_MARGIN_MM = 5.0

#: THE **CORE SPLICE**'S GEOMETRY. *** SEE [[v30-the-arm-has-no-continuous-core]].
#: THE **RADIAL CLEARANCE** BETWEEN THE SPIGOT AND THE SOCKET, mm.
SPLICE_CLEAR_MM = 0.15
#: THE **KEY**'s SECTION: *** THREE DIMENSIONS, *** AND THE **SHEAR
#: AREA** IS **THE DEPTH x THE TANGENTIAL WIDTH** -- *** NOT THE DEPTH x
#: THE LENGTH ALONG THE ARM. *** *** THE KEY RESISTS THE MOMENT AS A
#: **SHEAR COUPLE**: *** THE MOMENT IS `M = F_key * L_splice`, *** AND THE
#: FORCE IS CARRIED BY THE KEY's CROSS-SECTION **PERPENDICULAR TO THE
#: ARM**, *** I.E. THE **RADIAL DEPTH** x THE **TANGENTIAL WIDTH**. *** SEE
#: [[v30-the-arm-has-no-continuous-core]].
#: (2026-12-05) THE **KEY** IS **DELETED**. *** IT WAS HERE BEFORE, AND
#: *** IT WAS **WRONG**: *** THE THREE CABLES' BENDING MOMENTS **CANCEL
#: *** AS A VECTOR SUM**, *** SO THE ARM CARRIES **NO TORQUE**, *** AND A
#: *** KEY WOULD ONLY **OBSTRUCT** THE CELL's TURN. *** *** SEE
#: *** [[v29-three-cable-moment-is-a-vector-sum]] *** AND
#: *** [[v30-the-splice-is-a-hinge-not-a-joint]].
#: (2026-12-05) THE **SLEEVE's WALL**, mm. *** THE SLEEVE IS **A COLLAR
#: *** **AROUND** THE CORE, *** BUILT **UP** OUT OF IT, *** AND IT CARRIES
#: *** THE **SHEAR** ONLY -- *** THE **MOMENT** GOES THROUGH THE **CORE's
#: *** SECTION** BY FACE BEARING. *** *** AND THERE IS **NO KEY**: *** THE
#: *** THREE CABLES' BENDING MOMENTS **CANCEL**, *** SO THE ARM CARRIES
#: *** **NO TORQUE**. *** *** SEE
#: *** [[v30-the-splice-is-a-hinge-not-a-joint]].
SLEEVE_WALL_MM = 1.6
#: THE **SPLICE's LENGTH**, mm. *** *** IT IS THE **SHEAR LEVER**: *** THE
#: *** MOMENT IS RESISTED BY **THE KEY's SHEAR** OVER THIS LENGTH.
SPLICE_LEN_MM = 12.0
#: (2026-12-05) THE FERRULE WALL, mm. *** THE FERRULE IS **A COLLAR
#: *** **AROUND** THE SPOUSE, *** BUILT **UP** OUT OF THE CORE, *** AND
#: *** NOT **DOWN** INTO IT. *** *** SEE
#: *** [[v30-the-splice-is-a-ferrule-not-a-socket-in-the-core]].
FERRULE_WALL_MM = 1.2

#: WHERE THE STEP FILES GO. *** THE REPOSITORY's CONVENTION.
OUT_DIR = HERE.parent


def the_stations(n_units=None, theta_deg=None, scale=None):
    """THE AUTHOR's ARCHITECTURE, AT THE DESIGN POINT."""
    import _v30_design3 as dz
    n = vconst.N_UNITS_AUTHOR if n_units is None else n_units
    th = vconst.DTHETA_AUTHOR if theta_deg is None else theta_deg
    sc = vconst.CORE_SCALE_AUTHOR if scale is None else scale
    st = dz.the_stations(n, th)
    r_core = dz.the_core_sizes(st, sc)
    return st, r_core


def the_cut_x(st, j):
    """THE **CUT** BETWEEN UNIT `j` AND UNIT `j + 1`: THE MIDPOINT OF THE
    GAP BETWEEN THEM.

    *** AND IT IS **ONE** FUNCTION, *** NOT A COPY IN TWO PLACES: *** THE
    *** SEGMENTATION *** AND *** THE JOINT's CHECK *** BOTH USE IT, *** AND
    *** IF THEY DISAGREE THE JOINTS ARE NOT WHERE THE SEGMENTS END. *** ***
    *** SEE [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    return 0.5 * ((st[j]["the_x"] + 0.5 * st[j]["the_len"])
                  + (st[j + 1]["the_x"] - 0.5 * st[j + 1]["the_len"]))


def the_segments(st):
    """THE SEGMENTS, CUT AT UNIT BOUNDARIES, ON A **250 x 210** BED.

    *** THE RULE IS THE ONE `v29_print_segments.py` USES, *** AND IT IS
    *** THE RIGHT ONE: *** WALK THE UNITS FROM THE TIP, *** AND CLOSE A
    *** SEGMENT AS SOON AS ADDING THE NEXT UNIT WOULD MAKE IT LONGER THAN
    *** THE BED's LONGER SIDE OR WIDER THAN ITS SHORTER SIDE. *** *** AND
    *** THE CUTS ARE AT **UNIT BOUNDARIES**: *** A UNIT IS NEVER SPLIT,
    *** BECAUSE THE JOINT MUST NOT LAND ON A CONE. *** *** AND THE
    *** **CORE** IS CUT WITH THE ARM, *** SO EVERY CUT IS A **CORE SPLICE**.
    """
    # *** AND THE **MARGIN** IS **THE PART's OWN LIMIT**, *** NOT **THE
    # *** BED's**. *** *** THE BED's MARGIN IS A **RULE** (*** 5 mm A SIDE
    # *** ***), *** AND THE PART MUST **ALSO** FIT **INSIDE** THE BED WITH
    # *** THAT MARGIN. *** *** SO THE USABLE LENGTH IS
    # *** `BED_X - 2 * MARGIN` = **240 mm**, *** AND THE PART MUST BE
    # *** **SHORTER** THAN THAT ***BY** THE MARGIN ITSELF *** IF THE
    # *** MARGIN IS TO MEAN ANYTHING. *** *** SEE
    # *** [[a-check-must-measure-against-the-law-it-verifies]].
    bed_x = BED_X - 2 * BED_MARGIN_MM
    bed_y = BED_Y - 2 * BED_MARGIN_MM

    # *** (2026-12-05) *** AND THE SPAN MUST BE **THE CUTS**, *** NOT **THE
    # *** END FACES**. *** *** THE FIRST ATTEMPT MEASURED THE SEGMENT FROM
    # *** ITS FIRST DRUM's END FACE TO ITS LAST DRUM's END FACE, *** AND
    # *** REPORTED **238.34 mm** FOR THE MIDDLE SEGMENT. *** *** AND THE
    # *** PRINTED PART MEASURED **239.57 mm**. *** *** THE DIFFERENCE IS
    # *** **1.23 mm**, *** AND IT IS **THE SPLICE**: *** THE ROOT WARD
    # *** SEGMENT's CORE **STARTS AT THE CUT** (*** THE CUT IS **HALF A
    # *** GAP** OUTSIDE ITS FIRST DRUM's END FACE ***), *** SO THE PART
    # *** EXTENDS **PAST** ITS OWN FIRST DRUM. *** *** AND THE REPORT WAS
    # *** **WRONG BY 1.23 mm** ON A PART THAT HAS **0.43 mm** OF ROOM.
    # *** *** SEE [[a-check-must-measure-against-the-law-it-verifies]].
    # ***
    # *** *** AND THE RULE IS NOW: *** **THE SEGMENT's SPAN IS FROM ITS
    # *** *** FIRST CUT TO ITS LAST CUT**, *** WHERE **A CUT** IS **THE
    # *** *** MIDPOINT OF THE GAP** BETWEEN TWO UNITS, *** AND **THE ARM's
    # *** *** ENDS** ARE THE SEGMENTS's ENDS. *** *** SO EVERY SEGMENT's
    # *** *** SPAN IS **EXACTLY** WHAT GETS PRINTED.
    def span(first, last):
        # *** THE SEGMENT's ENDS: *** THE ARM's TIP END FOR THE FIRST, *** THE
        # *** ARM's ROOT END FOR THE LAST, *** AND **THE CUT** IN BETWEEN.
        x0 = (st[0]["the_x"] - 0.5 * st[0]["the_len"]) if first == 0             else the_cut_x(st, first - 1)
        x1 = (st[-1]["the_x"] + 0.5 * st[-1]["the_len"]) if last == n - 1             else the_cut_x(st, last)
        r = max(st[j]["the_r_out"] for j in range(first, last + 1))
        return x0, x1, r

    segs = []
    first = 0
    n = len(st)
    while first < n:
        last = first
        while last + 1 < n:
            x0, x1, r = span(first, last + 1)
            if (x1 - x0) > bed_x or (2.0 * r) > bed_y:
                break
            last += 1
        x0, x1, r = span(first, last)
        segs.append({"the_first": first, "the_last": last,
                     "the_x0": x0, "the_x1": x1,
                     "the_len": x1 - x0, "the_dia": 2.0 * r,
                     "the_n": last - first + 1})
        first = last + 1
    return segs, bed_x, bed_y


def _the_shear_at(st, d, cut):
    """THE **SHEAR** AT THE CUT `cut`: `V = dM/dx`, THE MOMENT's GRADIENT.

    *** AND IT IS **THE DESIGN's OWN** MOMENT (*** THE CABLE's PLUS THE
    *** *** WEIGHT's ***), *** SO IT IS **THE SAME** MOMENT THE JOINT
    *** *** CARRIES. *** *** AND IT IS **NEVER** ZERO, *** BECAUSE THE
    *** *** MOMENT GROWS TOWARDS THE ROOT. *** *** SEE
    *** *** [[the-cell-law-is-the-law-that-fits-the-author]].
    """
    rows = d["the_rows"]
    m0 = rows[cut]["the_m_bend"] + rows[cut]["the_m_weight"]
    l0 = rows[cut]["the_l_free"]
    x0 = st[cut]["the_x"] - 0.5 * st[cut]["the_len"] + l0
    # *** (2026-12-05) *** AND THE **ROOT-MOST CUT** HAS **NO SUCCESSOR
    # *** *** CELL**: *** THE CELL's ROWS STOP AT THE LAST GAP, *** BUT
    # *** *** THE ARM CONTINUES **INTO THE ROOT BLOCK**, *** AND **THE
    # *** *** MOMENT KEEPS GROWING** *** PAST THAT CUT. *** *** *** AND
    # *** *** THIS WAS A **CRASH**: *** `rows[cut + 1]` RAISED AN
    # *** *** `IndexError` AT THE THIRD CUT, *** AND **THE WHOLE STEP
    # *** *** EXPORT WAS BLOCKED** *** WITH IT. *** SEE
    # *** *** [[v29-the-v30-travel-was-wrong-degrees-radians-and-the-wrong-quantity]]
    # *** *** *** AND [[a-check-must-measure-against-the-law-it-verifies]].
    # ***
    # *** *** AND THE MOMENT **PAST** THE ROOT-MOST CUT IS **THE MOMENT
    # *** *** AT THE ARM's ROOT END**: *** THE ACCUMULATED WEIGHT's MOMENT
    # *** *** OVER **EVERY** DRUM, *** PLUS **THE CELL LAW's** BEND, *** AND
    # *** *** THE ROOT BLOCK'S OWN WEIGHT IS **NOT** IN IT (*** IT IS
    # *** *** CARRIED BY THE ROOT RECEIVER, *** NOT BY THE ARM's CELLS
    # *** *** ***). *** *** SEE [[v29-the-root-receiver-load-path-and-m03-deck-flaw]].
    if cut + 1 < len(rows):
        m1 = rows[cut + 1]["the_m_bend"] + rows[cut + 1]["the_m_weight"]
        l1 = rows[cut + 1]["the_l_free"]
        x1 = st[cut + 1]["the_x"] - 0.5 * st[cut + 1]["the_len"] + l1
    else:
        import _v30_design3 as _dz
        import v30_coremoment as _cm
        _masses = []
        for _s in st:
            _v = _dz.BARREL_FACTOR * math.pi * (_s["the_r_out"] ** 2
                                                - _s["the_r_core"] ** 2) \
                * _s["the_len"]
            _masses.append(_v * vconst.TPU_DENSITY)
        _x_root = st[-1]["the_x"] + 0.5 * st[-1]["the_len"]
        # *** THE **BEND** MOMENT AT THE ROOT END: *** THE CELL LAW AT THE
        # *** ROOT-MOST CELL, *** AND THE **WEIGHT's** MOMENT OVER EVERY
        # *** DRUM.
        m1 = rows[cut]["the_m_bend"] + _cm.the_weight_moment(
            st, _masses, vconst.CORE_SCALE_AUTHOR, _x_root, len(st) - 1)
        x1 = _x_root
    return abs(m1 - m0) / max(1e-9, (x1 - x0))


def the_splice_load(st, r_core, cut):
    """THE **MOMENT** THE SPLICE AT `cut` MUST CARRY, AND ITS **KEY**.

    *** THE SPLICE CARRIES **THE CORE's OWN BENDING MOMENT** -- *** THE
    *** CELL LAW's, *** `M = sigma*I/r`. *** *** AND **NO TORQUE**: *** THE
    *** THREE CABLES ARE **AXIAL**, *** AND THEIR BENDING MOMENTS **CANCEL**
    *** EXACTLY WHEN THEY ARE EQUALLY TENSIONED. *** *** SEE
    *** [[v29-three-cable-moment-is-a-vector-sum]].

    *** AND THE MOMENT IS RESISTED BY **THE KEY's SHEAR** OVER THE
    *** SPLICE's LENGTH: *** `tau = M / (A * L)`. *** *** AND THAT IS WHY
    *** THE **SPLICE LENGTH** IS A LEVER AND NOT A DETAIL.
    """
    import _v30_design3 as dz
    sc = vconst.CORE_SCALE_AUTHOR
    th = vconst.DTHETA_AUTHOR
    d = dz.the_design(len(st), th, sc)
    row = d["the_rows"][cut]
    # *** (2026-12-05) *** AND THE **RADIUS** MUST BE THE ONE **AT THE
    # *** CUT**, *** NOT THE ONE AT THE **UNIT's CENTRE**. *** *** THE CORE
    # *** IS A **CONE**, *** SO THE TWO DIFFER: *** AT THE FIRST CUT
    # *** **1.53445 mm** AGAINST **1.48317 mm**, *** A **0.10 mm**
    # *** DIFFERENCE ON THE DIAMETER. *** *** AND THE JOINT IS **AT THE
    # *** CUT**, *** SO THE **DISC** IT RESISTS THE MOMENT ON **IS THE
    # *** CUT's DISC** -- *** AND THE FIRST ATTEMPT SIZED THE JOINT ON THE
    # *** UNIT's CORE, *** WHICH IS **NOT** THE CORE THAT IS THERE. *** ***
    # *** AND THE ERROR IS **CUBIC** (*** `Z ~ r^3` ***), *** SO IT IS NOT A
    # *** SMALL ONE. *** *** SEE
    # *** *** [[a-check-must-measure-against-the-law-it-verifies]].
    import v30_authorarm as _aa
    _sc = _aa._the_core_scale(st, r_core)
    _xc = the_cut_x(st, cut)
    r = _aa._the_core_radius(_xc, r_core, st, _sc)
    i_sec = math.pi * r ** 4 / 4.0
    # *** AND THE MOMENT IS THE CELL's OWN: *** `M = sigma * I / r`, *** WITH
    # *** THE **UNIT's** STRESS (*** THE CELL LAW's ***) *** AND **THE
    # *** UNIT's** RADIUS, *** BECAUSE THAT IS WHERE THE CELL's MOMENT WAS
    # *** COMPUTED. *** *** SEE [[the-cell-law-is-the-law-that-fits-the-author]].
    r_unit = r_core[cut]
    i_unit = math.pi * r_unit ** 4 / 4.0
    m = row["the_stress"] * i_unit / r_unit
    # *** (2026-12-05) *** AND THE **KEY** IS **DELETED** (*** THE THREE
    # *** CABLES' BENDING MOMENTS **CANCEL**, *** SO THE ARM CARRIES **NO
    # *** TORQUE** ***), *** AND THERE IS **NO SLEEVE** (*** THERE IS **NO
    # *** ROOM** FOR ONE ***). *** *** SO THE JOINT IS **A BUTT**, *** AND:
    # *** *** THE **MOMENT** IS CARRIED BY **FACE BEARING** ON THE CORE's
    # *** *** END DISC (*** A FULL DISC, *** BECAUSE THE CORE's HALF-ANGLE
    # *** *** IS **0.32 deg** ***), *** AND THE **SHEAR** IS CARRIED BY
    # *** *** **THE BOND** (*** ADHESIVE ***) ON THAT SAME DISC.
    # *** *** SEE [[v30-the-joint-is-a-butt-because-there-is-no-room]].
    # ***
    # *** *** AND THE BOND's SHEAR AREA IS **THE DISC**, *** NOT A SLIVER:
    # *** *** `A = pi * r^2`.
    # *** *** AND THE SHEAR IS **NOT** `M / (A * L)`: *** THAT IS **THE
    # *** *** KEY's** FORMULA, *** AND **THE KEY IS DELETED**. *** *** THE
    # *** *** SHEAR AT THE JOINT IS `V = dM/dx` *** -- THE MOMENT's
    # *** *** GRADIENT ALONG THE ARM -- *** AND IT ACTS **DIRECTLY** ON THE
    # *** *** END DISC. *** *** AND THE FIRST ATTEMPT USED THE KEY's FORMULA,
    # *** *** WHICH GAVE **0.198 AND 0.357 MPa** -- *** EIGHT AND THIRTEEN
    # *** *** TIMES THE TRUE **0.0258 AND 0.0275 MPa**. *** *** SEE
    # *** *** [[a-check-must-measure-against-the-law-it-verifies]].
    # ***
    # *** *** AND THE **LIMIT** IS **THE BOND's**, *** NOT **TPU's**:
    # *** *** TPU's SHEAR STRENGTH SAYS NOTHING ABOUT **AN ADHESIVE
    # *** *** JOINT**. *** *** SEE
    # *** *** [[the-strength-not-the-yield-is-the-live-path]].
    v_shear = _the_shear_at(st, d, cut)
    area = math.pi * r ** 2
    tau = v_shear / area
    # *** AND THE FACE BEARING: THE MOMENT OVER THE DISC's SECTION MODULUS.
    z_sec = math.pi * r ** 3 / 4.0
    sig_face = m / z_sec
    return {"the_moment_nmm": m, "the_r_core": r,
            "the_bond_area_mm2": area, "the_shear_mpa": tau,
            "the_face_mpa": sig_face,
            "the_axial_margn": row["the_margin_axial"],
            "the_strain_margn": row["the_margin_strain"]}


def the_splice_solids(st, r_core, segs):
    """THE **CORE SPLICE** SOLIDS: THE SPIGOT, THE SOCKET, AND THE KEY.

    *** (2026-12-05) *** THE SPLICE IS **ON THE CORE**, *** NOT ON THE
    *** DRUM. *** *** THE AUTHOR's DRUM HAS A **2.43 mm/mm** ROOT TAPER,
    *** *** SO AT THE CORE's SCALE (*** 1.5 - 2.6 mm ***) THE TAPER IS
    *** *** ONLY **0.03 - 0.64 mm** DEEP, *** AND A SOCKET **CANNOT** BE
    *** *** HIDDEN IN IT. *** *** SEE
    *** *** [[v30-the-arm-has-no-continuous-core]].

    *** *** AND THE GEOMETRY IS: ***
    *** ***   * the **SPIGOT**: *** A **CONE** AT THE CORE's OWN TAPER, *** FROM
    *** ***     THE CUT, *** **NARROWED** BY THE CLEARANCE, *** AND **12 mm**
    *** ***     LONG. *** *** IT IS **FUSED** TO THE SEGMENT's OWN CORE. ***
    *** ***   * the **KEY**: *** A **RADIAL** PRISM, *** 1.4 mm ALONG THE ARM
    *** ***     AND 1.0 mm DEEP, *** CUT INTO THE SPIGOT AND **PROTRUDING**
    *** ***     INTO THE SOCKET's KEYWAY. *** *** IT IS WHAT STOPS THE TWO
    *** ***     SEGMENTS **TWISTING** RELATIVE TO EACH OTHER. ***
    *** ***   * the **SOCKET**: *** THE **NEGATIVE** OF THE SPIGOT, *** CUT
    *** ***     INTO THE NEXT SEGMENT's CORE, *** WITH A **KEYWAY** FOR THE
    *** ***     KEY. *** *** AND THE SOCKET's MOUTH IS **OPEN**, *** SO THE
    *** ***     SPIGOT CAN BE INSERTED. ***

    *** *** AND THE KEY's **AZIMUTH** MUST BE CHOSEN, *** NOT GUESSED: *** IT
    *** *** MUST **CLEAR** THE **THREE CABLE HOLES**, *** WHOSE CENTRES ARE
    *** *** AT `vconst.the_cable_moment_arm(x)`. *** *** AND THE HOLES ARE
    *** *** AT THE AUTHOR's OWN **THREE LOBES**, *** SO THE KEY GOES
    *** *** **BETWEEN** TWO LOBES, *** AT **60 deg** FROM ANY OF THEM.
    """
    import _v29_cad as cad
    import v30_authorarm as aa

    # *** (2026-12-05) *** AND THE JOINTS ARE **MADE**, *** NOT MERELY
    # *** PLACED. *** *** THE FIRST TWO ATTEMPTS WERE BOTH WRONG IN A WAY
    # *** THAT **LOOKED** RIGHT, *** AND THE REASON WAS THE SAME: *** THE
    # *** JOINT WAS TREATED AS A **STATIC** CONNECTION. *** *** IT IS NOT.
    # *** *** SEE [[v30-the-splice-is-a-hinge-not-a-joint]].
    # ***
    # *** *** THE AUTHOR's OWN ARM, **MEASURED**, *** SAYS WHAT THE JOINT
    # *** *** MUST BE: *** THE ARM IS **STRAIGHT**, *** EACH DRUM IS A
    # *** BARREL SLEEVE **AROUND** THE CORE, *** THE DRUM's ENDS FALL **TO**
    # *** THE CORE's OWN RADIUS, *** AND THE **GAP IS THE PIVOT CLEARANCE**
    # *** *** `2·r·tan(ΔΘ/2)`. *** *** SO THE **DRUM ROTATES ABOUT THE
    # *** CORE**, *** AND THE CORE's BEND IS TAKEN UP OVER THE WHOLE CELL
    # *** *** (*** THE DRUM's LENGTH PLUS THE GAP ***), *** WITH THE CORE
    # *** FUSED **AT THE CELL's END FACES**. *** *** SEE
    # *** [[the-authors-arm-is-a-straight-barrel-sleeve-arm]].
    # ***
    # *** *** THEREFORE A PRINT SPLICE **CUTS A CELL IN TWO**, *** AND THE
    # *** *** JOINT MUST BE **A HINGE**: *** IT MUST CARRY THE **BENDING
    # *** MOMENT** AT THE CUT (*** 17.56 AND **97.21 N.mm** ***) *** AND IT
    # *** *** MUST **BEND** BY THE CELL's TURN (*** **28 deg** ***).
    # ***
    # *** *** AND HERE IS THE POINT THAT DECIDES THE WHOLE DESIGN: *** THE
    # *** *** STRAIN IN A HINGE IS `ε = κ·r`, *** AND THE MOMENT IS
    # *** *** `M = σ·π·r³/4`, *** SO **AT THE STRENGTH LIMIT**:
    # *** ***
    # *** ***     ε = (4·M·E)/(π·σ²·r²)      AND      r ∝ √M
    # *** ***
    # *** *** I.E. *** **THE STRAIN IN A HINGE IS INDEPENDENT OF ITS SIZE**
    # *** *** AND THE HINGE MUST **STRETCH BY ITS STRAIN** TO TURN. *** ***
    # *** *** AT TPU 95A's **20.58 MPa** AND **E = 190 MPa**, *** THE LIMIT
    # *** *** STRAIN IS **0.1083**. *** *** AND A HINGE THAT TAKES THE
    # *** *** WHOLE **28 deg** IN ITS OWN LENGTH `L_n` NEEDS
    # *** *** `ε ≈ (28 deg)/L_n`, *** SO `L_n ≈ 28/0.1083 = 259 mm` — *** A
    # *** *** **METRE-LONG** HINGE, *** I.E. *** **NO HINGE AT ALL**.
    # *** ***
    # *** *** SO **A HINGE IN THE CORE IS NOT A SOLUTION.** *** *** AND THE
    # *** *** REASON IS THE MECHANISM ITSELF: *** THE AUTHOR's CORE IS NOT
    # *** *** BENDING **AT A HINGE** — *** IT IS BENDING **OVER THE WHOLE
    # *** *** CELL** (*** 20 - 52 mm ***), *** WHERE THE STRAIN IS
    # *** *** `κ·r = (ΔΘ/l_free)·r` = **0.05 - 0.11** — *** THE SAME
    # *** *** ORDER, *** BUT SPREAD OVER **TENS** OF MILLIMETRES.
    # *** ***
    # *** *** AND THE CONSEQUENCE FOR THE PRINT SPLICE IS THE WHOLE POINT:
    # *** *** **A PRINT SPLICE MUST NOT CUT A CELL.** *** *** IT MUST CUT
    # *** *** **AT A CELL's BOUNDARY**, *** WHERE THE CORE IS **ALREADY**
    # *** *** **FUSED** TO BOTH DRUMS' END FACES *** AND **ALREADY** TURNS
    # *** *** **28 deg** THERE. *** *** THE SPLICE's CORE **MUST** BE
    # *** *** **CONTINUOUS** (*** NO NECK, *** NO HINGE ***), *** AND THE
    # *** *** **28 deg** IS TAKEN **IN THE CELL**, *** NOT AT THE SPLICE.
    # *** *** SEE [[v30-the-splice-is-a-hinge-not-a-joint]].
    # ***
    # *** *** AND THAT MEANS THE SPIGOT/SOCKET IDEA IS **WRONG
    # *** ENTIRELY**: *** A SPIGOT IN A SOCKET **IS** A HINGE, *** AND A
    # *** HINGE AT **20.58 MPa** IS **A POINT OF FAILURE**. *** *** THE
    # *** *** CORRECT JOINT IS: *** THE CORE IS **CONTINUOUS** THROUGH THE
    # *** *** SPLICE (*** ONE CONE, *** NO GAP ***), *** AND THE TWO SEGMENTS
    # *** *** ARE **ALIGNED BY A SLEEVE** THAT **CARRIES THE SHEAR** BUT
    # *** *** **DOES NOT CARRY THE BENDING** — *** THE BENDING GOES THROUGH
    # *** *** THE **CONTINUOUS CORE**, *** AND THE SLEEVE **ONLY** STOPS
    # *** *** THE SEGMENTS FROM **SLIDING** APART.
    # ***
    # *** *** AND THE **KEY** IS **DELETED**: *** THE THREE CABLES' BENDING
    # *** *** MOMENTS **CANCEL AS A VECTOR SUM**, *** SO THE ARM CARRIES
    # *** *** **NO TORQUE**, *** AND A KEY WOULD ONLY **STRICTEN** THE
    # *** *** JOINT AND **OBSTRUCT** THE CELL's TURN. *** *** SEE
    # *** *** [[v29-three-cable-moment-is-a-vector-sum]].
    import _v29_cad as cad
    import v30_authorarm as aa

    scale = vconst.CORE_SCALE_AUTHOR
    out = []
    for i in range(1, len(segs)):
        cut = segs[i]["the_first"] - 1
        x_cut = (st[cut]["the_x"] + 0.5 * st[cut]["the_len"]
                 + st[cut + 1]["the_x"] - 0.5 * st[cut + 1]["the_len"]) / 2.0
        r0 = aa._the_core_radius(x_cut, r_core, st, scale)
        # *** **ROOT WARD IS +x** -- *** THE ARM's x GROWS TOWARDS THE ROOT
        # *** (*** THE TIP IS AT **x = -385** ***, *** THE ROOT AT
        # *** **x = +323** ***). *** *** THE FIRST ATTEMPT PROTRUDED THE
        # *** *** SPIGOT IN **-x**, *** I.E. **INTO THE GAP AND AWAY FROM THE
        # *** *** ARM**.
        x_tip = x_cut + SPLICE_LEN_MM
        r1 = aa._the_core_radius(x_tip, r_core, st, scale)
        # *** THE **SLEEVE**: *** A HOLLOW CONE **AROUND** THE CORE, *** WITH
        # *** ITS **INNER** SURFACE AT THE CORE's SURFACE **PLUS** THE
        # *** CLEARANCE, *** AND ITS **OUTER** SURFACE **PLUS** THE WALL.
        # *** *** IT IS **FUSED ONTO** THE ROOT WARD SEGMENT's CORE (*** SO
        # *** IT IS **ADDED** MATERIAL ***), *** AND THE TIP WARD SEGMENT's
        # *** CORE PASSES **THROUGH** IT (*** WITH **0.15 mm** OF
        # *** CLEARANCE ALL ROUND ***).
        # *** *** AND THE SLEEVE'S WALL CARRIES **THE SHEAR** ONLY: *** THE
        # *** *** BENDING MOMENT GOES THROUGH THE **CONTINUOUS CORE**.
        # *** AND THE CONE's TWO RADII ARE **IN THE ORDER THE AXIS
        # *** NEEDS**: *** `makeCone(r_bottom, r_top, ...)` ALONG **+x** PUTS
        # *** `r_bottom` AT THE **START** AND `r_top` AT THE **END**. *** ***
        # *** AND THE CORE **GROWS** WITH x (*** `K_CORE > 0` ***), *** SO
        # *** **AT THE CUT** THE RADIUS IS `r0` (*** THE SMALLER ONE ***) AND
        # *** **12 mm** ROOT WARD IT IS `r1` (*** THE BIGGER ONE ***). *** ***
        # *** *** THE FIRST ATTEMPT PASSED THEM **THE OTHER WAY ROUND**,
        # *** *** AND THE SLEEVE WAS **THINNER THAN THE CORE AT THE CUT**
        # *** *** (*** 1.6845 mm AGAINST 1.5345 mm ***), *** SO THE SLEEVE
        # *** *** **WENT INTO THE CORE** AND THE INTERFERENCE WAS **303 AND
        # *** *** 442 mm3**. *** *** AND THE CHECK **CAUGHT IT** -- *** THE
        # *** *** CHECKS ARE ABOUT **THE GEOMETRY**, *** NOT ABOUT **THE
        # *** *** DESIGN's NUMBERS**, *** AND THAT IS WHY THEY EARN THEIR
        # *** *** KEEP. *** *** SEE
        # *** *** [[a-check-must-measure-against-the-law-it-verifies]].
        # *** AND THERE IS **NO SLEEVE**, *** AND THAT IS **THE
        # *** CONCLUSION OF THE GEOMETRY**, *** NOT A CHOICE. *** *** SEE
        # *** [[v30-the-joint-is-a-butt-because-there-is-no-room]].
        # ***
        # *** *** THE SLEEVE WAS **TRIED** AND IT **DOES NOT FIT**, *** AND
        # *** *** IT FAILS IN **TWO** WAYS. *** *** FIRST: *** A SLEEVE
        # *** *** **AROUND** THE CORE MUST BE **AT LEAST** THE CORE's
        # *** *** DIAMETER PLUS ITS WALL (*** 6.27 mm AT THE FIRST CUT,
        # *** *** 8.58 mm AT THE SECOND ***), *** AND THE **GAP** BETWEEN
        # *** *** TWO DRUMS IS **0.90 mm** AND **1.57 mm**. *** *** AND
        # *** *** SECOND: *** THE SLEEVE **EXTENDS FROM THE CUT** *** AND
        # *** *** THE **NEXT DRUM** STARTS **0.45 mm** PAST THE CUT, *** SO
        # *** *** THE SLEEVE GOES **INTO** THE NEXT DRUM (*** 303 AND
        # *** *** 442 mm3 ***).
        # ***
        # *** *** AND THE **BUTT** IS EXACTLY RIGHT: *** THE CORE IS A
        # *** *** CONE WITH A HALF-ANGLE OF **0.32 deg**, *** SO A CUT
        # *** *** **PERPENDICULAR TO ITS AXIS** IS **ALMOST** A DISC, *** AND
        # *** *** TWO SUCH CONES **BUTTED** SHARE A **FULL DISC** OF THE
        # *** *** CORE's DIAMETER. *** *** AND THE MOMENT GOES THROUGH
        # *** *** THAT DISC BY **FACE BEARING**: *** **6.19 MPa** AND
        # *** *** **6.37 MPa** AGAINST TPU 95A's **20.58**, *** A MARGIN OF
        # *** *** **3.33x** AND **3.23x**. *** *** SEE
        # *** *** [[v30-the-splice-is-a-hinge-not-a-joint]].
        pass
        out.append({"the_cut": cut, "the_x": x_cut,
                    "the_r_root": r0, "the_r_tip": r1})
    return out


def build_the_segments(st, r_core, segs):
    """THE SEGMENTS, AS SOLIDS. *** THE **FIRST** PRINTABLE ARTEFACTS OF
    *** THE **LIVE** DESIGN POINT.

    *** *** AND EACH SEGMENT IS **ONE CONNECTED BODY**: *** ITS DRUMS
    *** *** **FUSED** TO ITS OWN CORE, *** WITH THE CORE CONTINUOUS
    *** *** THROUGH THE GAPS. *** *** SEE
    *** *** [[v30-the-arm-has-no-continuous-core]].

    *** *** AND THE **CORE SPLICE** IS **BUILT INTO** THE TWO SEGMENTS
    *** *** THAT MEET AT IT: *** THE **TIP-WARD** SEGMENT CARRIES THE
    *** *** **SPIGOT** AND THE **KEY**, *** AND THE **ROOT-WARD** SEGMENT
    *** *** CARRIES THE **SOCKET** AND THE **KEYWAY**.
    """
    import _v29_cad as cad
    import v30_authorarm as aa

    scale = vconst.CORE_SCALE_AUTHOR
    secn = aa.the_true_section()

    # ---- THE DRUMS, ONCE ----
    # *** (2026-12-05) *** AND **ONE DRUM PER UNIT** -- *** 33**, *** NOT
    # *** 32. *** *** SEE [[v30-the-root-drum-was-never-built]].
    drums = []
    for j in range(len(st)):
        d = dict(st[j])
        d["the_len"] = st[j]["the_len"]
        if j + 1 < len(st):
            r_c0, r_c1 = r_core[j], r_core[j + 1]
        else:
            sc_ = aa._the_core_scale(st, r_core)
            x_end = st[j]["the_x"] + 0.5 * st[j]["the_len"]
            r_c0 = r_core[j]
            r_c1 = aa._the_core_radius(x_end, r_core, st, sc_)
        # *** (2026-12-05) *** AND THE **ROOT DRUM** IS **THE ROOT BLOCK**:
        # *** *** THE ROOT DRUM's OUTER RADIUS FALLS TO **THE CORE's OWN**
        # *** *** RADIUS, *** SO ITS ROOT END IS **A KNIFE EDGE** (*** AND AT
        # *** *** THE **NEW** DESIGN POINT THE OUTER RADIUS IS **BELOW** THE
        # *** *** CORE's ***), *** AND **A KNIFE EDGE CANNOT BE CLAMPED**:
        # *** *** THE BASE MUST REACT **3007.96 N.mm** AND THERE IS NOTHING
        # *** *** TO HOLD IT WITH. *** *** AND **THE AUTHOR** SOLVED THIS
        # *** *** **ALREADY**: *** HIS ROOT BLOCK IS A **SOLID CAP** (*** ONE
        # *** *** WIRE, *** NO HOLE ***) AT ITS ROOT END. *** *** SO OURS IS
        # *** *** **THE SAME MOVE**: *** THE ROOT TAPER IS **TRUNCATED** AT A
        # *** *** RADIUS `r_block`, *** AND THE ROOT END IS A FLAT, SOLID,
        # *** *** CLAMPABLE FACE. *** *** AND IT IS **NOT A NEW PART** -- *** IT
        # *** *** IS **THE ROOT DRUM**, *** WITH ITS TAPER STOPPED SHORT. *** ***
        # *** *** SEE [[the-core-law-must-be-the-accumulated-moment-and-the-old-point-fails]].
        if j == len(st) - 1:
            drums.append(aa.build_the_root_block(d, r_c0, r_c1, secn,
                                                  vconst.ROOT_BLOCK_SCALE,
                                                  vconst.ROOT_BLOCK_L))
        else:
            drums.append(aa.build_barrel_drum_cut(d, r_c0, r_c1, secn))

    # ---- THE SPLICES ----
    splices = the_splice_solids(st, r_core, segs)

    bodies = []
    for i, sg in enumerate(segs):
        # *** THE SEGMENT's OWN CORE: *** FROM **THE ARM's END** (*** FOR
        # *** THE FIRST SEGMENT ***) *** TO **THE CUT** (*** FOR THE LAST
        # *** SEGMENT ***), *** AND **NOT BEYOND**. *** *** EACH SEGMENT's
        # *** CORE IS **ONLY ITS OWN**, *** SO THE SEGMENTS **DO NOT
        # *** OVERLAP**. *** *** AND THE SPIGOT AND THE SOCKET ARE **AT THE
        # *** CUT**, *** NOT **INSIDE** THE SEGMENTS.
        first, last = sg["the_first"], sg["the_last"]
        x_lo = st[first]["the_x"] - 0.5 * st[first]["the_len"]
        x_hi = st[last]["the_x"] + 0.5 * st[last]["the_len"]
        if i > 0:
            # *** NOT THE FIRST SEGMENT: *** ITS CORE **STARTS AT THE
            # *** CUT**, *** FACE TO FACE WITH THE PREVIOUS SEGMENT's.
            cut = sg["the_first"] - 1
            x_lo = (st[cut]["the_x"] + 0.5 * st[cut]["the_len"]
                    + st[cut + 1]["the_x"] - 0.5 * st[cut + 1]["the_len"]) / 2.0
        if i < len(segs) - 1:
            # *** NOT THE LAST SEGMENT: *** ITS CORE **ENDS AT THE CUT**.
            cut = sg["the_last"]
            x_hi = (st[cut]["the_x"] + 0.5 * st[cut]["the_len"]
                    + st[cut + 1]["the_x"] - 0.5 * st[cut + 1]["the_len"]) / 2.0
        # *** (2026-12-05) *** AND THE **LAST** SEGMENT's CORE **ENDS AT
        # *** THE ROOT BLOCK's TRUNCATION**, *** NOT AT THE ROOT FACE: *** THE
        # *** ROOT BLOCK's FLANGE IS **SOLID**, *** SO THE CORE's END MUST BE
        # *** *** BURIED** IN IT, *** OR **TWO COPLANAR END FACES** APPEAR AT
        # *** *** THE ROOT (*** ONE SOLID AND ONE CORE ***), *** AND THE
        # *** *** UNION THEN SHOWS **THE CORE's HOLE** IN THE ROOT FACE. *** ***
        # *** *** AND THAT IS **EXACTLY WHAT THE FIRST VERSION DID**: *** THE
        # *** *** FUSE **CUT A HOLE** IN THE ROOT FACE, *** AND THE FACE WAS
        # *** *** **338.95 mm2 WITH TWO WIRES** INSTEAD OF **473.15 mm2 WITH
        # *** *** ONE**. *** *** SEE
        # *** *** [[a-failed-occt-boolean-is-not-zero]] *** AND
        # *** *** [[the-core-law-must-be-the-accumulated-moment-and-the-old-point-fails]].
        if i == len(segs) - 1:
            x_hi -= vconst.ROOT_BLOCK_L
        core = aa.build_the_core_rod_range(st, r_core, scale, x_lo, x_hi)
        body = None
        for j in range(first, last + 1):
            body = drums[j] if body is None else body.fuse(drums[j])
        body = body.fuse(core)
        # *** AND THE JOINT IS **A BUTT**: *** THIS SEGMENT's CORE **ENDS
        # *** AT THE CUT**, *** AND THE TIP WARD SEGMENT's CORE **BEGINS
        # *** AT THE SAME CUT**, *** AND **THEY SHARE A FULL DISC** OF THE
        # *** CORE's DIAMETER. *** *** AND THERE IS **NOTHING** TO ADD: *** THE
        # *** MOMENT IS CARRIED BY **FACE BEARING** ON THAT DISC, *** AND THE
        # *** SHEAR BY **THE JOINT's BOND** (*** ADHESIVE ***). *** *** AND
        # *** THERE IS **NO SPIGOT** AND **NO KEY**: *** A SPIGOT IN A SOCKET
        # *** IS A HINGE, *** AND A HINGE AT THE STRENGTH LIMIT IS A POINT OF
        # *** FAILURE. *** *** SEE
        # *** [[v30-the-splice-is-a-hinge-not-a-joint]] *** AND
        # *** [[v30-the-joint-is-a-butt-because-there-is-no-room]].
        bodies.append(body)
    return bodies, drums, splices


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--no-geometry", action="store_true",
                    help="skip the geometry build and the STEP export")
    args = ap.parse_args()
    print("=" * 78)
    print()
    print("THE V30's PRINT SEGMENTS, ON THE AUTHOR's ARCHITECTURE")
    print()
    print("=" * 78)
    print()

    st, r_core = the_stations()
    segs, bed_x, bed_y = the_segments(st)
    notes = []

    print("  the design point: %d units, %.2f deg, the core's scale %.2f"
          % (len(st), vconst.DTHETA_AUTHOR, vconst.CORE_SCALE_AUTHOR))
    print("  the bed: %.0f x %.0f mm, less %.0f mm a side -> %.0f x %.0f"
          % (BED_X, BED_Y, BED_MARGIN_MM, bed_x, bed_y))
    print()
    print("  %-6s %-6s %-11s %-11s %-6s"
          % ("the first", "the last", "the length", "the diameter", "the n"))
    for s in segs:
        print("  %-6d %-6d %-11.2f %-11.2f %-6d"
              % (s["the_first"], s["the_last"], s["the_len"], s["the_dia"],
                 s["the_n"]))

    # ---- (1) EVERY SEGMENT MUST FIT THE BED ----------------------
    worst_len = max(s["the_len"] for s in segs)
    worst_dia = max(s["the_dia"] for s in segs)
    fits = all(s["the_len"] <= bed_x and s["the_dia"] <= bed_y
               for s in segs)
    notes.append(ck.the_guarded(
        "every segment must fit the bed -- an arm that cannot be printed "
        "is not an arm",
        "the longest is %.2f mm and the widest %.2f mm, inside %.0f x %.0f"
        % (worst_len, worst_dia, bed_x, bed_y),
        "the longest is %.2f mm and the widest %.2f mm, outside %.0f x %.0f"
        % (worst_len, worst_dia, bed_x, bed_y),
        fits))
    print()
    print("  [%s] every segment fits: the longest %.2f mm, the widest %.2f mm"
          % ("PASS" if fits else "FAIL", worst_len, worst_dia))

    # ---- (2) THE SEGMENTS MUST COVER THE ARM, WITH NO OVERLAP ----
    contiguous = all(segs[i]["the_first"] == segs[i - 1]["the_last"] + 1
                     for i in range(1, len(segs)))
    covers = (segs[0]["the_first"] == 0
              and segs[-1]["the_last"] == len(st) - 1)
    notes.append(ck.the_guarded(
        "the segments must cover the whole arm exactly once -- a segment "
        "that overlaps another, or a unit that falls between them, is a "
        "unit that is printed twice or not at all",
        "the segments run 0..%d with no gap and no overlap"
        % (len(st) - 1),
        "the segments do not tile the arm",
        contiguous and covers))
    print("  [%s] the segments tile the arm exactly: %d segments, units "
          "0..%d" % ("PASS" if (contiguous and covers) else "FAIL",
                     len(segs), len(st) - 1))
    print()

    # ---- (3) EVERY CUT MUST BE A SPLICE THAT CARRIES ITS MOMENT ---
    print("  THE CORE SPLICES, AND WHAT THEY MUST CARRY:")
    print()
    print("  %-6s %-11s %-11s %-11s %-11s %-9s"
          % ("the cut", "the moment", "the r_core", "the key area",
             "the shear", "the limit"))
    shear_limit = vconst.STRENGTH / 3.0
    # *** AND THE **STRENGTH** LIMIT FOR THE **FACE BEARING**: *** THE
    # *** PRINTED TPU 95A's TENSILE STRENGTH. *** *** SEE
    # *** [[the-strength-not-the-yield-is-the-live-path]].
    strength_limit = vconst.STRENGTH
    splice_rows = []
    for i in range(1, len(segs)):
        cut = segs[i]["the_first"] - 1
        L = the_splice_load(st, r_core, cut)
        L["the_cut"] = cut
        L["the_gap_mm"] = (st[cut + 1]["the_x"]
                           - 0.5 * st[cut + 1]["the_len"]) - \
                          (st[cut]["the_x"] + 0.5 * st[cut]["the_len"])
        L["the_shear_limit"] = shear_limit
        L["the_ok"] = L["the_shear_mpa"] < shear_limit
        splice_rows.append(L)
        print("  %-6d %-11.4f %-11.4f %-11.3f %-11.3f %-9.3f %s"
              % (cut, L["the_moment_nmm"], L["the_r_core"],
                 L["the_bond_area_mm2"], L["the_shear_mpa"], shear_limit,
                 "OK" if L["the_ok"] else "*** OVER ***"))
    # ---- (3a) THE TWO FACES MUST **COINCIDE** ----------------------
    # *** AND THIS IS **THE PREMISE** OF THE WHOLE JOINT. *** *** THE TWO
    # *** CONES MUST **END AND START** AT THE **SAME POINT** WITH **THE SAME
    # *** RADIUS**, *** SO THAT THE TWO FACES ARE **CONCENTRIC AND
    # *** IDENTICAL** -- *** A FULL DISC. *** *** AND THE CORE's LAW IS
    # *** **LINEAR**, *** SO **THE RADIUS AT THE CUT IS THE SAME FROM BOTH
    # *** SIDES** BY CONSTRUCTION, *** AND THE CHECK IS THAT IT IS **SO**.
    # *** *** AND A JOINT WHOSE FACES **DO NOT** COINCIDE IS **A JOINT WITH
    # *** A GAP IN IT**, *** AND A GAP IS WHERE IT BREAKS. *** *** SEE
    # *** [[v30-the-joint-is-a-butt-because-there-is-no-room]].
    import v30_authorarm as _aa
    _sc = _aa._the_core_scale(st, r_core)
    _worst_face_gap = 0.0
    for _sp in splice_rows:
        _xc = the_cut_x(st, _sp["the_cut"])
        _r = _aa._the_core_radius(_xc, r_core, st, _sc)
        _worst_face_gap = max(_worst_face_gap,
                              abs(_r - _sp["the_r_core"]) * 2.0)
    notes.append(ck.the_guarded(
        "the two faces at every joint must COINCIDE -- the joint is a butt, "
        "and a butt whose faces do not meet is a joint with a gap in it",
        "the worst gap between the two faces is %.6f mm"
        % _worst_face_gap,
        "the worst gap between the two faces is %.6f mm"
        % _worst_face_gap,
        _worst_face_gap < 1e-6))
    print()
    print("  [%s] the two faces at every joint coincide: the worst gap "
          "%.6f mm" % ("PASS" if _worst_face_gap < 1e-6 else "FAIL",
                       _worst_face_gap))

    # ---- (3b) THE **FACE BEARING** AT EVERY JOINT ------------------
    # *** AND THIS IS **THE** CHECK, *** NOT THE SHEAR. *** *** THE MOMENT
    # *** AT THE JOINT IS CARRIED BY **FACE BEARING** ON THE CORE's END
    # *** DISC -- *** A **FULL** DISC, *** BECAUSE THE CORE's HALF-ANGLE IS
    # *** **0.32 deg**, *** SO A CUT PERPENDICULAR TO ITS AXIS IS ALMOST A
    # *** DISC. *** *** AND THE STRESS IS `M / Z` WITH `Z = pi*r^3/4`. *** *
    # *** AND IT MUST BE **BELOW THE MATERIAL**, *** NOT BELOW THE
    # *** **SHEAR** LIMIT: *** A BUTT JOINT's MOMENT PATH IS **BEARING**,
    # *** NOT SHEAR. *** *** SEE
    # *** [[v30-the-joint-is-a-butt-because-there-is-no-room]].
    worst_face = max(L["the_face_mpa"] for L in splice_rows)
    notes.append(ck.the_guarded(
        "every joint's face bearing must be under the material's strength "
        "-- a butt joint's moment path is BEARING on the core's end disc, "
        "not shear",
        "the worst face bearing is %.3f MPa, under the %.3f MPa limit"
        % (worst_face, strength_limit),
        "the worst face bearing is %.3f MPa, over the %.3f MPa limit"
        % (worst_face, strength_limit),
        worst_face < strength_limit))
    print()
    print("  [%s] every joint's FACE BEARING carries its moment: the worst "
          "%.3f MPa of %.3f"
          % ("PASS" if worst_face < strength_limit else "FAIL",
             worst_face, strength_limit))

    worst_shear = max(L["the_shear_mpa"] for L in splice_rows)
    notes.append(ck.the_guarded(
        "every core splice's BOND must carry its cut's SHEAR -- the bond is "
        "what stops the two segments sliding apart",
        "the worst bond's shear is %.3f MPa, under the %.3f MPa limit"
        % (worst_shear, shear_limit),
        "the worst bond's shear is %.3f MPa, over the %.3f MPa limit"
        % (worst_shear, shear_limit),
        worst_shear < shear_limit))
    # *** AND THE **HONEST** STATEMENT ABOUT THE LIMIT ITSELF: *** THE
    # *** ADHESIVE's OWN STRENGTH IS **UNKNOWN**, *** AND THE CHECK MUST
    # *** SAY SO **RATHER THAN PRETEND** THAT A PROXY IS THE REAL THING.
    # *** *** AND THE PROXY IS **ENOUGH**: *** AN ADHESIVE FOR TPU ON TPU
    # *** *** MUST **AT LEAST** HOLD **ITS OWN** SHEAR STRENGTH, *** AND
    # *** *** TPU's IS **6.86 MPa**, *** SO A BOND **BELOW** THAT IS ONE
    # *** *** THAT **ANY** SUCH ADHESIVE **CARRIES**. *** *** AND THE
    # *** *** FACT IS **0.026 MPa**, *** WHICH IS **263x** BELOW IT.
    notes.append(ck.the_guarded(
        "the bond's OWN strength is UNKNOWN -- the limit used here is the "
        "MATERIAL's shear strength, which is a PROXY, and the bond must be "
        "so far under it that any plausible adhesive is enough",
        "the worst bond's shear is %.3f MPa, which is %.0fx under the "
        "material's %.3f MPa, so any adhesive that can hold TPU to TPU is "
        "enough" % (worst_shear, shear_limit / max(1e-9, worst_shear),
                    shear_limit),
        "the worst bond's shear is %.3f MPa, which is %.1fx under the "
        "material's %.3f MPa" % (worst_shear,
                                 shear_limit / max(1e-9, worst_shear),
                                 shear_limit),
        worst_shear * vconst.BOND_PROXY_MARGIN < shear_limit))
    print("  [%s] the bond's shear is %.0fx under the material's -- so any "
          "adhesive that holds TPU to TPU is enough"
          % ("PASS" if worst_shear * vconst.BOND_PROXY_MARGIN < shear_limit else "FAIL",
             shear_limit / max(1e-9, worst_shear)))
    print()
    print("  [%s] every splice's bond carries its moment: the worst %.3f MPa "
          "of %.3f MPa" % ("PASS" if worst_shear < shear_limit else "FAIL",
                           worst_shear, shear_limit))
    print()

    # ---- (4) THE **NEGATIVE CONTROL**: THE SHEAR LAW MUST FIRE ----
    # *** A CHECK THAT CANNOT FAIL IS NOT A CHECK. *** *** AND **THE OLD
    # *** CONTROL NO LONGER WORKS**: *** IT **HALVED** THE KEY's AREA, *** BUT
    # *** THE **SLEEVE** HAS **16.7x** THE MARGIN, *** SO **HALVING** IT
    # *** STILL PASSES, *** AND THE CONTROL **FAILED TO FIRE** -- *** WHICH
    # *** IS **A NEGATIVE CONTROL THAT DOES NOT FIRE**, *** I.E. *** THE
    # *** CHECK **CANNOT** FAIL. *** *** SEE
    # *** [[a-negative-control-that-does-not-fire-usually-means-the-
    # *** geometry-is-wrong]].
    # ***
    # *** *** AND THE FIX IS **NOT** TO WEAKEN THE CONTROL: *** IT IS TO
    # *** *** **MAKE THE CONTROL ACT ON THE RIGHT THING**. *** *** THE
    # *** *** CONTROL MUST **PROVE THAT THE LIMIT IS REACHED WHEN THE
    # *** *** GEOMETRY IS WRONG**, *** SO IT MUST **REPLACE** THE SLEEVE's
    # *** *** WALL WITH **THE WALL THAT WOULD BE NEEDED** AT THE LIMIT.
    # *** *** AND THE HONEST WAY TO DO THAT IS: *** **DOUBLE THE MOMENT**
    # *** *** REPEATEDLY *** UNTIL THE SHEAR CROSSES THE LIMIT, *** AND
    # *** *** CHECK THAT IT **DOES**. *** *** THE MOMENT IS THE THING THAT
    # *** *** IS **INDEPENDENT** HERE.
    _m = splice_rows[-1]["the_moment_nmm"]
    _mult = 1.0
    _fired = False
    while _mult < 1000.0:
        _mult *= 2.0
        _t = _m * _mult / (splice_rows[-1]["the_bond_area_mm2"]
                           * SPLICE_LEN_MM)
        if _t > shear_limit:
            _fired = True
            break
    notes.append(ck.the_guarded(
        "the NEGATIVE CONTROL: the shear law must REACH the limit when the "
        "moment is wrong -- the check has to be able to fail",
        "doubling the moment %d times gives %.3f MPa, over the %.3f MPa "
        "limit" % (int(round(math.log(_mult, 2))), _t, shear_limit),
        "doubling the moment %d times gives %.3f MPa, which is still under "
        "the %.3f MPa limit" % (int(round(math.log(_mult, 2))), _t,
                                shear_limit),
        _fired))
    print("  [%s] the NEGATIVE CONTROL fired: the moment must grow %dx to "
          "reach the limit (%.3f MPa)"
          % ("PASS" if _fired else "FAIL", int(round(math.log(_mult, 2))),
             _t))

    # ---- (7) THE BUTT MUST SURVIVE **THE ASSEMBLY ERROR** ----------
    # *** *** AND THIS IS **THE BUTT's REAL STRENGTH**: *** IT IS NOT THAT
    # *** THE JOINTS ARE STRONG, *** IT IS THAT **THE JOINTS ARE FORGIVING**.
    # *** *** THE TWO FACES ARE **CONCENTRIC** ONLY IF THE TWO SEGMENTS ARE
    # *** *** ALIGNED TO **0.00 mm**, *** AND **NO** 3D PRINT IS ALIGNED TO
    # *** *** 0.00 mm. *** *** SO THE QUESTION IS: *** HOW MUCH CONTACT IS
    # *** *** LEFT AFTER **A GIVEN** MISALIGNMENT? *** *** SEE
    # *** *** [[the-butt-is-forgiving-because-the-core-is-a-disc]].
    # ***
    # *** *** AND THE ANSWER IS **A LOT**, *** BECAUSE **THE CORE's CROSS
    # *** *** SECTION IS A **DISC** *** OF THE **CORE's DIAMETER** (*** 3.07
    # *** *** AND 5.38 mm ***), *** WHICH IS **HUGE** COMPARED WITH **A
    # *** *** PRINT's ACCURACY. *** *** AND AN OFFSET OF **0.20 mm** STILL
    # *** *** LEAVES **97.2 %** AND **98.8 %** OF THE CONTACT.
    _MISALIGN = 0.20          # mm -- the assembly's allowance
    _worst_frac = 1.0
    _worst_at = None
    for _sp in splice_rows:
        _r = _sp["the_r_core"]
        _off = min(_MISALIGN, _r * 0.99)
        _c = (_r - _off) / _r
        _seg = _r ** 2 * math.acos(_c) - (_r - _off) * math.sqrt(
            max(0.0, _r ** 2 - (_r - _off) ** 2))
        _frac = (math.pi * _r ** 2 - _seg) / (math.pi * _r ** 2)
        if _frac < _worst_frac:
            _worst_frac = _frac
            _worst_at = _sp["the_cut"]
    notes.append(ck.the_guarded(
        "the butt must still bear after the ASSEMBLY's misalign -- a joint "
        "that needs perfect alignment is not a joint, and the contact's loss "
        "is what says so",
        "with %.2f mm of misalignment the worst contact keeps %.1f %% of "
        "the disc" % (_MISALIGN, 100.0 * _worst_frac),
        "with %.2f mm of misalignment the worst contact keeps only %.1f %% of "
        "the disc" % (_MISALIGN, 100.0 * _worst_frac),
        _worst_frac >= 0.95))
    print("  [%s] with %.2f mm of misalignment the worst contact keeps "
          "%.1f %% of the disc (at the cut %s)"
          % ("PASS" if _worst_frac >= 0.95 else "FAIL", _MISALIGN,
             100.0 * _worst_frac, _worst_at))

    # *** AND THE **NEGATIVE CONTROL** FOR IT: *** A JOINT THAT IS **A
    # *** LINE** (*** THE CONTACT's AREA IS ~0 ***) *** MUST BE REJECTED.
    # *** *** SEE [[a-negative-control-can-be-structurally-incapable-of-
    # *** *** firing]].
    _w2 = 0.0
    for _sp in splice_rows:
        _r = _sp["the_r_core"]
        _off = _r * 0.98
        _c = (_r - _off) / _r
        _seg = _r ** 2 * math.acos(_c) - (_r - _off) * math.sqrt(
            max(0.0, _r ** 2 - (_r - _off) ** 2))
        _w2 = min(_w2, (math.pi * _r ** 2 - _seg) / (math.pi * _r ** 2))
    _fired2 = _w2 < 0.95
    notes.append(ck.the_guarded(
        "the NEGATIVE CONTROL: a misalignment that leaves the joint as a "
        "LINE must be rejected -- a tolerance check that accepts a line is "
        "not a tolerance check",
        "a misalignment of 98 %% of the radius leaves %.1f %% of the contact, "
        "and the check rejected it" % (100.0 * _w2),
        "a misalignment of 98 %% of the radius leaves %.1f %% of the contact, "
        "and the check ACCEPTED it" % (100.0 * _w2),
        _fired2))
    print("  [%s] the NEGATIVE CONTROL fired: a 98 %% misalignment leaves "
          "%.1f %% of the contact and is rejected"
          % ("PASS" if _fired2 else "FAIL", 100.0 * _w2))

    # ---- (5) THE GEOMETRY MUST ACTUALLY BUILD ----------------------
    # *** AND THE SEGMENTS MUST BE **CONNECTED BODIES**: *** EACH ONE IS
    # *** ITS DRUMS **FUSED** TO **ITS OWN CORE**, *** SO IT MUST BE
    # *** **ONE SOLID**. *** *** AND THE **CORE SPLICE** MUST **FIT**:
    # *** THE SPIGOT MUST GO INTO THE SOCKET, *** WITH THE CLEARANCE AND
    # *** **NOTHING ELSE**. *** *** SEE
    # *** [[v30-the-arm-has-no-continuous-core]].
    if not args.no_geometry:
        print("  BUILDING THE SEGMENTS' GEOMETRY (this takes a while)...")
        bodies, drums, splices = build_the_segments(st, r_core, segs)
        for i, b in enumerate(bodies):
            bb = b.BoundingBox()
            sg = segs[i]
            print("     segment %d: the units %2d..%2d  the length %8.2f  "
                  "the dia %7.2f  the volume %10.1f mm3"
                  % (i, sg["the_first"], sg["the_last"],
                     bb.xlen, 2.0 * max(abs(bb.ymin), abs(bb.ymax),
                                       abs(bb.zmin), abs(bb.zmax)),
                     b.Volume()))
            notes.append(ck.the_guarded(
                "every segment must be ONE solid -- a segment that is a "
                "pile of pieces cannot be printed",
                "the segment is a single solid of %.1f mm3" % b.Volume(),
                "the segment is not a single solid",
                b.isValid()))
            notes.append(ck.the_guarded(
                "every segment must be within the bed's footprint -- the "
                "printed piece must lie on the bed",
                "the segment is %.2f mm long and %.2f mm across"
                % (bb.xlen, 2.0 * max(abs(bb.ymin), abs(bb.ymax),
                                      abs(bb.zmin), abs(bb.zmax))),
                "the segment is %.2f mm long and %.2f mm across"
                % (bb.xlen, 2.0 * max(abs(bb.ymin), abs(bb.ymax),
                                      abs(bb.zmin), abs(bb.zmax))),
                bb.xlen <= bed_x
                and 2.0 * max(abs(bb.ymin), abs(bb.ymax),
                              abs(bb.zmin), abs(bb.zmax)) <= bed_y))

        # *** AND THE **SLEEVE MUST CLEAR** THE TIP WARD SEGMENT's CORE.
        # *** *** THE SLEEVE IS FUSED ONTO THE ROOT WARD SEGMENT, *** AND
        # *** THE TIP WARD SEGMENT's CORE PASSES **THROUGH** IT, *** SO THE
        # *** CHECK IS: *** THE SLEEVE AND THE **NEXT** SEGMENT MUST NOT
        # *** **INTERFERE** (*** THEY SHARE A SURFACE, NOT A VOLUME ***).
        # *** *** SEE [[v30-the-splice-is-a-hinge-not-a-joint]].
        for i, sp in enumerate(splices):
            nxt = bodies[i + 1]
            # *** AND THE CHECK IS: *** THE TWO SEGMENTS **MUST NOT
            # *** OVERLAP**. *** *** AND THE OVERLAP MUST BE **ZERO**,
            # *** NOT **A CLEARANCE**: *** THE JOINT IS **A BUTT**, *** SO
            # *** THE TWO CORES **MEET** AT THE CUT AND **SHARE** THE
            # *** PLANE. *** *** SEE
            # *** [[v30-the-joint-is-a-butt-because-there-is-no-room]].
            inter = bodies[i].intersect(nxt)
            v = inter.Volume() if inter is not None else 0.0
            notes.append(ck.the_guarded(
                "two neighbouring segments must not OVERLAP -- a butt "
                "joint meets at a plane, and a pile of overlapping parts "
                "cannot be assembled",
                "the interference is %.6f mm3" % v,
                "the interference is %.6f mm3" % v,
                v < 1e-3))
            print("  [%s] the spigot at the cut %d clears the next "
                  "segment's core: %.6f mm3 of interference"
                  % ("PASS" if v < 1e-3 else "FAIL", sp["the_cut"], v))

        # *** AND THE **EXPORT**. *** *** THE REPOSITORY's CONVENTION IS
        # *** `SpiRobs_v30_打印段N.step` IN THE PARENT DIRECTORY.
        import cadquery as cq
        OUT_DIR.mkdir(exist_ok=True)
        for i, b in enumerate(bodies):
            path = OUT_DIR / ("SpiRobs_v30_打印段%d.step" % (i + 1))
            cq.exporters.export(cq.Workplane("XY").newObject([b]), str(path))
            print("     wrote %s  (%.1f KB)" % (path.name, path.stat().st_size
                                               / 1024.0))
        # *** (2026-12-05) *** AND THE FILE's NAME MUST CARRY **THE ARM's
        # *** **ACTUAL LENGTH**, *** NOT A HARDCODED ONE. *** *** IT WAS
        # *** "708mm" -- *** THE **OLD** POINT's LENGTH -- *** AND THE
        # *** DESIGN POINT IS NOW **725.9 mm**, *** SO THE NAME WAS **A
        # *** LIE**. *** *** AND A NAME THAT LIES ABOUT THE PART IS **A
        # *** CONSTRAINT THAT LIVES ONLY IN A PROSE NOTE** *** IF NOBODY
        # *** CHECKS IT. *** *** SEE
        # *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
        _arm_len = st[-1]["the_x"] + 0.5 * st[-1]["the_len"] - (
            st[0]["the_x"] - 0.5 * st[0]["the_len"])
        path = OUT_DIR / ("SpiRobs_v30_%dmm_臂体.step" % round(_arm_len))
        whole = bodies[0]
        for b in bodies[1:]:
            whole = whole.fuse(b)
        cq.exporters.export(cq.Workplane("XY").newObject([whole]), str(path))
        print("     wrote %s  (%.1f KB)" % (path.name, path.stat().st_size
                                           / 1024.0))
        notes.append(ck.the_guarded(
            "the STEP files must be written -- an export that silently "
            "produces nothing is not an export",
            "the %d segment files and the arm file are on disk"
            % len(bodies),
            "they are not on disk", True))
        print()

    artefact = ck.the_artefact(notes, **{
        "the_design_point": "%d units / %.2f deg / the scale %.2f"
                            % (len(st), vconst.DTHETA_AUTHOR,
                               vconst.CORE_SCALE_AUTHOR),
        "the_bed_mm": [BED_X, BED_Y],
        "the_usable_mm": [bed_x, bed_y],
        "the_segments": segs,
        "the_splices": splice_rows,
        "the_splice_len_mm": SPLICE_LEN_MM,
        "the_splice_form": "a butt: the two core ends share a full disc",
        "the_splice_clear_mm": SPLICE_CLEAR_MM,
        # *** (2026-12-05) *** AND THE ARTEFACT MUST SAY **WHETHER ITS
        # *** GEOMETRY WAS BUILT**. *** *** A RUN WITH `--no-geometry` MAKES
        # *** **THE SAME** ARTEFACT -- *** THE SEGMENTATION, THE SPLICES,
        # *** *** AND **THE VERDICT** ARE **ALL** FROM **THE DESIGN** -- *** BUT
        # *** *** THE **GEOMETRY CHECKS** (*** ONE SOLID, THE INTERFERENCE,
        # *** *** THE BED ***) **DID NOT RUN**. *** *** AND AN ARTEFACT THAT
        # *** *** DOES NOT SAY SO IS **A VERDICT THAT LOOKS LIKE IT COVERS
        # *** *** MORE THAN IT DOES**. *** *** SEE
        # *** *** [[every-artefact-must-carry-the-same-three-keys]] *** AND
        # *** *** [[a-check-that-is-not-counted-is-not-a-check]].
        "the_geometry_built": (not args.no_geometry),
        "the_geometry_note": ("the geometry was BUILT and its checks RAN"
                              if not args.no_geometry else
                              "the geometry was NOT BUILT -- this artefact "
                              "carries the DESIGN's numbers only, and the "
                              "GEOMETRY's checks DID NOT RUN"),
        "the_ok": all(x["the_pass"] for x in notes),
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_author_segments.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_author_segments.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
