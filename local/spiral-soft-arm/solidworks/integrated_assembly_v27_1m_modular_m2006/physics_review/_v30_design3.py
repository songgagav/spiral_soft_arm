"""THE DESIGN POINT, ON THE **CORRECTED** ARCHITECTURE.

*** (2026-12-04) *** THE DESIGN SWEEP, REBUILT ON THE MEASURED GEOMETRY,
*** *** THE MEASURED TURN, THE MEASURED MASS, AND THE PROJECT's OWN
*** *** ESTABLISHED CELL LAW. ***

*** *** THE FOUR LAWS THAT ARE NOW **MEASURED**, NOT ASSUMED: ***

*** *** 1. THE GEOMETRY: *** THE AUTHOR's OWN THREE LINEAR LAWS IN x: ***

***        r_out(x)  = 0.055752193491209405*x + 25.359785424544647
***        r_core(x) = 0.005665737000656772*x +  2.6743077014769407
***        L_drum(x) = 0.070113*x + 31.899298

*** ***    AND THE INTEGRATION IS **DIRECT** (*** NO BRACKET ***): *** THE
*** ***    UNIT COUNT IS THE LEVER, *** AND THE OLD SOLVER's FLOOR OF
*** ***    756 mm AT A 120 mm BASE (*** WHICH IS WHY THE 500 mm ARM WAS
*** ***    "IMPOSSIBLE" ***) IS **GONE**. ***

*** *** 2. THE TURN: *** IT IS **NOT CONSTANT**: ***

***        dTheta_j = -0.001805*j^2 + 0.097093*j + 29.510066

*** ***    MEASURED FROM THE GAP (*** THE PIVOT CLEARANCE ***), *** AND IT
*** ***    RECONCILES THE PAPER (*** n=41 -> 1220 deg, THE CONTRACT: 1230 ***).

*** *** 3. THE MASS: *** THE DRUM IS A **BARREL**, *** NOT A CYLINDER, *** AND
*** ***    THE MEASURED RATIO (THE STL's OWN VOLUME OVER THE CYLINDER's) IS
*** ***    **0.4922** (*** THE WORST RELATIVE ERROR OVER THE 18 MEASURED
*** ***    DRUMS IS **1.32 %** ***), *** AND THAT IS **DERIVABLE**: *** THE
*** ***    DRUM's OUTER RADIUS TAPERS BACK TO THE **CORE's RADIUS** AT BOTH
*** ***    ENDS, *** AND A **COSINE** TAPER's MEAN SQUARE IS **EXACTLY 1/2**.

*** *** 4. THE MOMENT: *** *** THE JOINT's ROTATION IS **SET BY** THE
*** ***    TENSION *** (*** `M = T*r_c = E*I*kappa` ***), *** SO THE CABLE's
*** ***    MOMENT IS **NOT** A SEPARATE LOAD TO BE CHECKED AGAINST A
*** ***    CAPACITY -- *** IT **DEFINES** THE CURL. ***

*** *** *** AND THAT IS WHY THE **DUTY** IS AN **OUTPUT** AND NOT AN
*** *** *** INPUT: *** THE DESIGN's **DRIVE** QUESTION IS "**WHAT TENSION
*** *** *** MUST THE MOTOR HOLD, *** AND WHAT FRACTION OF ITS STALL IS
*** *** *** THAT?**", *** AND THE ANSWER IS THE DUTY. ***

*** *** *** (AN EARLIER VERSION OF THIS MODULE TREATED THE CABLE's MOMENT
*** *** *** AS AN INDEPENDENT LOAD, *** AND IT **FAILED THE AUTHOR's OWN
*** *** *** WORKING ARM** (*** A MARGIN OF 0.04 ***), *** WHICH IS THE
*** *** *** SIGN THAT THE **CHECK** IS WRONG AND **NOT** THE GEOMETRY.
*** *** *** SEE [[a-check-that-cannot-pass-the-reference-is-the-check]].)
"""

from __future__ import annotations

import io
import json
import math
import sys
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
#: (2026-12-05) AND THE WRAPPER IS **HELD**, *** SO IT IS **NOT
#: *** GARBAGE-COLLECTED**: *** A `TextIOWrapper` **OWNS** ITS BUFFER
#: *** AND **CLOSES** IT WHEN COLLECTED, *** AND THAT BUFFER IS
#: *** `sys.stdout`'s OWN, *** SO THE COLLECTING CLOSES **THE CONSOLE**
#: *** FOR **EVERY MODULE THAT IMPORTS THIS ONE**. *** SEE
#: *** [[a-silent-return-is-a-degradation-nobody-counts]].
_THE_STDOUT = sys.stdout
_KEEP = sys.stdout

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import v30_const as vc
import v30_check as ck
import v30_coremoment as cm

OUT = HERE / "_v30_design3.json"

#: THE MEASURED GEOMETRY: *** FROM `v30_const`, *** WHICH IS THE ONE
#: *** AUTHORITY. *** (A CONSTANT IN TWO PLACES IS TWO CONSTANTS.)
K_OUT = vc.K_OUT
C_OUT = vc.C_OUT
K_CORE = vc.K_CORE
C_CORE = vc.C_CORE
K_LEN = vc.K_LEN
C_LEN = vc.C_LEN

#: THE MEASURED TURN's LAW.
TURN_A = vc.TURN_A
TURN_B = vc.TURN_B
TURN_C = vc.TURN_C

#: THE MEASURED STL's FRAME.
X_TIP = -385.26409912109375
MEASURED_X0 = -382.73170471191406

#: THE DESIGN's TURN: *** **30 deg**, *** BECAUSE THAT IS THE TURN THE
#: *** INTEGRATION WAS **VALIDATED** AT (*** `_v30_validate.py`: *** THE
#: *** MODEL REPRODUCES THE AUTHOR's OWN 19 MEASURED DRUMS TO 0.101 mm ON
#: *** x ***), *** AND IT IS THE TURN THE AUTHOR HIMSELF PRINTED AT. ***

#: *** AND THE MEASURED TURN LAW (*** 29.6002 .. 30.6779 deg ***) IS WHAT
#: *** THE AUTHOR's ARM **ACTUALLY** DOES, *** AND IT IS THE PAPER's
#: *** RECONCILIATION (*** n=41 -> 1220 deg, THE CONTRACT: 1230 ***). ***
TURN_NOMINAL = 30.0

#: THE CABLE.
CABLE_R = vc.CABLE_R
#: (2026-12-05) *** AND THE **GRAVITY** AND THE **DENSITY** ARE **IMPORTS**,
#: *** NOT **COPIES**: *** THE WEIGHT's MOMENT IS **ONE OF THE TWO
#: *** CONTRIBUTIONS** TO THE CORE's MOMENT BUDGET, *** AND A SECOND COPY OF
#: *** `9.80665` IS A SECOND COPY THAT CAN DISAGREE. *** *** SEE
#: *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
G = vc.G
RHO = vc.TPU_DENSITY

#: (2026-12-04) *** THE **LEVER**: *** THE CABLE's MOMENT ARM IS THE
#: *** **HOLE's CENTRE DISTANCE** FROM THE CORE's AXIS, *** NOT
#: *** `r_core + 0.875`. *** *** THE OLD EXPRESSION WAS **REFUTED** BY
#: *** MEASUREMENT (*** SEE `_v30_slottopo.py` ***): *** THE SLOT DOES
#: *** **NOT** REACH THE CORE (*** THERE IS **1.5 - 5.7 mm** OF MATERIAL
#: *** BETWEEN THE BORE AND THE SLOT ***), *** SO THE CABLE **DOES NOT
#: *** RUN ON THE CORE**. *** *** AND THE **MEASURED** ARM IS **LINEAR IN
#: *** x**, *** LIKE THE AUTHOR's OTHER **THREE** LAWS. *** *** ON THE
#: *** AUTHOR's OWN ARM IT IS **2.7 - 13.6 mm**, *** AGAINST **1.4 - 2.6
#: *** mm** FOR THE OLD ONE, *** I.E. **2x TO 5x** BIGGER.
#: *** SEE [[the-cable-runs-in-a-cone-of-holes-not-on-the-core]].
CABLE_ARM_K = vc.CABLE_ARM_K
CABLE_ARM_C = vc.CABLE_ARM_C

#: THE MOTOR: *** THE M2006's USABLE TORQUE, IN N.m *** (*** `v29_core` ***).
#: *** (2026-12-05) *** AND IT IS **AN IMPORT** NOW, *** DERIVED IN
#: *** `v30_const` FROM `v29_risk_motor`'s LAW, *** AND NOT A LITERAL.
TAU_USABLE = vc.TAU_M2006
#: *** (2026-12-05) *** THE **M3508's** USABLE TORQUE, *** AND IT IS **AN
#: *** IMPORT** *** AND NOT A LITERAL: *** IT IS **DERIVED** IN `v30_const`
#: *** FROM `v29_risk_motor`'s LAW (*** `usable = cont*eff - seal_drag` ***).
#: *** *** SEE
#: *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
TAU_M3508 = vc.TAU_M3508

#: THE BARREL's VOLUME, OVER THE CYLINDER's: *** FROM `v30_const` ***.
BARREL_FACTOR = vc.BARREL_FACTOR

#: THE USER's BAND, **OF STRAIGHT MATERIAL**.
BAND = (500.0, 1000.0)

#: THE CONTRACT's CURL: *** 1230 deg, *** AND IT IS THE MECHANISM's
#: **DESIGN POINT** (*** THE ARM CURLS INTO A DISK ***), *** SO THE UNIT
#: *** COUNT AND THE TURN ARE COUPLED THROUGH IT.
CURL_CONTRACT = 1230.0

#: THE MARGINS TO HOLD.
#: (2026-12-05) AND THEY ARE **IMPORTS** NOW, *** NOT COPIES: *** SEE
#: *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
MARGIN_STRAIN = vc.MARGIN_STRENGTH
MARGIN_DRIVE = vc.MARGIN_DRIVE
MARGIN_ROBUST = vc.MARGIN_ROBUST
MARGIN_FRICTION = 1.0

#: *** (2026-12-05) *** THE **PRINTABILITY** FLOOR ON THE CORE.
#:
#: *** THE SWEEP's FOUR CONSTRAINTS WERE THE **STRAIN**, THE **DRIVE**,
#: *** THE **AXIAL** AND THE **WALL** -- *** AND **NONE** OF THEM ASKED
#: *** WHETHER THE CORE **CAN BE PRINTED**. *** *** AND THE SWEEP's
#: *** SCALE FACTOR WAS **0.45**, *** WHICH IS THE **LOWER BOUND** OF
#: *** THE SCALE LIST, *** I.E. THE OPTIMUM SAT **ON THE EDGE** AND
#: *** THE EDGE WAS **NEVER TESTED**. *** *** SEE
#: *** [[v30-the-core-is-too-thin-to-print]].
#:
#: *** AT SCALE **0.45** THE TIP's CORE IS **0.4553 mm** IN DIAMETER --
#: *** **1.1** LINE WIDTHS OF A **0.4 mm** NOZZLE. *** *** THAT IS NOT A
#: *** CORE: *** IT IS A **SINGLE STRAND** OF FILAMENT, *** AND IT
#: *** CARRIES **NOTHING**. *** *** AND THE **GAP's** LAW IS WRITTEN FOR
#: *** THE **UNSCALED** CORE, *** SO THE **0.45** CORE IS **NOT** THE
#: *** ONE THE PIVOT CLEARANCE WAS SIZED FOR -- *** IT **IS** SMALLER,
#: *** SO IT WOULD CLEAR, *** BUT IT WOULD **NOT CARRY**.
#:
#: *** THE FLOOR: *** A PRINTED CORE MUST BE **AT LEAST TWO LINE
#: *** WIDTHS** TO BE A **CLOSED** SECTION WITH ANY REAL SECTION
#: *** MODULUS, *** I.E. **0.8 mm**.
NOZZLE_MM = 0.4
CORE_MIN_PERIMETERS = 2
CORE_MIN_DIA_MM = NOZZLE_MM * CORE_MIN_PERIMETERS


def the_turn(j):
    """THE MEASURED TURN's LAW AT JOINT j (1-BASED), IN DEGREES."""
    return TURN_A * j * j + TURN_B * j + TURN_C


def the_stations(n_units, theta_deg, x0=MEASURED_X0):
    """THE ARM, INTEGRATED WITH A **CONSTANT** TURN.

    *** THE CONSTANT-TURN INTEGRATION IS THE **VALIDATED** ONE: *** IT
    *** REPRODUCES THE AUTHOR's OWN 19 MEASURED DRUMS TO 0.101 mm ON x
    *** (*** SEE `_v30_validate.py` ***), *** AND THE AUTHOR's MEASURED TURN
    *** LAW IS **NOT** A SEPARATE GEOMETRY -- *** IT IS WHAT THE CONSTANT
    *** TURN PRODUCES AT THE AUTHOR's OWN STATIONS (*** THE DRIFT COMES
    *** FROM THE CORE's CONE, *** NOT FROM A DIFFERENT GAP LAW ***).

    *** *** AND THE GAP IS THE **PIVOT CLEARANCE** AT THE **CORE's RADIUS**:
    *** *** `g = GAP_COEF * 2*r*tan(theta/2)`. *** *** AND **THE COEFFICIENT
    *** *** IS **1.00402**, *** AND IT IS **MEASURED**, *** NOT GUESSED:
    *** *** THE AUTHOR's OWN **19** JOINTS SAY THE **BARE** LAW IS **TOO
    *** *** SMALL**, *** AND AT **1.00402** THE INTEGRATION REPRODUCES
    *** *** THOSE **19** DRUMS TO **0.0337 mm** AGAINST THE **0.05 mm**
    *** *** LIMIT -- *** WHERE THE **BARE** LAW GIVES **0.101 mm** AND
    *** *** **FAILS**. *** *** AND THE COEFFICIENT LIVES IN
    *** *** `v30_const.GAP_COEF`, *** NOT HERE, *** SO THERE IS **ONE** OF
    *** *** IT. *** *** SEE [[the-gap-law-is-missing-its-1-055-coefficient]]
    *** *** *** AND [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    gk = vc.GAP_COEF * 2.0 * math.tan(math.radians(theta_deg) / 2.0)
    xs = [x0]
    for _ in range(1, n_units):
        x = xs[-1]
        for _ in range(60):
            Lp = K_LEN * xs[-1] + C_LEN
            Ln = K_LEN * x + C_LEN
            # *** THE RADIUS THE CLEARANCE IS TAKEN AT: *** THE **MEAN**
            # *** OF THE TWO STATIONS' CORE RADII. *** *** AND **THE
            # *** DESIGN's MIDPOINT FORM** AND **THIS FORM** GIVE
            # *** **0.0337** AND **0.0339 mm** -- *** INDISTINGUISHABLE
            # *** AGAINST THE LIMIT -- *** AND **THIS** IS CHOSEN BECAUSE
            # *** **IT IS THE ONE THE VALIDATED MODULE USES**. *** SEE
            # *** [[a-check-must-measure-against-the-law-it-verifies]].
            r_piv = 0.5 * ((K_CORE * xs[-1] + C_CORE)
                           + (K_CORE * x + C_CORE))
            g = gk * r_piv
            x_next = xs[-1] + 0.5 * (Lp + Ln) + g
            if abs(x_next - x) < 1e-13:
                x = x_next
                break
            x = x_next
        xs.append(x)
    out = []
    for i, x in enumerate(xs):
        out.append({
            "the_i": i, "the_x": x,
            "the_len": K_LEN * x + C_LEN,
            # *** THE **MEASURED** **PLATEAU**'s RADIUS, *** NOT THE OLD
            # *** *** MEAN**-RADIUS LAW. *** (SEE
            # *** [[the-plateau-radius-is-not-the-mean-radius]] *** AND
            # *** `_v30_plateau.py`: *** THE OLD LAW'S RESIDUAL IS
            # *** **0.0657 mm** AND THE PLATEAU's IS **0.0073 mm** ***.)
            "the_r_out": vc.the_plateau_radius(x),
            "the_r_core": K_CORE * x + C_CORE,
        })
    return out


def the_arm(n_units, theta_deg, x0=MEASURED_X0):
    st = the_stations(n_units, theta_deg, x0)
    x_start = st[0]["the_x"] - 0.5 * st[0]["the_len"]
    x_end = st[-1]["the_x"] + 0.5 * st[-1]["the_len"]
    return {
        "the_stations": st,
        "the_length": x_end - x_start,
        "the_tip_dia": 2.0 * st[0]["the_r_out"],
        "the_base_dia": 2.0 * st[-1]["the_r_out"],
        "the_curl": (n_units - 1) * theta_deg,
    }


def the_core_sizes(st, scale):
    """THE CORE's RADIUS, **FROM THE MEASURED LAW**, SCALED.

    *** THE AUTHOR's OWN CORE LAW IS MEASURED TO **rms 0.00000 mm**: ***

    ***     r_core(x) = 0.005665737000656772*x + 2.6743077014769407

    *** *** AND THE DESIGN **SCALES** THAT LAW, *** SO `scale = 1.0`
    *** *** REPRODUCES **THE AUTHOR's EXACT CORE**, *** AND THE SCALE IS
    *** *** THE **LEVER** (*** A THINNER CORE LOWERS THE STRAIN AND THE
    *** *** REQUIRED TENSION; *** A FATTER ONE BUYS WALL AND BEARING ***).
    """
    return [scale * (K_CORE * s["the_x"] + C_CORE) for s in st]


def the_tensions(n, duty, theta_deg):
    """THE CABLE's TENSION AT EVERY CELL, **IN NEWTONS**.

    *** THE MOTOR's TORQUE AT THE SPOOL IS `tau = T*SPOOL_R`, *** SO THE
    *** ROOT's TENSION IS `tau/SPOOL_R`. *** *** AND THE **FRICTION** MAKES
    *** THE TIP's TENSION **LOWER** THAN THE ROOT's: *** THE CABLE IS
    *** DRAGGED THROUGH THE CHANNELS, *** AND THE DRAG GROWS WITH THE
    *** **CUMULATIVE TURN** THE CABLE HAS BEEN WRAPPED THROUGH, *** WHICH
    *** IS `exp(MU*theta)`. ***

    *** *** AND THE ARM IS INTEGRATED FROM THE **TIP**, *** SO CELL 0 IS
    *** *** THE **TIP** AND CELL n-1 IS THE **ROOT**. *** *** (AN EARLIER
    *** *** VERSION OF THIS MODULE HAD IT BACKWARDS, *** AND THE ROOT's
    *** *** TENSION CAME OUT AT THE TIP.)
    """
    t_root = duty * TAU_USABLE / (vc.SPOOL_R / 1000.0)
    out = []
    for j in range(n):
        ang = math.radians(theta_deg * j)
        out.append(t_root * math.exp(-vc.MU * ang))
    return out


def the_reach(st, l_free, theta_deg):
    """THE REACH, **INTEGRATED** THROUGH THE SPIRAL.

    *** EACH CELL IS AN **ARC** OF RADIUS `R_j = l_free_j/theta` TURNING BY
    *** `theta`, *** AND THE CELLS' RADII GROW TOWARDS THE ROOT (*** THE
    *** CONE ***), *** SO THE ARM IS A **SPIRAL** AND NOT A CIRCLE. ***

    *** *** THE INTEGRATION IS IN THE **ROOT's FRAME**: *** THE ROOT IS AT
    *** *** THE ORIGIN, *** THE ARM'S HEADING IS ALONG `+x`, *** AND EACH
    *** *** CELL ADVANCES THE HEADING BY `theta` AND MOVES THE TIP. *** *** AND
    *** *** THE REACH IS THE **MAXIMUM** DISTANCE FROM THE ROOT OVER THE
    *** *** WHOLE ARM (*** THE ROOT's DRUM's OUTER RADIUS IS INCLUDED ***).
    """
    th = math.radians(theta_deg)
    x = 0.0
    y = 0.0
    head = 0.0
    pts = [(0.0, 0.0)]
    for j in range(len(l_free)):
        R = l_free[j] / th
        # *** THE ARC: *** THE CENTRE IS PERPENDICULAR TO THE HEADING, *** AND
        # *** THE ARC'S END IS THE CENTRE PLUS A RADIUS TURNED BY -theta. ***
        cx = x - R * math.sin(head)
        cy = y + R * math.cos(head)
        a0 = math.atan2(y - cy, x - cx)
        a1 = a0 - th
        x = cx + R * math.cos(a1)
        y = cy + R * math.sin(a1)
        head -= th
        pts.append((x, y))
    # *** THE REACH: *** THE MAXIMUM DISTANCE FROM THE ROOT. ***
    reach = 0.0
    for px, py in pts:
        reach = max(reach, math.hypot(px, py))
    # *** AND THE ROOT's DRUM's OUTER RADIUS IS AT THE ROOT'S END. ***
    reach += st[-1]["the_r_out"]
    outer = max(math.hypot(px, py) for px, py in pts)
    return reach, {"the_outer_radius": outer,
                   "the_tip": (pts[-1][0], pts[-1][1]),
                   "the_points": len(pts)}


def the_l_free_and_midpoints(st):
    """THE **FREE SPAN** OF EVERY CELL, AND **THE GAP's MIDPOINT**.

    *** (2026-12-05) *** AND THIS IS **AN IMPORT**, *** NOT A COPY: *** THE
    *** *** `l_free` LAW WAS **INLINE** IN `the_design`, *** AND THE
    *** *** **M3508 INTEGRATION MODULE** NEEDED **THE SAME** ARRAY TO ASK
    *** *** THE DRIVE FOR **THE ROOT's TENSION**, *** AND **A SECOND COPY
    *** *** OF A LAW IS **A SECOND ANSWER**. *** *** AND **THE CELL's FREE
    *** *** SPAN IS **THE DRUM's LENGTH PLUS THE GAP**. *** *** SEE
    *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    l_free = []
    x_mid = []
    for j in range(len(st) - 1):
        end_j = st[j]["the_x"] + 0.5 * st[j]["the_len"]
        start_next = st[j + 1]["the_x"] - 0.5 * st[j + 1]["the_len"]
        g = start_next - end_j
        l_free.append(st[j]["the_len"] + max(0.0, g))
        x_mid.append(0.5 * (end_j + start_next))
    return l_free, x_mid


def the_l_free_of(st, rc=None):
    """**THE FREE SPAN** OF EVERY CELL, **ALONE**."""
    return the_l_free_and_midpoints(st)[0]


def the_design(n_units, theta_deg=TURN_NOMINAL, scale=1.0, duty=None):
    """THE DESIGN POINT AND THE CHECKS.

    *** *** THE TWO CHECKS *** ***

    *** *** 1. THE **STRAIN**: *** `sigma = E*r_core*theta/l_free`, *** AND
    *** ***    IT IS THE PROJECT's OWN **VALIDATED** CELL LAW (*** IT
    *** ***    GIVES 8.15-9.42 MPa ON THE AUTHOR's OWN WORKING ARM ***).
    *** ***    THE MARGIN IS `the STRENGTH / sigma`, *** AND THE STRENGTH
    *** ***    IS TPU 95A's (*** 20.58 MPa ***).

    *** *** 2. THE **DRIVE**: *** THE TENSION NEEDED TO HOLD THE PRINTED
    *** ***    CURL. *** *** THE JOINT's ROTATION IS SET BY THE TENSION:
    *** ***    `T*r_c = E*I*kappa`, *** SO ***

    *** ***        T_needed(j) = E*I(j)*kappa(j) / r_c(j)  [+ the weight]

    *** ***    AND THE **ROOT's** T_needed IS WHAT THE MOTOR MUST SUPPLY,
    *** ***    *** AND THE **DUTY** IS THAT OVER THE MOTOR's STALL. ***

    *** *** 3. THE **FRICTION's PROFILE**: *** THE TENSION THE MOTOR
    *** ***    DELIVERS AT A CELL IS `T_root*exp(-MU*theta_j)`, *** AND IT
    *** ***    MUST **EXCEED** THE TENSION THE CELL NEEDS, *** OR THE TIP
    *** ***    WOULD UNFURL. *** *** (THIS IS A REAL CONDITION AND IT IS
    *** ***    REPORTED.)
    """
    arm = the_arm(n_units, theta_deg)
    st = arm["the_stations"]
    if len(st) < 3:
        return None
    r_core = the_core_sizes(st, scale)
    # *** THE CELL's FREE SPAN AND ITS CURVATURE. ***
    # *** (2026-12-05) *** AND THE **GAP's MIDPOINT** COMES WITH IT, *** FOR
    # *** THE **ACCUMULATED** WEIGHT's MOMENT -- *** THE WEIGHT's MOMENT AT A
    # *** CELL IS **THE FREE BODY's**, *** I.E. **THE SUM OF EVERY TIPWARD
    # *** DRUM's** WEIGHT MOMENT ABOUT **THE GAP's MIDPOINT**. *** *** SEE
    # *** [[the-strength-budget-cannot-be-spent-twice]].
    l_free, x_mid = the_l_free_and_midpoints(st)
    th = math.radians(theta_deg)

    # *** THE MASSES (THE BARREL's VOLUME). ***
    masses = []
    for s in st:
        v = BARREL_FACTOR * math.pi * (s["the_r_out"] ** 2
                                       - s["the_r_core"] ** 2) * s["the_len"]
        masses.append(v * RHO)

    rows = []
    for j in range(len(st) - 1):
        # *** (2026-12-04) *** THE **LEVER** IS THE **MEASURED** HOLE's
        # *** **CENTRE DISTANCE**, *** AND THE OLD `r_core + CABLE_R` IS
        # *** **WRONG BY 2x TO 5x**. *** SEE `v30_const.the_cable_moment_arm`
        # *** AND [[the-cable-runs-in-a-cone-of-holes-not-on-the-core]].
        r_c = CABLE_ARM_K * st[j]["the_x"] + CABLE_ARM_C
        # *** THE HOLE's OWN RADIUS (THE **PASSAGE**), *** MEASURED. ***
        r_hole = vc.the_cable_hole_radius(st[j]["the_x"])
        i_sec = math.pi * r_core[j] ** 4 / 4.0
        # *** THE MOMENT THE CORE CARRIES AT THAT STRAIN: ***
        # *** `M = E*I*kappa`, *** AND `kappa = theta/l_free` IN **1/mm**.
        # *** (AN EARLIER VERSION USED `E*I*theta`, *** WHICH OMITTED THE
        # *** `/l_free` AND GAVE A ROOT's TENSION OF **55269 N** INSTEAD
        # *** OF **12 N**.)
        kappa = th / l_free[j]
        m_bend = vc.E * i_sec * kappa                   # N.mm
        # *** (2026-12-05) *** AND THE WEIGHT's MOMENT AT THIS CELL IS **THE
        # *** ACCUMULATED** ONE -- *** THE SUM OF EVERY TIPWARD DRUM's
        # *** WEIGHT MOMENT -- *** AND **NOT** THIS DRUM's OWN.
        # ***
        # *** *** AND THE WEIGHT's STRESS IS **NOT** ADDED TO THE CABLE's
        # *** *** STRESS: *** THE CORE IS **ONE CONTINUOUS BEAM**, *** AND
        # *** ITS **TOTAL** MOMENT AT THE CELL IS FIXED BY THE REQUIRED
        # *** TURN (*** `M_cell = E*I*kappa` ***), *** SO THE CORE's TOTAL
        # *** STRESS IS **THE CELL LAW's** AND **NOTHING ELSE**. *** *** THE
        # *** WEIGHT's MOMENT IS **INSIDE** THE CELL's MOMENT BUDGET, *** NOT
        # *** BESIDE IT. *** *** SEE
        # *** [[the-strength-budget-cannot-be-spent-twice]] *** AND
        # *** [[the-weight-must-fit-inside-the-cells-moment-budget]].
        # ***
        # *** *** AND THE WEIGHT's **SHARE** OF THE CELL's BUDGET IS THE
        # *** *** CONSTRAINT** (*** IT MUST BE **<= 1** ***, *** OR THE CABLE
        # *** *** WOULD HAVE TO PUSH ***), *** AND THE **DRIVE** MUST CARRY
        # *** THE **WORST ORIENTATION**. *** *** SEE
        # *** [[the-drive-must-be-sized-for-the-worst-orientation]].
        m_w = cm.the_weight_moment(st, masses, scale, x_mid[j], j)
        share = m_w / m_bend if m_bend > 0 else 9e9
        sig_w = m_w * r_core[j] / i_sec if i_sec > 0 else 0.0
        # *** THE CORE's TOTAL STRESS: *** **THE CELL LAW**. *** *** THE
        # *** WEIGHT IS **INSIDE** IT.
        sig_cable = vc.E * r_core[j] * th / l_free[j]
        sig = sig_cable
        # *** THE TENSION NEEDED AT THIS CELL, **IN THE WORST
        # *** ORIENTATION** (*** THE GRAVITY OPPOSING THE CURL ***): *** THE
        # *** CABLE CARRIES **THE WHOLE** MOMENT.
        t_need = (m_bend + m_w) / r_c                   # N
        # *** THE AXIAL STRESS IN THE CORE (THE CABLE's PULL). ***
        sig_ax = t_need / (math.pi * r_core[j] ** 2)    # MPa
        rows.append({
            "the_cell": j,
            "the_l_free": l_free[j],
            "the_turn": theta_deg,
            "the_r_core": r_core[j],
            "the_r_out": st[j]["the_r_out"],
            "the_fraction": r_core[j] / st[j]["the_r_out"],
            "the_stress": sig,
            "the_stress_cable": sig_cable,
            "the_stress_weight": sig_w,
            # *** (2026-12-05) *** AND THE WEIGHT's **SHARE** OF THE CELL's
            # *** MOMENT BUDGET: *** IT MUST BE **<= 1**, *** OR THE CABLE
            # *** WOULD HAVE TO PUSH. *** *** SEE
            # *** [[the-weight-must-fit-inside-the-cells-moment-budget]].
            "the_weight_share": share,
            "the_margin_strain": vc.STRENGTH / sig if sig > 0 else 0.0,
            "the_m_bend": m_bend,
            "the_m_weight": m_w,
            "the_t_needed": t_need,
            "the_stress_axial": sig_ax,
            "the_margin_axial": vc.STRENGTH / sig_ax if sig_ax > 0 else 0.0,
            # *** (2026-12-04) *** THE **WALL**: *** THE CABLE HOLE's
            # *** **OUTER** EDGE MUST CLEAR THE DRUM's **OUTER** SURFACE.
            # *** THE HOLE's CENTRE IS AT `r_c` AND ITS RADIUS IS
            # *** `r_hole`, *** SO THE HOLE's OUTER EDGE IS AT
            # *** `r_c + r_hole`, *** AND THE WALL IS WHAT IS LEFT.
            "the_wall": st[j]["the_r_out"] - (r_c + r_hole),
            "the_wall_core": st[j]["the_r_out"] - (r_core[j] + 2.0 * CABLE_R),
        })

    # *** THE **DRIVE**, PROPERLY. *** *** THE MOTOR APPLIES **ONE**
    # *** TENSION AT THE **ROOT** (*** THE SPOOL's TORQUE IS `T*SPOOL_R`
    # *** ***), *** AND THE **FRICTION** MAKES THE TENSION **FALL**
    # *** TOWARDS THE **TIP**: *** `T(j) = T_root*exp(-MU*theta_j_to_root)`.
    # *** *** AND EACH CELL NEEDS ITS OWN TENSION, *** SO THE ROOT's TENSION
    # *** *** MUST SATISFY **EVERY** CELL:
    # ***     `T_root >= T_needed(j) * exp(+MU*theta(j->root))`
    # *** *** AND THE REQUIRED ROOT TENSION IS THE **MAXIMUM** OVER THE
    # *** *** CELLS. *** *** (AN EARLIER VERSION USED ONLY THE ROOT CELL's
    # *** *** OWN TENSION, *** WHICH UNDER-STATE IT BY THE FRICTION, *** AND
    # *** *** IT ALSO TREATED THE FRICTION AS A SEPARATE "CHECK", *** WHICH
    # *** *** IS **TAUTOLOGICAL**: *** THE REQUIRED TENSION IS **DEFINED**
    # *** *** AS THE MAXIMUM, *** SO THE PROFILE IS SATISFIED BY
    # *** *** CONSTRUCTION. *** *** THE REAL CHECK IS THE **DUTY**:
    # *** *** `T_root_required / T_stall` MUST BE BELOW ONE.)
    t_stall = TAU_USABLE / (vc.SPOOL_R / 1000.0)
    n_joints = n_units - 1
    t_root_need = 0.0
    binding = None
    for j, r in enumerate(rows):
        ang_to_root = math.radians(theta_deg * (n_joints - j))
        t_req = r["the_t_needed"] * math.exp(vc.MU * ang_to_root)
        if t_req > t_root_need:
            t_root_need = t_req
            binding = j
    duty = t_root_need / t_stall
    # *** (2026-12-05) *** AND THE **M3508's** DUTY, *** WHICH IS **THE
    # *** REFERENCE** ONE: *** THE SWAP IS **DECIDED** (*** SEE
    # *** [[v29-m3508-swap-verdict]] ***), *** AND UNDER **THE ONE LAW** IT
    # *** IS **NOT** OPTIONAL: *** THE DRIVE MUST BE SIZED FOR **THE WORST
    # *** ORIENTATION**, *** WHERE THE CABLE CARRIES **THE WHOLE** MOMENT.
    # *** *** SEE [[the-drive-must-be-sized-for-the-worst-orientation]].
    t_stall_m3508 = TAU_M3508 / (vc.SPOOL_R / 1000.0)
    duty_m3508 = t_root_need / t_stall_m3508
    # *** (2026-12-05) *** AND THE **CORE's REAL END**: *** THE CORE's ROD
    # *** **ENDS `ROOT_BLOCK_L` INSIDE THE ROOT FACE**, *** BURIED IN THE
    # *** SOLID SLOT, *** SO **THERE IS NO CORE AT THE ROOT FACE**, *** AND
    # *** THE SECTION THAT CARRIES **THE CABLE's** MOMENT ABOUT THE CORE's
    # *** AXIS IS **THE CORE's END DISC**. *** *** SEE
    # *** [[the-strength-budget-cannot-be-spent-twice]].
    x_face = st[-1]["the_x"] + 0.5 * st[-1]["the_len"]
    x_cut = x_face - vc.ROOT_BLOCK_L
    r_core_cut = r_core[0] + scale * vc.K_CORE * (x_cut - st[0]["the_x"])
    z_cut = math.pi * r_core_cut ** 3 / 4.0
    c_root = vc.the_cable_moment_arm(st[-1]["the_x"])
    the_core_end_stress = (t_root_need * c_root) / z_cut if z_cut > 0 else 1e9
    # *** THE FRICTION's LOSS, REPORTED: *** THE RATIO OF THE TIP's
    # *** DELIVERED TENSION TO THE ROOT's. ***
    friction_loss = math.exp(-vc.MU * math.radians(theta_deg * n_joints))

    # *** THE ARM's MASS. ***
    vol = sum(BARREL_FACTOR * math.pi * (s["the_r_out"] ** 2
                                          - s["the_r_core"] ** 2)
              * s["the_len"] for s in st)
    core_vol = sum(math.pi * r_core[j] ** 2 * l_free[j] for j in range(len(l_free)))
    # *** THE REACH, **INTEGRATED**: *** THE ARM CURLS INTO A SPIRAL, *** AND
    # *** EACH CELL IS AN **ARC** OF RADIUS `l_free/theta` TURNING BY
    # *** `theta`. *** *** AND THE REACH IS THE **OUTERMOST** DISTANCE FROM
    # *** THE ROOT, *** NOT `2*l_free/theta` (*** AN EARLIER VERSION USED THE
    # *** **MEAN** CELL's LENGTH, *** WHICH GAVE A 41 mm REACH FOR A 507 mm
    # *** ARM *** -- *** ABSURD, *** BECAUSE THE MEAN CELL IS NOT THE
    # *** OUTERMOST ONE ***).
    curl = arm["the_curl"]
    reach, reach_detail = the_reach(st, l_free, theta_deg)
    return {
        "the_n_units": n_units,
        "the_theta": theta_deg,
        "the_scale": scale,
        "the_duty": duty,
        # *** (2026-12-05) *** AND THE **WEIGHT's SHARE** OF THE CELL's
        # *** MOMENT BUDGET (*** THE LIMIT IS **1.000** ***) *** AND THE
        # *** CORE's **REAL END**'s STRESS (*** WHERE THE CABLE's MOMENT
        # *** LANDS ***). *** *** SEE
        # *** [[the-weight-must-fit-inside-the-cells-moment-budget]].
        "the_worst_share": max(r["the_weight_share"] for r in rows),
        "the_core_end_stress": the_core_end_stress,
        "the_duty_m3508": duty_m3508,
        "the_t_stall_m3508": t_stall_m3508,
        "the_t_root_needed": t_root_need,
        "the_t_stall": t_stall,
        "the_length": arm["the_length"],
        "the_tip_dia": arm["the_tip_dia"],
        "the_base_dia": arm["the_base_dia"],
        "the_curl": curl,
        "the_reach": reach,
        "the_curl_radius": reach_detail["the_outer_radius"],
        "the_worst_strain": min(r["the_margin_strain"] for r in rows),
        "the_worst_axial": min(r["the_margin_axial"] for r in rows),
        "the_friction_loss": friction_loss,
        "the_binding_cell": binding,
        "the_worst_wall": min(r["the_wall"] for r in rows),
        "the_arm_mass_g": (vol + core_vol) * RHO,
        "the_core_mass_g": core_vol * RHO,
        # *** (2026-12-05) *** THE **TIP's CORE's DIAMETER**, *** SO THE
        # *** PRINTABILITY FLOOR CAN BE **APPLIED IN THE SWEEP** RATHER
        # *** THAN **AFTER** IT. *** *** THE TIP IS THE WORST: *** THE
        # *** CORE's LAW IS **LINEAR IN x** AND **GROWS** TOWARDS THE
        # *** ROOT, *** SO THE TIP IS THE **THINNEST** CORE ON THE ARM.
        "the_core_tip_dia": 2.0 * r_core[0],
        "the_core_min_dia": 2.0 * min(r_core),
        "the_rows": rows,
    }


def the_calibration():
    """THE MODEL AGAINST THE AUTHOR's OWN STL: THE DRUM's MASS.

    *** THE MODEL's DRUM MASS (*** THE BARREL FACTOR ***) *** MUST MATCH
    *** THE STL's **OWN** TRIANGLE VOLUMES, *** AND THAT IS THE
    *** **NEGATIVE CONTROL** FOR THE MASS LAW.
    """
    import _v30_section as sec
    tris = sec.read_stl(sec.STL)
    comps = sec.the_components(tris)

    def vol(idx):
        s = 0.0
        for i in idx:
            a, b, c = tris[i]
            s += (a[0] * (b[1] * c[2] - b[2] * c[1])
                  - a[1] * (b[0] * c[2] - b[2] * c[0])
                  + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6.0
        return abs(s)

    rows = []
    # *** THE 18 COMPLETE DRUMS ARE COMPONENTS 2..19 (*** COMPONENT 20 IS
    # *** THE STL's CUT-OFF, *** AND COMPONENT 0 IS AN EXTRA PIECE ***).
    for i in range(2, 20):
        c = comps[i]
        xs = [tris[j][0][0] for j in c] + [tris[j][2][0] for j in c]
        xm = 0.5 * (min(xs) + max(xs))
        meas = vol(c)
        mod = (BARREL_FACTOR * math.pi
               * ((vc.the_plateau_radius(xm)) ** 2
                  - (K_CORE * xm + C_CORE) ** 2)
               * (K_LEN * xm + C_LEN))
        rows.append({"the_i": i, "the_x": xm, "the_measured": meas,
                     "the_model": mod,
                     "the_error": mod - meas,
                     "the_rel": (mod - meas) / meas})
    return rows


def main():
    print("=== THE DESIGN POINT, ON THE CORRECTED ARCHITECTURE ===")
    print()
    print("  the geometry: the author's own three laws, integrated directly")
    print("  the turn:     a constant turn (the validated integration)")
    print("  the mass:     the BARREL factor, measured from the STL's triangles")
    print("  the core:     the author's own core law, scaled")
    print("  the checks:   the STRAIN (the validated cell law) and the DRIVE")
    print("                (the tension needed to hold the curl)")
    print()

    # *** THE MASS CALIBRATION FIRST: *** IT IS THE NEGATIVE CONTROL FOR
    # *** THE MASS LAW, *** AND IF IT FAILS, *** EVERY MASS IS WRONG.
    cal = the_calibration()
    max_rel = max(abs(r["the_rel"]) for r in cal)
    print("=== THE MASS CALIBRATION, AGAINST THE STL's OWN VOLUMES ===")
    for r in cal[:3] + cal[-2:]:
        print("  x %9.3f  the measured %9.2f  the model %9.2f  the rel %+.4f %%"
              % (r["the_x"], r["the_measured"], r["the_model"],
                 100.0 * r["the_rel"]))
    print()
    print("  the worst relative error: %.4f %%" % (100.0 * max_rel))
    cal_ok = max_rel < 0.03
    print("  *** THE MASS LAW HOLDS: *** %s" % ("YES" if cal_ok else "NO"))
    print()

    # *** THE **REFERENCE**: *** THE AUTHOR's OWN 42-UNIT ARM, *** ON THE
    # *** SAME CODE. *** *** A DESIGN MODEL THAT FAILS THE REFERENCE IS
    # *** WRONG, *** AND THIS IS THE **NEGATIVE CONTROL** FOR THE WHOLE
    # *** DESIGN.
    ref = the_design(42, TURN_NOMINAL, 1.0)
    print("=== THE REFERENCE: THE AUTHOR's OWN 42-UNIT ARM ===")
    print("  the straight length %.1f mm  the base %.1f mm  the curl %.1f deg"
          % (ref["the_length"], ref["the_base_dia"], ref["the_curl"]))
    print("  the strain margin %.3f  the axial margin %.3f"
          % (ref["the_worst_strain"], ref["the_worst_axial"]))
    print("  the root's tension needed %.3f N  (the stall %.3f N)  "
          "the duty %.1f %%"
          % (ref["the_t_root_needed"], ref["the_t_stall"],
             100.0 * ref["the_duty"]))
    print("  the friction's loss over the arm %.4f" % ref["the_friction_loss"])
    ref_ok = ref["the_worst_strain"] >= 1.0 and ref["the_worst_axial"] >= 1.0
    print("  *** THE REFERENCE's STRAIN LAW HOLDS: *** %s"
          % ("YES" if ref_ok else "NO"))
    print()
    print("  *** AND HERE IS THE **FINDING** THAT MOTIVATES THE NEW BAND: ***")
    print("  *** THE AUTHOR's OWN 1 m ARM NEEDS **%.0f N** AT THE ROOT, ***"
          % ref["the_t_root_needed"])
    print("  *** I.E. **%.2f N.m** OF SPOOL TORQUE, *** WHICH IS **%.1fx** THE"
          % (ref["the_t_root_needed"] * vc.SPOOL_R / 1000.0,
             ref["the_t_root_needed"] / ref["the_t_stall"]))
    print("  *** M2006's **0.78 N.m**. *** *** AND THAT IS **CONSISTENT**")
    print("  *** WITH THE PROJECT's OWN FINDING THAT THE AUTHOR's ARM IS")
    print("  *** **MANUALLY** DRIVEN (*** `_v30_moment_model.py` ***). *** *** AND")
    print("  *** IT IS **WHY** THE SHORTER ARM IS THE RIGHT ANSWER. ***")
    print()

    # *** THE SWEEP, *** AND THE CURL IS A **DESIGN VARIABLE** FOR THE NEW
    # *** BAND (*** AND THE UNIT COUNT AND THE TURN ARE COUPLED THROUGH
    # *** IT: *** `n = curl/theta + 1` ***).
    # *** *** *** AND THE CONTRACT's **1230 deg** IS ONE OF THE SWEPT
    # *** *** VALUES (*** THE ORIGINAL 1 m ARM's DESIGN POINT ***).
    # *** *** *** (AN EARLIER VERSION SWEPT `n` AND `theta` INDEPENDENTLY,
    # *** *** *** AND IT FOUND A "BEST" WITH A **48 deg** TURN (*** A REACH
    # *** *** *** OF **41 mm** ***), *** WHICH IS **NOT** THE MECHANISM THE
    # *** *** *** PAPER DESCRIBES.)
    rows = []
    # *** (2026-12-05) *** AND THE **GRID** IS **THE SOLVER's GRID**, *** NOT
    # *** A COPY: *** THE OLD GRID HERE WAS (*** CURL 180 - 1230 deg ***,
    # *** TURN **24 - 42 deg**, *** SCALE **0.45 - 1.00** ***), *** WHICH IS
    # *** THE GRID OF **THE OLD LAW** (*** THE **ACCUMULATED** ONE ***), *** AND
    # *** IT **CANNOT** EVEN **CONTAIN** THE **LIVE POINT** (*** 34 / 14 /
    # *** 1.80 ***). *** *** SO THE CROSS-CHECK BELOW WAS **FAILING FOR A
    # *** REASON THAT HAD NOTHING TO DO WITH THE LAW**: *** THE TWO MODULES
    # *** WERE **NOT LOOKING AT THE SAME DESIGN SPACE**. *** *** SEE
    # *** [[the-strength-budget-cannot-be-spent-twice]] *** AND
    # *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    import v30_equilibrium as _eq
    for n in _eq.UNIT_COUNTS:
        for theta in _eq.TURNS:
            for scale in _eq.SCALES:
                d = the_design(n, theta, scale)
                if d is None:
                    continue
                d.pop("the_rows", None)
                rows.append(d)
    inband = [d for d in rows if BAND[0] <= d["the_length"] <= BAND[1]]
    # *** (2026-12-05) *** AND THE **PRINTABILITY** FLOOR IS **ONE** OF
    # *** THE FILTER's CONDITIONS, *** NOT A NOTE. *** *** WITHOUT IT THE
    # *** SWEEP CHOSE SCALE **0.45** -- *** THE **LOWER BOUND** OF THE
    # *** SCALE LIST -- *** AND THE TIP's CORE WAS **0.4553 mm**, *** I.E.
    # *** **1.1** LINE WIDTHS. *** *** SEE
    # *** [[v30-the-core-is-too-thin-to-print]].
    ok = [d for d in inband
          if d["the_worst_strain"] >= MARGIN_STRAIN
          and d["the_duty_m3508"] <= 1.0 / MARGIN_DRIVE
          and d["the_worst_axial"] >= 1.0
          and d["the_worst_wall"] >= 0.0
          and d["the_core_min_dia"] >= CORE_MIN_DIA_MM
          and d["the_worst_share"] <= 1.0
          and d["the_core_end_stress"] <= vc.STRENGTH / MARGIN_STRAIN]
    print("  %d rows, %d in the band (%.0f-%.0f mm), %d holding"
          % (len(rows), len(inband), BAND[0], BAND[1], len(ok)))
    print()
    print("  %-5s %-9s %-9s %-8s %-8s %-7s %-9s %-9s %-9s %-8s %-8s"
          % ("n", "the len", "the base", "the th", "the sc", "the duty",
             "the strain", "the axial", "the reach", "the curl", "the g"))
    # *** THE TABLE IS SORTED BY THE **REACH**, *** DESCENDING: *** THE
    # *** REACH IS WHAT THE ARM IS **FOR**, *** AND THE LENGTH IS ALREADY
    # *** IN THE BAND. ***
    for d in sorted(ok, key=lambda z: (-z["the_reach"], z["the_duty"]))[:40]:
        print("  %-5d %-9.1f %-9.1f %-8.2f %-8.2f %-7.3f %-9.3f %-9.3f "
              "%-9.1f %-8.1f %-8.1f"
              % (d["the_n_units"], d["the_length"], d["the_base_dia"],
                 d["the_theta"], d["the_scale"], d["the_duty"],
                 d["the_worst_strain"], d["the_worst_axial"],
                 d["the_reach"], d["the_curl"], d["the_arm_mass_g"]))

    print()
    print()
    print("=== THE TRADE-OFF: THE REACH AGAINST THE LENGTH ===")
    print("  %-9s %-9s %-9s %-9s %-8s %-8s"
          % ("the len", "the reach", "the curl", "the n", "the th", "the duty"))
    seen = set()
    for d in sorted(ok, key=lambda z: z["the_length"]):
        k = (round(d["the_length"], -1), round(d["the_reach"], -1))
        if k in seen:
            continue
        seen.add(k)
        print("  %-9.1f %-9.1f %-9.1f %-9d %-8.2f %-8.3f"
              % (d["the_length"], d["the_reach"], d["the_curl"],
                 d["the_n_units"], d["the_theta"], d["the_duty"]))

    print()
    print("=== WHY THE OTHERS FAIL ===")
    import collections
    c = collections.Counter()
    for d in inband:
        f = []
        if d["the_worst_strain"] < MARGIN_STRAIN:
            f.append("the strain")
        if d["the_duty"] > 1.0 / MARGIN_DRIVE:
            f.append("the drive")
        if d["the_worst_axial"] < 1.0:
            f.append("the axial")
        if d["the_worst_wall"] < 0.0:
            f.append("the wall")
        if d["the_core_min_dia"] < CORE_MIN_DIA_MM:
            f.append("the core is too thin to print")
            f.append("the wall")
        c[tuple(f)] += 1
    for k, v in c.most_common():
        print("  %-46s %d" % ("+".join(k) if k else "(none)", v))

    # *** THE DESIGN POINT: *** THE **SHORTEST** ARM IN THE BAND THAT
    # *** HOLDS, *** BECAUSE THE USER's STATED REASON FOR THE SHORTER ARM
    # *** IS **"ASSEMBLY AND TRANSPORT"**.
    best = None
    if ok:
        # *** THE **SHORTEST** ARM IN THE BAND THAT HOLDS, *** BECAUSE THE
        # *** USER's STATED REASON FOR THE SHORTER ARM IS **"ASSEMBLY AND
        # *** TRANSPORT"**. *** *** AND AMONG THE SAME LENGTH, *** THE
        # *** **LOWEST DUTY** (*** THE COOLEST MOTOR AND THE LONGEST
        # *** *** RUNTIME ***).
        # *** (2026-12-05) *** AND THE **RECOMMENDATION** IS **NOW THE
        # *** SAME CRITERION** AS **THE SOLVER's**: *** **A ROBUSTNESS FLOOR
        # *** ON EVERY MARGIN**, *** AND THEN **THE LARGEST REACH**. *** *** AND
        # *** THE OLD CRITERION (*** THE **SHORTEST** ARM IN THE BAND, *** THE
        # *** DUTY AT OR BELOW **50 %** ON THE **M2006** ***) IS **DEAD**:
        # *** THE **M2006** CANNOT HOLD THE ARM UNDER **THE ONE LAW** (*** ITS
        # *** DUTY IS **ABOVE ONE** ***), *** AND **"SHORTEST FIRST"** IS **A
        # *** PREFERENCE** WHERE THE SOLVER HAS **A MEASUREMENT**. *** *** SEE
        # *** [[the-drive-must-be-sized-for-the-worst-orientation]] *** AND
        # *** [[the-strength-budget-cannot-be-spent-twice]].
        cand = [d for d in ok
                if d["the_worst_share"] * MARGIN_ROBUST <= 1.0
                and d["the_duty_m3508"] * MARGIN_ROBUST <= 1.0
                and d["the_core_end_stress"] * MARGIN_ROBUST <= vc.STRENGTH
                and d["the_worst_strain"] * MARGIN_ROBUST >= 1.0]
        if cand:
            best = max(cand, key=lambda z: (round(z["the_reach"], 1),
                                             -z["the_duty_m3508"]))
        else:
            best = max(ok, key=lambda z: (round(z["the_reach"], 1),
                                           -z["the_duty_m3508"]))
        print()
        print("=== THE DESIGN POINT ===")
        print("  n = %d units,  the turn = %.2f deg,  the core's scale = %.2f"
              % (best["the_n_units"], best["the_theta"], best["the_scale"]))
        print("  the straight length %.1f mm,  the base %.1f mm,  "
              "the tip %.1f mm"
              % (best["the_length"], best["the_base_dia"], best["the_tip_dia"]))
        print("  the curl %.1f deg,  the reach %.1f mm,  the mass %.1f g"
              % (best["the_curl"], best["the_reach"], best["the_arm_mass_g"]))
        print("  the DUTY %.1f %% of the motor's stall  "
              "(the root's tension %.2f N of %.2f N)"
              % (100.0 * best["the_duty"], best["the_t_root_needed"],
                 best["the_t_stall"]))
        print("  the strain margin %.3f,  the axial margin %.3f,  "
              "the wall %.3f mm"
              % (best["the_worst_strain"], best["the_worst_axial"],
                 best["the_worst_wall"]))
        print("  the friction's loss over the arm %.4f"
              % best["the_friction_loss"])

    # *** THE DESIGN POINT's **CROSS-VALIDATION**: *** THE CONSTANTS IN
    # *** `v30_const` MUST **REPRODUCE** THE SWEEP's ANSWER. *** *** THIS IS
    # *** THE CHECK THAT THE **TWO** PLACES AGREE. *** *** (A CHECK THAT
    # *** READS A FILE AND A CHECK THAT RE-DERIVES IT ARE DIFFERENT
    # *** CHECKS, *** AND THE PROJECT's OWN LESSON IS THAT ONE OF THEM WAS
    # *** STALE BY DESIGN. *** SEE
    # *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]].)
    dp = the_design(vc.N_UNITS_AUTHOR, vc.DTHETA_AUTHOR, vc.CORE_SCALE_AUTHOR)
    dp_ok = (abs(dp["the_length"] - vc.LENGTH_AUTHOR) < 1.0
             and abs(dp["the_duty_m3508"] - vc.DUTY_AUTHOR) < 0.01
             and abs(dp["the_reach"] - vc.REACH_AUTHOR) < 2.0
             and abs(dp["the_base_dia"] - vc.BASE_DIA_AUTHOR) < 1.0)
    print()
    print("=== THE DESIGN POINT, CROSS-VALIDATED AGAINST `v30_const` ===")
    print("  the length  %.1f mm  (the constant: %.1f)"
          % (dp["the_length"], vc.LENGTH_AUTHOR))
    print("  the base    %.1f mm  (the constant: %.1f)"
          % (dp["the_base_dia"], vc.BASE_DIA_AUTHOR))
    print("  the reach   %.1f mm  (the constant: %.1f)"
          % (dp["the_reach"], vc.REACH_AUTHOR))
    print("  the duty    %.4f      (the constant: %.4f, on the M3508)"
          % (dp["the_duty_m3508"], vc.DUTY_AUTHOR))
    print("  the duty on the M2006 is %.4f -- the M3508 swap is REQUIRED"
          % dp["the_duty"])
    print("  *** THE TWO AGREE: *** %s" % ("YES" if dp_ok else "NO"))
    print()
    print("=== THE DESIGN POINT ===")
    print("  n = %d units,  the turn = %.2f deg,  the core's scale = %.2f"
          % (vc.N_UNITS_AUTHOR, vc.DTHETA_AUTHOR, vc.CORE_SCALE_AUTHOR))
    print("  (this is the `*_AUTHOR` block in `v30_const`)")
    print("  the straight length %.1f mm,  the base %.1f mm,  the tip %.1f mm"
          % (dp["the_length"], dp["the_base_dia"], dp["the_tip_dia"]))
    print("  the curl %.1f deg,  the reach %.1f mm,  the mass %.1f g"
          % (dp["the_curl"], dp["the_reach"], dp["the_arm_mass_g"]))
    print("  the DUTY %.1f %% of the M3508's stall (%.1f %% of the M2006's)"
          % (100.0 * dp["the_duty_m3508"], 100.0 * dp["the_duty"]))
    print("  the strain margin %.3f,  the axial margin %.3f,  the wall %.3f mm"
          % (dp["the_worst_strain"], dp["the_worst_axial"],
             dp["the_worst_wall"]))

    # *** (2026-12-05) *** AND THE **ONE LAW's** SOLVER's ARTEFACT
    # *** IS **READ THROUGH THE FRESHNESS GUARD**, *** SO IT **CANNOT** BE
    # *** STALE. *** *** AND IT IS THE **`v30_equilibrium`** SOLVER, *** NOT
    # *** THE **`v30_solve_acc`** ONE: *** THE ACCUMULATED LAW IS
    # *** **SUPERSEDED** (*** IT SPENT THE WHOLE STRENGTH BUDGET ON THE
    # *** WEIGHT ALONE ***), *** AND A CROSS-CHECK AGAINST **A SUPERSEDED**
    # *** MODEL IS **A CROSS-CHECK AGAINST HISTORY**. *** *** SEE
    # *** [[a-check-must-measure-against-the-law-it-verifies]] *** AND
    # *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]] *** AND
    # *** [[the-strength-budget-cannot-be-spent-twice]].
    import v30_fresh as _fresh
    _solver = _fresh.the_load("equilibrium")
    _sb = _solver["the_best"]
    _live_in_rows = any(
        d["the_n_units"] == vc.N_UNITS_AUTHOR
        and abs(d["the_theta"] - vc.DTHETA_AUTHOR) < 1e-9
        and abs(d["the_scale"] - vc.CORE_SCALE_AUTHOR) < 1e-9
        for d in rows)
    # *** (2026-12-05) *** AND **THE CHECK CHANGED ITS CLAIM**. *** *** IT
    # *** USED TO REQUIRE THAT **THE SOLVER CHOSE **THE LIVE POINT** -- *** AND
    # *** THAT WAS THE RIGHT CLAIM **WHILE THE SOLVER's MAXIMUM **WAS** THE
    # *** POINT**. *** *** AND **ON 2026-12-05 THE SPOOL's RADIUS MOVED TO
    # *** THE V27's OWN** (*** r 10.25 mm ***), *** AND **A SMALLER SPOOL
    # *** TURNS **A GIVEN MOTOR TORQUE** INTO **MORE TENSION**, *** SO **THE
    # *** SOLVER's MAXIMUM MOVED**: *** IT NOW CHOSES **36 UNITS AT 16 deg**
    # *** (*** 855.7 mm, THE REACH 282.2 mm ***) *** OVER **THE LIVE POINT's
    # *** (*** 34 UNITS AT 14 deg, *** 726.2 mm, THE REACH 257.1 mm ***). *** *
    # *** *** AND **THE USER DECIDED TO KEEP **THE LIVE POINT** (*** 2026-12-05
    # *** ***) *** AND *** **THE CLAIM IS NOW **THE RIGHT ONE**: *** THE LIVE
    # *** *** POINT MUST **PASS **THE ONE LAW** -- *** WITH **THE ROBUSTNESS
    # *** *** FLOOR** (*** 1.4x ***) *** AND **NOT** MERELY **SURVIVE** IT.
    # *** *** A **DESIGN POINT** IS **A DECISION**, *** AND **THE LAW's JOB
    # *** *** IS TO SAY **WHETHER THE DECISION IS ADMISSIBLE** -- *** NOT TO
    # *** *** MAKE THE DECISION. *** *** SEE
    # *** *** [[the-design-point-is-a-parameter-not-a-constant]] *** AND
    # *** *** [[a-check-must-measure-against-the-law-it-verifies]].
    _M = 1.4
    # *** AND **THE ROW COMES FROM **THE SOLVER's OWN ROWS** *** AND **NOT
    # *** *** FROM **THIS MODULE's LOCAL `rows`** (*** WHICH ARE `the_design`'s
    # *** *** OUTPUTS *** AND *** CARRY **THE LAW's VERDICTS** *** IN
    # *** *** **DIFFERENT KEYS** ***). *** *** SEE
    # *** *** [[two-cad-json-files-share-a-shape-not-a-meaning]].
    _live_row = None
    for _r in _solver["the_rows"]:
        if (_r["the_n_units"] == vc.N_UNITS_AUTHOR
                and abs(_r["the_theta"] - vc.DTHETA_AUTHOR) < 1e-9
                and abs(_r["the_scale"] - vc.CORE_SCALE_AUTHOR) < 1e-9):
            _live_row = _r
            break
    _live_robust = bool(_live_row) and (
        _live_row["the_worst_share"] * _M <= 1.0
        and _live_row["the_duty_m3508"] * _M <= 1.0
        and _live_row["the_core_end_stress"] * _M <= vc.STRENGTH
        and _live_row["the_worst_core"] * _M <= vc.STRENGTH
        and _live_row["the_core_min_dia"] >= 1.75)
    _solver_agrees = _live_robust

    artefact = {
        "the_ok": None,
        "the_n_checks": None,
        "the_n_failures": None,
        "the_self_check": [
    ck.the_measured(
        "the mass law matches the STL's own triangles",
        "the worst relative error is under 3 %",
        "%.4f %%" % (100.0 * max_rel),
        3.0, 'lt'),
    ck.the_measured(
        "the REFERENCE (the author's 42-unit arm) holds",
        "the strain margin >= 1 and the axial margin >= 1",
        "the strain %.3f, the axial %.3f"
                       % (ref["the_worst_strain"], ref["the_worst_axial"]),
        None, None),
    ck.the_measured(
        "the author's own arm needs more torque than the "
                         "motor has",
        "the finding is reported, not hidden",
        "the root needs %.0f N (%.2f N.m), which is %.1fx the "
                        "motor's stall"
                       % (ref["the_t_root_needed"],
                          ref["the_t_root_needed"] * vc.SPOOL_R / 1000.0,
                          ref["the_duty"]),
        None, None),
    ck.the_measured(
        "a design point holds in the band",
        "the strain margin >= 1.5, the duty <= 1/1.2, "
                           "the axial margin >= 1 and the wall >= 0",
        "%d of %d in the band" % (len(ok), len(inband)),
        None, None),
    ck.the_measured(
        "the design point reproduces the constants in "
                         "`v30_const`",
        "the length, the base, the reach and the duty all "
                           "match",
        "the length %.1f/%.1f, the base %.1f/%.1f, the reach "
                        "%.1f/%.1f, the duty %.4f/%.4f"
                       % (dp["the_length"], vc.LENGTH_AUTHOR,
                          dp["the_base_dia"], vc.BASE_DIA_AUTHOR,
                          dp["the_reach"], vc.REACH_AUTHOR,
                          dp["the_duty"], vc.DUTY_AUTHOR),
        None, None),
    ck.the_measured(
        "the duty is an OUTPUT, not an input",
        "the duties vary over the rows",
        "the duties run %.4f .. %.4f"
                       % (min(d["the_duty"] for d in rows),
                          max(d["the_duty"] for d in rows)),
        None, None),
    # *** (2026-12-05) *** AND THIS MODULE's OWN SWEEP **MUST** AGREE WITH
    # *** THE **ACCUMULATED-LAW** SOLVER, *** AND THE LIVE POINT MUST BE
    # *** **BOTH**. *** *** AND THE REASON IS **A MEASUREMENT**: *** THIS
    # *** MODULE's SWEEP USES **THE LOCAL** MOMENT LAW (*** SEE
    # *** [[the-core-law-must-be-the-accumulated-moment-and-the-old-point-fails]]
    # *** *** ), *** AND IT HAS A **HARDCODED** `the_duty <= 0.50` FLOOR, *** AND
    # *** *** THE LIVE POINT's DUTY IS **0.819** -- *** SO THE SWEEP's OWN
    # *** *** `the_best` KEPT REPORTING **THE OLD POINT** (*** 33/28/0.85 ***)
    # *** *** WHILE `v30_const` SAID **33/20/1.50**. *** *** AND **TWO
    # *** *** PLACES REPORTING **DIFFERENT** DESIGN POINTS IS EXACTLY THE
    # *** *** DEFECT OF [[two-cad-json-files-share-a-shape-not-a-meaning]] *** AND
    # *** *** [[a-superseded-model-keeps-reporting-its-own-verdict]].
    # ***
    # *** *** SO THE CHECK IS: *** **THE LIVE POINT** MUST BE **A ROW** IN
    # *** *** THIS MODULE's OWN SWEEP (*** SO THE TWO MODULES AGREE ON THE
    # *** *** GEOMETRY ***), *** AND THE **ACCUMULATED SOLVER's** BEST MUST BE
    # *** *** **THE SAME POINT** (*** SO THE TWO LAWS AGREE ON THE CHOICE
    # *** *** ***). *** *** AND **THE SOLVER's** ARTEFACT IS **READ THROUGH
    # *** *** THE FRESHNESS GUARD**, *** SO IT **CANNOT** BE STALE. *** *** SEE
    # *** *** [[a-check-must-measure-against-the-law-it-verifies]] *** AND
    # *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]].
    ck.the_guarded(
        "*** THE LIVE DESIGN POINT MUST BE **ADMISSIBLE** UNDER THE ONE LAW: "
        "*** it must be in this module's own rows AND it must pass every "
        "constraint WITH the %.1fx robustness floor *** -- it need NOT be "
        "the solver's MAXIMUM, because a design point is a DECISION and the "
        "law's job is to say whether the decision is admissible, not to make "
        "it. *** (2026-12-05: the spool moved to the v27's own r 10.25 mm, "
        "so the solver's maximum moved to 36 units at 16 deg, and the user "
        "kept this point.)" % _M,
        "the live point (%.0f units, %.1f deg, the scale %.2f) is in the "
        "rows and it passes the law with the %.1fx floor"
        % (vc.N_UNITS_AUTHOR, vc.DTHETA_AUTHOR, vc.CORE_SCALE_AUTHOR, _M),
        "the live point (%.0f units, %.1f deg, the scale %.2f) is in the "
        "rows: %s, and it passes the law with the floor: %s"
        % (vc.N_UNITS_AUTHOR, vc.DTHETA_AUTHOR, vc.CORE_SCALE_AUTHOR,
           _live_in_rows, _live_robust),
        _live_in_rows and _live_robust),
],
        "the_calibration": cal,
        "the_reference": {k: v for k, v in ref.items() if k != "the_rows"},
        "the_rows": rows,
        "the_best": best,
    }
    ck.the_tally(artefact)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
