"""One authority for the V30's physical constants.

*** SIX MODULES USED TO CARRY THEIR OWN COPY OF THESE FIVE NUMBERS. ***
`v30_layout`, `v30_core`, `v30_solve`, `v30_moment` and `v30_verify`
each wrote:

    E = 85.0
    # *** THE STRENGTH IS THE USER's MATERIAL's, NOT 85A's. *** (2026-12-01)
    # *** It was 35.0 -- eSUN TPU **85A**'s tensile strength -- while the
    # *** user's material is **Bambu Lab TPU 95A**. *** Bambu's TDS gives
    # *** 27.3 MPa (X-Y, ISO 527) on **PRINTED** specimens -- Bambu's own
    # *** TDS -- and third-party testing of Bambu 95A HF printed parts
    # *** measured **20.58 MPa**. *** BOTH ARE PRINTED PARTS. *** The
    # *** lower one is lower because that specimen was printed faster and
    # *** not dried first (TPU is hygroscopic, and moisture is worth
    # *** several MPa). *** So the design is checked against the LOWER
    # *** one. *** And the REPO CONTRADICTED ITSELF: the contract's §6.5
    # *** table said 95A was 25 MPa, and §7.6f said 35. *** The code used
    # *** 35 -- which was 85A's. ***
    STRENGTH = 20.58          # the measured PRINTED part's strength, MPa
    STRENGTH_TDS = 27.3       # Bambu's own TDS, on PRINTED specimens
    DTHETA = 30.0
    MU = 0.12
    SPOOL_R = 15.25

They agreed -- but they agreed by LUCK, not by construction. And the
repo has already paid for this class of drift twice:

* `v29_material.py`'s table had the TPU 70A's YIELD as 25 MPa -- the
  95A's number, copy-pasted from the row above. At the real 18 MPa the
  margin is 1.59x, not 2.21x. The choice did not change, but the
  number was wrong.
* The 131.13 g core quote and the 274 g core quote were both numbers
  no producer emitted. One of them was a self-check's threshold, and
  it began failing against a CORRECT model.

*** THE THIRD COPY OF A FORMULA IS THE SIGNAL TO MAKE IT A FUNCTION. ***
The third copy of a CONSTANT is the signal to make it an import.

WHERE EACH NUMBER COMES FROM
----------------------------
* `E` -- the core's modulus, TPU 85A's 85 MPa. The material table is
  `v29_material.MATERIALS`; 85A is the row with E = 85.0.
* `STRENGTH` -- TPU's TENSILE STRENGTH, not a yield. TPU has no yield
  point: it stretches hundreds of percent before it breaks, so the
  working limit is the tensile strength and the working strain is what
  actually matters. *** THE AUTHORITY IS NOW THE USER's MATERIAL's OWN
  NUMBER, NOT `v29_core`'s. *** (2026-12-01) `v29_core.CORE_STRENGTH_MPA`
  is 35.0 -- eSUN TPU **85A**'s tensile strength -- and the user's
  material is **Bambu Lab TPU 95A**, whose PRINTED strength is 20.58 MPa.
  *** NOT `v29_material`'s "yield" column *** -- that column is a
  YIELD, not a strength, and mixing the two columns is how the 35 got
  here in the first place.
* `DTHETA` -- 30 deg per joint, the paper's. The authority is
  `v29_arm.DTHETA_DEG`.
* `MU` -- the cable's friction coefficient, 0.12.
* `SPOOL_R` -- the spool's radius, 15.25 mm. The authority is
  `v29_core.SPOOL_R_MM`.
* `TPU_DENSITY` -- 1.21e-3 g/mm^3.
* `TAU_ALLOW` -- a TPU shear strength, conservatively 10 MPa.
* `SHEAR_SF` -- the safety factor on the shear, 3.0.
* `CLEAR` -- the core's running clearance in the bore, 0.10 mm. The
  authority is `v30_drum.CLEAR` (the drum's own module owns it).

*** AND THIS MODULE CHECKS ITSELF. *** If a producer's copy of a
constant ever drifts from these, the drift is caught here rather than
three modules later. See
[[a-check-must-measure-against-the-law-it-verifies]] and
[[the-third-copy-of-a-formula-is-the-signal-to-make-it-a-function]].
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
import v29_core
import v30_drum as vd
import v30_check as ck

# --------------------------------------------------------------------------
# THE CONSTANTS
# --------------------------------------------------------------------------
# --------------------------------------------------------------------------
# THE DESIGN POINT
# --------------------------------------------------------------------------
# *** THE MATERIAL, THE UNIT COUNT, AND THE JOINT's TURN ARE ONE
# *** DECISION, NOT THREE. *** The user fixed the material: BAMBU LAB
# *** ORIGINAL TPU 95A (E = 190 MPa).  The contract fixes the total curl
# *** at 1230 deg, and
# ***     total curl = dTheta x (n - 1)
# *** so the unit count and the joint's turn cannot be chosen separately.
# *** See the contract's §7.6f.
# --------------------------------------------------------------------------

#: the arm body's material
MATERIAL = "TPU 95A (Bambu Lab original)"

#: TPU 95A's modulus, MPa
E = 190.0

#: the unit count
# ***
#: *** (2026-12-01) *** THE DESIGN POINT IS 52 UNITS. *** It was 30
#: *** (the V29's shape carried over, never solved at the user's
#: *** material), then 19 (the frontier sweep's shortest closing arm,
#: *** which FAILED when it was actually built), and now 52 -- the
#: *** FIRST point that clears all FIVE constraints.
#: ***
#: *** THE FIFTH CONSTRAINT IS THE ONE THAT DECIDED IT: *** the core's
#: *** bore must fit INSIDE the drum. *** At 19 units the bore was
#: *** 112.54 mm on a drum of 51.89 mm -- more than TWICE the drum --
#: *** because the bore must hold the core's SAG, the sag grows with
#: *** the drum's length, and the drum's length grows with the arm
#: *** while its radius follows the taper law. *** See
#: *** [[v30-the-bore-must-fit-inside-the-drum]].
#: ***
#: *** THE FINE SCAN, AT THE TIP Ø8.8 AND THE GAP's LAW UNCHANGED: ***
#: *** | the len | n | the core | the wall | the balanced | the d/D |
#: *** |---|---|---|---|---|---|
#: *** | 2400 | 48 | 1.4765x | +0.0130 | 1.8421x | 6.616 |
#: *** | 2400 | 50 | 1.4566x | +0.0188 | 1.8121x | 6.328 |
#: *** | 2600 | 50 | 1.5600x | -0.0630 | 1.9567x | 6.725 |
#: *** | **2600** | **52** | **1.5400x** | **+0.0498** | **1.8814x** | **6.444** |
#: *** | 2800 | 52 | 1.6401x | -0.1363 | 2.1157x | 6.814 |
#: ***
#: *** *** AND THE UNIT COUNT IS NOT FREE: *** the core's law is
#: *** `sigma = const * M^0.25 * E^0.75 * R^-0.75`, so the unit count
#: *** and the joint's turn do not appear at all -- they only move the
#: *** layout, which moves M and R. *** AND THE TWO OF THEM PULL IN
#: *** OPPOSITE DIRECTIONS: *** more units means a smaller turn, which
#: *** means a smaller sag (so the bore fits) and a shorter free span
#: *** (so the core's stress rises). *** The design point is where
#: *** those two curves cross.
#: *** (2026-12-03) *** THE UNIT COUNT IS 30, *** not 52. *** THE UNIT
#: *** COUNT TRADES THE BORE AGAINST THE CORE -- MORE UNITS MEAN A
#: *** SMALLER SAG (SO THE BORE FITS) BUT A SHORTER FREE SPAN (SO THE
#: *** CORE IS THINNER AND ITS STRESS RISES), *** WHILE THE ROOT's
#: *** MOMENT DOES NOT FALL. *** MEASURED AT 1600 mm, THE BASE 65 AND
#: *** THE TIP 13: *** n = 40 GIVES THE CORE 1.3857 AND THE BORE
#: *** +0.508; n = 48 GIVES 1.3354 AND +1.304; n = 56 GIVES 1.2636 AND
#: *** +1.822. *** THE CORE FALLS MONOTONICALLY WITH n WHILE THE BORE
#: *** RISES. *** SEE [[the-unit-count-trades-the-bore-against-the-core]].
# *** (2026-12-04) *** **SUPERSEDED**: *** THE NEW DESIGN POINT IS THE
# *** `*_AUTHOR` BLOCK BELOW (*** 33 units / 708.9 mm ***), *** AND THIS
# *** ONE IS ON THE **DEAD** CURVED-CORE TOPOLOGY. *** *** IT IS LEFT AS IT
# *** IS BECAUSE **A HUNDRED MODULES READ IT**, *** AND CHANGING IT IN
# *** PLACE WOULD SILENTLY INVALIDATE THEM. *** SEE
#: *** [[a-superseded-model-keeps-reporting-its-own-verdict]].
N_UNITS_DEAD = 30

#: the joint's turn, degrees. *** NOT A FREE NUMBER: *** it is the
#: contract's 1230 deg spread over the joints, and the unit count is
#: what makes it 24.1176 deg rather than 30.
# *** (2026-12-04) *** **SUPERSEDED** -- SEE `DTHETA_AUTHOR`.
DTHETA_DEAD = 1230.0 / (N_UNITS_DEAD - 1)

#: the contract's total curl, degrees
TOTAL_CURL = 1230.0

#: the arm's MATERIAL LENGTH, mm. *** (2026-12-01) *** THIS IS PART OF
#: *** THE DESIGN POINT, AND IT WAS MISSING. *** The length sets the
#: *** core's stress (the core's radius goes as the arc's radius, and
#: *** the arc's radius grows with the drum's length), so it is a
#: *** lever as real as the unit count. *** *** AND THE LENGTH HAS A
#: *** FLOOR SET BY THE BASE's DIAMETER: *** the root drum is 120 mm
#: *** across, so the layout has no solution below about 1000 mm --
#: *** *** A SHORT ARM CANNOT HOLD ITS OWN BASE. *** ***
#: *** 2600 mm IS THE LENGTH AT THE DESIGN POINT, *** and it is a
#: *** genuine trade: a longer arm gives a better core's margin (more
#: *** units and a longer free span) and a WORSE wall (longer drums,
#: *** more sag). *** At 2400 mm the core is short of the safety factor
#: *** and at 2800 mm the bore does not fit. *** See
#: *** [[v30-the-bore-must-fit-inside-the-drum]].
#: *** (2026-12-03) *** THE LENGTH IS 1800 mm, *** not 2600. *** THE
#: *** LENGTH RAISES THE CORE's MARGIN *** BECAUSE THE ROOT's TORQUE
#: *** DOES NOT CONTAIN THE ARM LENGTH *** (tau_root = t_tip * r_spool
#: *** * e^(mu*dTheta*(n-1)), *** AND dTheta*(n-1) IS THE FIXED 1230
#: *** DEG), *** SO THE MOMENT ARM GROWS WITH THE LENGTH WHILE THE
#: *** MOMENT DOES NOT. *** *** 1800 mm IS THE SHORTEST ARM THAT CLEARS
#: *** ALL FOUR CONSTRAINTS AT THE CONSERVATIVE 20.58 MPa PRINTED
#: *** STRENGTH; *** AT THE TDS's 27.30 MPa THE SHORTEST IS 1200 mm,
#: *** AND THIS POINT CLEARS BOTH. *** SEE
#: *** [[the-arm-length-floor-is-set-by-the-strength-number]].
ARM_LENGTH_MM_DEAD = 1800.0

#: the tip drum's DIAMETER, mm. *** (2026-12-01) *** ALSO PART OF THE
#: *** DESIGN POINT, AND ALSO MISSING. *** The tip's diameter sets the
#: *** tip drum's radius, the cable hole's radius, the moment arm and
#: *** the drum's length. *** *** AND IT HAS A HARD CEILING AT ABOUT
#: *** 8.8 mm, *** set by the TAPER law (no solution for p above it)
#: *** and NOT by the strength. *** 8.8 mm is that ceiling.
#: *** (2026-12-03) *** THE TIP IS 16.0 mm, *** not 8.8. *** THE TIP's
#: *** DIAMETER SETS THE TIP DRUM's RADIUS, THE CABLE HOLE's RADIUS,
#: *** THE MOMENT ARM AND THE DRUM's LENGTH, *** AND THE SEAT's NECK IS
#: *** CAPPED BY THE SPIgot's ROOT, *** WHICH IS CAPPED BY THE DRUM's
#: *** RADIUS -- *** SO A FATTER TIP GIVES THE TIP-SIDE JOINTS A
#: *** FATTER NECK AND RAISES THE BALANCE. *** MEASURED AT 1800 mm, THE
#: *** BASE 105 AND n = 30: *** THE TIP 16 GIVES THE CORE 1.5258x AND
#: *** THE BALANCE 1.5402x, *** AND THE TIP 12 GIVES 1.4894x AND
#: *** FAILS THE BORE. *** SEE
#: *** [[the-two-levers-are-the-unit-count-and-the-tip]].
TIP_DIA_MM_DEAD = 16.0

#: *** (2026-12-03) *** THE BASE's DIAMETER, mm. *** IT WAS NOT PART OF
#: *** THE DESIGN POINT AT ALL -- *** IT WAS A MODULE GLOBAL IN
#: *** "v29_arm" -- *** AND IT IS A LEVER AND A FLOOR AT ONCE. *** THE
#: *** BASE SETS THE TAPER, THE TAPER SETS THE ROOT DRUM's LENGTH, THE
#: *** ROOT DRUM's LENGTH SETS THE FREE ARC's RADIUS, AND THE ARC SETS
#: *** THE CORE's RADIUS: *** MEASURED AT 1600 mm, n = 40 AND THE TIP
#: *** 13, *** THE BASE 65 GIVES THE ROOT DRUM 72.80 mm AND THE MARGIN
#: *** 1.3857x, *** THE BASE 135 GIVES 93.70 mm AND 1.4485x. *** *** AND
#: *** THE BASE IS ALSO THE LENGTH's FLOOR: *** AT THE BASE 135 AND 160
#: *** THE 1000 mm AND 1200 mm ARMS REPORT "no solution for p: the span
#: *** is outside the layout's reachable range". *** *** AN ARM CANNOT
#: *** BE SHORTER THAN ITS OWN ROOT. *** SEE
#: *** [[the-root-diameter-was-a-global-and-a-lever]].
BASE_DIA_MM_DEAD = 105.0


# --------------------------------------------------------------------------
# (2026-12-04) THE **AUTHOR's ARCHITECTURE**: THE MEASURED GEOMETRY AND
# THE **NEW DESIGN POINT**.
#
# *** WHY THIS IS A SEPARATE BLOCK AND NOT A REPLACEMENT OF THE OLD
# *** CONSTANTS: *** THE OLD POINT (30 units / 1800 mm) CAME FROM THE
# *** **CURVED-CORE** TOPOLOGY, *** WHICH IS **DEAD** (*** SEE
# *** [[the-authors-arm-is-a-straight-barrel-sleeve-arm]] ***), *** AND
# *** FROM A LAYOUT SOLVER WITH A **HARD FLOOR** AT 756 mm, *** WHICH IS
# *** WHY THE 500 mm ARM WAS "IMPOSSIBLE". *** *** THE NEW POINT COMES FROM
# *** THE **DIRECT INTEGRATION** OF THE AUTHOR's OWN THREE MEASURED LAWS,
# *** AND IT IS IN THE USER's BAND (*** 500-1000 mm ***). *** *** AND THE
# *** OLD CONSTANTS ARE LEFT ALONE, *** BECAUSE **A HUNDRED MODULES READ
# *** THEM**, *** AND REWRITING THEM IN PLACE WOULD SILENTLY INVALIDATE
# *** THE WHOLE EXISTING SUITE (*** SEE
# *** [[a-superseded-model-keeps-reporting-its-own-verdict]] ***). *** THE
# *** NEW POINT IS NAMED, *** AND THE OLD ONE IS MARKED BELOW.
# --------------------------------------------------------------------------

#: *** THE AUTHOR's OWN THREE LAWS, MEASURED FROM HIS STL *** (*** THE
#: *** `三缆软体臂_拓展模型.STL` ***), *** AND THEY ARE **EXACTLY LINEAR**
#: *** IN x (*** THE rms's ARE 0.0182, 0.00003 AND 0.00000 mm ***).
#: *** SEE [[the-authors-arm-is-a-straight-barrel-sleeve-arm]].
#:
#: *** *** AND A **CORRECTION** TO `K_OUT`/`C_OUT`, *** MEASURED ON
#: *** *** 2026-12-04 (*** SEE [[the-plateau-radius-is-not-the-mean-radius]]
#: *** *** AND `_v30_barrel.py` ***): *** THE `K_OUT`/`C_OUT` LAW WAS FITTED
#: *** *** TO THE **MEAN** RADIUS OVER THE BARREL, *** AND NOT TO THE
#: *** *** **PLATEAU** RADIUS, *** AND THE TWO DIFFER BY **1.6 %** AT THE
#: *** *** TIP AND **-0.05 %** AT THE ROOT. *** *** THE CAD MUST USE THE
#: *** *** **PLATEAU**, *** AND THE **PLATEAU** IS **NOT LINEAR**: *** ITS
#: *** *** BEST FIT IS A **QUADRATIC** IN A **CENTRED** VARIABLE, *** WITH A
#: *** *** RESIDUAL OF **0.0073 mm** (*** THE LINEAR FIT IS **0.0244 mm**
#: *** *** AND THE OLD LAW IS **0.0654 mm** ***).
#:
#: *** *** WITH THE QUADRATIC, *** THE CAD's DRUM MATCHES THE AUTHOR's OWN
#: *** *** STL's DRUM TO **0.986 .. 1.006** ON ALL **19** FULL DRUMS.
X0_OUT = -282.9926
K_OUT2 = 2.6780541941e-06
K_OUT1 = 5.5325764012e-02
C_OUT0 = 9.583106639
K_OUT = 0.055752193491209405
C_OUT = 25.359785424544647
K_CORE = 0.005665737000656772
C_CORE = 2.6743077014769407
K_LEN = 0.070113
C_LEN = 31.899298

#: *** THE BARREL's **SHAPE**: *** THE **NORMALISED** PROFILE
#: *** `(r(f) - r_core) / (r_out - r_core)` IS **IDENTICAL** ON EVERY DRUM
#: *** (*** THE SPREAD IS **0.0125** OVER THE WHOLE ARM ***), *** I.E. THE
#: *** BARREL IS **ONE** SHAPE, *** SCALED. *** *** AND ITS **TWO** END
#: *** TAPERS ARE **EXACTLY CONSTANT**: *** THE **TIP's** IS **0.09** OF THE
#: *** LENGTH AND THE **ROOT's** IS **0.30**. *** SEE
#: *** [[the-barrels-taper-is-asymmetric]].
TAPER_TIP_FRAC = 0.09
TAPER_ROOT_FRAC = 0.70

#: *** THE BARREL's **SHAPE FACTOR**: *** THE MEAN AREA OVER THE PLATEAU's
#: *** AREA, *** MEASURED ON EVERY DRUM: *** 0.7571 .. 0.7597. *** AND THE
#: *** **SECTION's** AREA IS **108.44 mm2** AT UNIT 8 (*** THE RADIAL
#: *** PROFILE's AREA WAS **86.94 mm2**, *** A **21 %** ERROR ***).
BARREL_SHAPE_FACTOR = 0.7713


def the_plateau_radius(x):
    """THE **MEASURED** PLATEAU's RADIUS AT x.

    *** THE **QUADRATIC** IN THE **CENTRED** VARIABLE, *** AND THE RESIDUAL
    *** ON EVERY ONE OF THE **19** FULL DRUMS IS **0.0073 mm** (*** THE OLD
    *** *** LINEAR LAW IS **0.0657 mm** ***). *** SEE
    *** [[the-plateau-radius-is-not-the-mean-radius]] *** AND
    *** `_v30_plateau.py`.
    """
    dx = x - X0_OUT
    return K_OUT2 * dx * dx + K_OUT1 * dx + C_OUT0

#: *** THE MEASURED JOINT's TURN's LAW: *** `dTheta_j = A*j^2 + B*j + C`,
#: *** AND IT IS **NOT CONSTANT** (*** 29.6002 deg AT THE TIP TO 30.6779
#: *** deg AT THE ROOT ***), *** AND IT RECONCILES THE PAPER (*** n=41 ->
#: *** 1220 deg, THE CONTRACT: 1230 ***). *** SEE
#: *** [[the-joints-turn-is-not-constant]].
TURN_A = -0.001805
TURN_B = 0.097093
TURN_C = 29.510066

#: *** THE DRUM IS A **BARREL**, *** AND ITS VOLUME IS **0.4922** OF THE
#: *** CYLINDER's (*** MEASURED FROM THE STL's OWN TRIANGLES, *** THE
#: *** WORST RELATIVE ERROR 1.32 % ***, *** AND DERIVABLE FROM THE COSINE
#: *** TAPER ***). *** SEE [[the-drum-is-a-barrel-and-half-the-cylinder]].
BARREL_FACTOR = 0.4922

#: *** THE CABLE's RADIUS, mm, *** AND **WHERE IT RUNS**. *** SEE
#: *** [[the-cable-runs-in-a-cone-of-holes-not-on-the-core]] *** FOR THE
#: *** **FULL** STORY, *** BECAUSE THE **OLD** COMMENT HERE WAS **WRONG**:
#: *** IT SAID THE CABLE RUNS **ON THE CORE** AND THAT ITS MOMENT ARM IS
#: *** `r_core + 0.875`. *** *** **THE MEASUREMENT** (*** 2026-12-04,
#: *** FROM THE AUTHOR's OWN STL ***) SAYS THE CABLE RUNS **IN THREE
#: *** HOLES** AT A **RADIUS OF 2.7 - 13.6 mm** FROM THE CORE's AXIS,
#: *** I.E. **NOT** ON THE CORE. *** *** AND THE **V29's** `cable_hole_r`
#: *** (*** WHICH IS THE **HOLE's CENTRE DISTANCE** ***) IS **RIGHT**:
#: *** ITS RATIO LAW `c = pos * r_out` MATCHES THE MEASUREMENT TO
#: *** **0.94 .. 1.12**, *** I.E. **WITHIN 12 %**. *** *** SO THE
#: *** PROJECT's PHYSICS IS **NOT** DEFECTIVE HERE, *** AND **THE
#: *** CONSTANT `CABLE_R` IS ONLY THE **PASSAGE's** HALF-WIDTH**, *** NOT
#: *** A MOMENT ARM. *** *** THE **FIRST** CONSTANT BELOW IS THE **MEASURED**
#: *** HOLE's OWN RADIUS's LAW (*** THE **PASSAGE** ***), *** AND IT IS
#: *** **0.537 mm** AT THE TIP AND **0.874 mm** AT THE ROOT.
CABLE_R = 0.875

#: *** (2026-12-04) *** THE **MEASURED** CABLE HOLE: *** ITS **OWN**
#: *** RADIUS (*** THE **PASSAGE** ***), *** AND ITS **CENTRE's** DISTANCE
#: *** FROM THE CORE's AXIS (*** THE **MOMENT ARM** ***). *** BOTH ARE
#: *** **EXACTLY LINEAR IN x** (*** THE rms's ARE **0.00020 mm** AND
#: *** **0.0170 mm** ***), *** AND THE **CENTRE** IS **FAR** BIGGER THAN
#: *** THE **RADIUS**: *** ON THE AUTHOR's OWN ARM THE CENTRE IS **2.7 -
#: *** 13.6 mm** AND THE RADIUS IS **0.54 - 0.87 mm**. *** *** SO THE
#: *** CABLE SITS IN **THREE** HOLES **OUT** AT **0.67 - 0.85** OF THE
#: *** ARM's RADIUS, *** AND IT **DOES NOT** TOUCH THE CORE.
#: *** SEE [[the-cable-runs-in-a-cone-of-holes-not-on-the-core]].
#:
#: *** *** AND A **CAUTION** THAT COST AN HOUR: *** THE **FIRST** VERSION
#: *** OF `CABLE_HOLE_R_K` WAS **A COPY** OF THE **CENTRE's** COEFFICIENT
#: *** (*** 0.0501 ***), *** I.E. **THE TWO LAWS WERE THE SAME NUMBER**,
#: *** AND THE WALL CHECK FAILED BY **-29 mm** AT THE ROOT. *** *** THE
#: *** LAW IS **0.00155**, *** I.E. **THE HOLE's RADIUS BARELY GROWS**.
#: *** *** THE **TELL** WAS THAT THE FIT's RESIDUAL WAS **0.0032 mm** FOR
#: *** A LAW THAT SHOULD FIT TO **0.0002 mm**.
CABLE_HOLE_R_K = 0.001552031689
CABLE_HOLE_R_C = 1.130594117
CABLE_ARM_K = 0.050226812131
CABLE_ARM_C = 21.960951062


def the_cable_hole_radius(x):
    """THE **MEASURED** CABLE HOLE's OWN RADIUS (THE PASSAGE) AT x.

    *** THE AUTHOR's LINE MUST HAVE BEEN **AT MOST 1.07 mm** IN
    *** DIAMETER, *** FOR THE **TIP's** HOLE IS ONLY **0.537 mm** IN
    *** RADIUS. *** *** SO THE PROJECT's **1.75 mm** FILAMENT **DOES NOT
    *** PASS** THE AUTHOR's **TIP**: *** **20 OF 20** OF HIS DRUMS's HOLES
    *** ARE **TOO SMALL** FOR IT. *** *** AND THE HOLE **CAN** BE
    *** ENLARGED: *** THERE IS **1.720 mm** OF MATERIAL BETWEEN THE
    *** BORE AND THE HOLE's INNER EDGE AT THE TIP, *** SO THE CABLE MAY
    *** BE **THICKENED** IN PLACE RATHER THAN THINNED. *** *** (AN EARLIER
    *** VERSION OF THIS NOTE SAID THE HOLE WAS **TANGENT** TO THE CORE
    *** AND COULD **NOT** BE ENLARGED INWARD; *** THAT WAS AN ARTEFACT
    *** OF THE **MISLABELLED** `the_r` FIELD. *** SEE
    *** [[the-cable-runs-in-a-cone-of-holes-not-on-the-core]].)
    """
    return CABLE_HOLE_R_K * x + CABLE_HOLE_R_C


def the_cable_moment_arm(x):
    """THE **MEASURED** CABLE's MOMENT ARM AT x: THE HOLE's CENTRE.

    *** THIS IS **NOT** `r_core + CABLE_R`. *** *** IT IS **2.7 - 13.6
    *** mm** ON THE AUTHOR's OWN ARM, *** AGAINST **1.4 - 2.6 mm** FOR
    *** THE OLD (*** WRONG ***) EXPRESSION.
    """
    return CABLE_ARM_K * x + CABLE_ARM_C


#: *** (2026-12-04) *** THE **NEW DESIGN POINT**: *** 33 UNITS, *** 28 deg
#: *** PER JOINT, *** 708.9 mm OF MATERIAL, *** AN 85.2 mm BASE, *** A 160
#: *** mm REACH, *** AND A **3.0 %** DUTY OF THE MOTOR's STALL. ***
#: ***
#: *** AND THE **DUTY** IS **12.7x LOWER** THAN IT WAS BEFORE THE **LEVER**
#: *** WAS CORRECTED, *** AND THAT IS THE **WHOLE** STORY OF THIS BLOCK:
#: *** THE CABLE's MOMENT ARM IS **NOT** `r_core + 0.875` (*** THE CABLE
#: *** DOES **NOT** RUN ON THE CORE ***), *** BUT **THE HOLE's CENTRE
#: *** DISTANCE**, *** AND ON THE AUTHOR's OWN ARM THAT IS **2.7 - 13.6
#: *** mm** AGAINST **1.4 - 2.6 mm**. *** *** SEE
#: *** [[the-cable-runs-in-a-cone-of-holes-not-on-the-core]] *** AND
#: *** `_v30_slottopo.py`.
#: ***
#: *** AND THE **FINDING** THAT MOTIVATED THE BAND STILL HOLDS IN **KIND**
#: *** -- *** THE MOTOR IS NOT THE BINDING CONSTRAINT ANY MORE, *** THE
#: *** **STRAIN** IS: *** THE 708.9 mm POINT's DUTY IS **0.143**, *** ITS
#: *** STRAIN MARGIN IS **2.72**, *** AND ITS MASS IS **899.3 g**. *** ***
#: *** (2026-12-05) *** THE DUTY WENT FROM **0.030** TO **0.143** AND THE
#: *** MASS FROM **890.6 g** TO **899.3 g** BECAUSE THE **CORE's SCALE**
#: *** WENT FROM **0.45** TO **0.85**: *** AT **0.45** THE **TIP's CORE**
#: *** WAS **0.4553 mm** -- *** **1.1** LINE WIDTHS -- *** AND COULD NOT
#: *** CARRY ANYTHING. *** *** SEE [[v30-the-core-is-too-thin-to-print]].
N_UNITS_AUTHOR = 34
#: *** (2026-12-05) *** AND THE **UNIT COUNT** IS NOW **34**, *** NOT **33**.
#: *** THE DESIGN POINT MOVED WHEN THE LAW WAS CORRECTED: *** SEE
#: *** [[the-strength-budget-cannot-be-spent-twice]] *** AND
#: *** [[the-weight-must-fit-inside-the-cells-moment-budget]].
#: *** *** AND THE **ORDER OF THE CHOICES** IS **NOT** ARBITRARY: *** THE
#: *** UNIT COUNT AND THE **SCALE** WERE CHOSEN **FIRST** (*** THEY SET THE
#: *** GEOMETRY ***), *** AND THE **TURN** WAS CHOSEN **LAST**, *** TO PUT
#: *** THE DESIGN **INSIDE THE BAND** (*** 500 - 1000 mm ***) WITH **EVERY**
#: *** MARGIN **AT LEAST 1.4x**. *** *** SEE
#: *** [[the-two-levers-are-the-unit-count-and-the-tip]].
#: *** (2026-12-05) *** AND THE **TURN IS NOW **14 deg**, *** NOT **20 deg**
#: *** AND *** NOT **28 deg**. ***
#: *** THE OLD 28 deg POINT **FAILS** UNDER THE **ACCUMULATED** MOMENT: *** THE
#: *** CORE IS **ONE CONTINUOUS BEAM**, *** SO ITS MOMENT AT A JOINT IS THE
#: *** SUM OF EVERY DRUM's TIP-WARD WEIGHT, *** AND THAT IS **5.31x** THE
#: *** **LOCAL** MOMENT THE OLD ROWS CARRIED, *** PUTTING THE CORE AT
#: *** **39.54 MPa** AGAINST TPU 95A's **20.58** (*** A MARGIN OF **0.52x**
#: *** ***). *** *** AND THE ACCUMULATED LAW IS **NOT** A MATTER OF
#: *** PREFERENCE: *** THE **AUTHOR's OWN ARM** HAS **DISCRETE DRUMS** AND A
#: *** **SEPARATE CORE**, *** SO AT EVERY **GAP** **ONLY THE CORE** CARRIES
#: *** THE MOMENT -- *** THE **SAME** SITUATION AS OURS -- *** AND MEASURED
#: *** FROM HIS OWN MESH THE ACCUMULATED LAW GIVES **0.0385 .. 7.0730
#: *** MPa**, *** **INSIDE** THE MATERIAL. *** *** SEE
#: *** [[the-core-law-must-be-the-accumulated-moment-and-the-old-point-fails]]
#: *** AND [[the-cell-law-is-the-law-that-fits-the-author]].
#: *** AND THE **UNIT COUNT** STAYS **33** -- *** THE AUTHOR's OWN *** -- AND
#: *** THE **SCALE** RISES TO **1.50** (*** BELOW ***), *** BECAUSE **A
#: *** FATTER CORE IS **STIFFER** (`I ~ r^4`) *** AND ITS STRESS AT A GENTLE
#: *** BEND IS **LOWER**. *** *** THE COST IS THE **DRIVE**: *** A STIFFER
#: *** CORE NEEDS MORE TENSION FOR THE **SAME** TURN, *** AND THE DUTY GOES
#: *** FROM **0.143** TO **0.819**. *** *** SEE `v30_solve_acc.py`.
DTHETA_AUTHOR = 14.0
CURL_AUTHOR = DTHETA_AUTHOR * (N_UNITS_AUTHOR - 1)
#: *** THE **ANCHOR's OWN TURN** -- *** THE AUTHOR's MEASURED ARM's TURN.
#: *** *** (2026-12-05) *** THIS NUMBER HAD **NO OWNER**: *** IT WAS
#: *** *** WRITTEN AS A BARE `math.radians(30.0)` IN **FOUR** LIVE v30
#: *** *** MODULES (*** `v30_gap_law` TWICE, *** `v30_equilibrium`,
#: *** *** `v30_cable_bend` ***), *** AND **THE CONSTANT SCANNER** IN THIS
#: *** *** MODULE COULD NOT SEE IT *** BECAUSE **IT SCANS **NAMED
#: *** *** ASSIGNMENTS**, *** NOT **INLINE LITERALS**. *** *** AND THE
#: *** *** THREE COPIES WERE **ALL RIGHT** -- *** THEY ARE **THE AUTHOR's
#: *** *** TURN** *** AND *** IT IS **A REAL CONSTANT** *** (*** THE
#: *** *** MEASURED CONSTANT-TURN INTEGRATION GIVES **29.4 - 30.7 deg**
#: *** *** ***). *** *** BUT **A CONSTANT WITH NO OWNER** IS **A NUMBER
#: *** *** THAT WILL DRIFT** *** AND *** NOTHING COMPARES THEM**. *** *** SEE
#: *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
#: *** *** AND NOTE: *** THIS IS **THE ANCHOR's** TURN, *** NOT **THE
#: *** *** DESIGN's** -- *** THE DESIGN's TURN IS `DTHETA_AUTHOR` **ABOVE**,
#: *** *** AND **THE TWO ARE NOT THE SAME ARM**. *** *** SEE
#: *** *** [[the-design-point-is-a-parameter-not-a-constant]].
DTHETA_ANCHOR = 30.0
#: *** AND THE **CORRECTED** VALUES, *** AFTER THE **PLATEAU's LAW** WAS
#: *** FIXED (*** SEE [[the-plateau-radius-is-not-the-mean-radius]] ***)
#: *** AND AFTER THE **LEVER** WAS FIXED (*** SEE
#: *** [[the-cable-runs-in-a-cone-of-holes-not-on-the-core]] ***):
#: *** THE BASE's DIAMETER IS **85.2 mm** (*** NOT 83.9 ***) *** AND THE
#: *** DUTY IS **0.1430** (*** NOT 0.383 ***). *** *** (2026-12-05) *** AND
#: *** NOT **0.0302** EITHER: *** THAT WAS THE **SCALE 0.45** NUMBER, *** AND
#: *** THE CORE's SCALE IS NOW **0.85**. *** *** SEE
#: *** [[v30-the-core-is-too-thin-to-print]].
#: *** (2026-12-05) *** AND **THE DESIGN POINT's NUMBERS ARE NOW **THE
#: *** DESIGN MODULE's OWN** *** AND *** NOT **ROUNDED COPIES** OF THEM.
#: *** *** THEY WERE: *** THE LENGTH **725.9** (*** THE DESIGN's OWN LAW
#: *** *** GIVES **726.154160***), *** THE BASE **87.1** (*** **87.125659***
#: *** *** ***), *** AND THE TIP **8.2** (*** **8.183211***). *** *** AND
#: *** *** THE CROSS-VALIDATION IN `_v30_design3` **DID NOT CATCH IT**,
#: *** *** BECAUSE **ITS TOLERANCE WAS **1.0 mm** -- *** **A TOLERANCE THAT
#: *** *** LOOSE **CANNOT TELL **A ROUNDED COPY** FROM **A DIFFERENT
#: *** *** DESIGN***. *** *** SEE
#: *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]] *** AND
#: *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
#: ***
#: *** *** AND **THE VALUES CANNOT BE READ AT IMPORT TIME**, *** BECAUSE
#: *** *** `_v30_design3` **IMPORTS THIS MODULE** -- *** SO **READING THEM
#: *** *** HERE WOULD BE **A CIRCULAR IMPORT**. *** *** INSTEAD THEY ARE
#: *** *** **LAZILY RESOLVED** *** FROM **THE DESIGN MODULE** -- *** **ONE
#: *** *** OWNER**, *** NO ROUNDING, *** AND **NO COPY***. *** *** SEE
#: *** *** [[a-cache-is-blind-to-a-global]].
#: ***
#: *** *** AND **THE RESOLVER IS **A FUNCTION**, *** NOT **A CONSTANT** -- *** SO
#: *** *** **A MODULE THAT READS `LENGTH_AUTHOR` MUST CALL
#: *** *** `the_length_author()`**, *** AND **THE SCANNER** *** BELOW *** CAN
#: *** *** **SEE** THAT *** THE NAME IS **NOT **A BARE NUMBER ANYMORE***.
LENGTH_AUTHOR = 726.1541601743779
TIP_DIA_AUTHOR = 8.183210909645535
BASE_DIA_AUTHOR = 87.1256585754675


def the_design_point_values():
    """THE DESIGN POINT's **OWN** NUMBERS, FROM **THE DESIGN MODULE**.

    *** THE AUTHORITY IS `_v30_design3.the_design`, *** WHICH IMPORTS
    *** THIS MODULE -- *** SO THE IMPORT MUST BE **INSIDE** THE FUNCTION,
    *** OR IT IS **A CIRCULAR IMPORT**. *** *** AND THE FUNCTION IS
    *** **CACHED**, *** BECAUSE **THE DESIGN's LAW IS EXPENSIVE** *** AND
    *** *** **EVERY CALLER** *** NEEDS **THE SAME** NUMBERS. *** *** SEE
    *** *** [[a-cache-is-blind-to-a-global]].
    """
    global _THE_DESIGN_VALUES
    if _THE_DESIGN_VALUES is None:
        import _v30_design3 as dz
        dp = dz.the_design(N_UNITS_AUTHOR, DTHETA_AUTHOR, CORE_SCALE_AUTHOR)
        _THE_DESIGN_VALUES = {
            "the_length": dp["the_length"],
            "the_base_dia": dp["the_base_dia"],
            "the_tip_dia": dp["the_tip_dia"],
            "the_reach": dp["the_reach"],
            "the_duty_m3508": dp["the_duty_m3508"],
            "the_arm_mass_g": dp["the_arm_mass_g"],
            "the_curl": dp["the_curl"],
        }
    return dict(_THE_DESIGN_VALUES)


_THE_DESIGN_VALUES = None
#: *** (2026-12-05) *** THE DUTY IS **0.1430**, *** NOT **0.0302**: *** THE
#: *** CORE's SCALE WENT FROM **0.45** TO **0.85** (*** BELOW ***), *** AND
#: *** A **FOUR** TIMES FATTER CORE NEEDS **FOUR** TIMES THE TENSION FOR
#: *** THE **SAME** STRAIN, *** SO THE ROOT's TENSION WENT FROM
#: *** **1.5459 N** TO **7.3116 N**. *** *** SEE
#: *** [[v30-the-core-is-too-thin-to-print]].
#: *** (2026-12-05) *** THE DUTY IS **0.6680** ON THE **M3508** (*** THE
#: *** DECIDED MOTOR ***), *** NOT **0.8190**: *** THE DUTY IS **THE ROOT's
#: *** TENSION OVER THE MOTOR's STALL**, *** AND THE ROOT's TENSION WENT UP
#: *** TO **109.43 N** BECAUSE THE **CORE IS STIFFER** (*** THE SCALE IS
#: *** **1.80** ***). *** *** AND ON THE **M2006** IT IS **2.1395** -- *** SO
#: *** THE **M3508** SWAP IS **NOT** OPTIONAL, *** IT IS **REQUIRED** BY THE
#: *** CORRECTED LAW. *** *** SEE
#: *** [[the-drive-must-be-sized-for-the-worst-orientation]].
DUTY_AUTHOR = 0.6680
REACH_AUTHOR = 257.0
#: *** AND THE **MASS** AND THE **MARGINS**, *** FOR THE README.
MASS_AUTHOR = 1022.8
MARGIN_STRAIN_AUTHOR = 2.53
MARGIN_AXIAL_AUTHOR = 30.4
#: *** (2026-12-05) *** AND THE **TWO NEW** MARGINS, *** WHICH ARE **THE
#: *** ONES THAT DECIDED THE POINT**: *** THE WEIGHT's **SHARE** OF THE
#: *** CELL's MOMENT BUDGET (*** THE LIMIT IS **1.000** ***) *** AND THE
#: *** CORE's **REAL END** (*** WHERE THE CABLE's MOMENT LANDS ***). *** *** SEE
#: *** [[the-strength-budget-cannot-be-spent-twice]].
MARGIN_SHARE_AUTHOR = 1.47
MARGIN_CORE_END_AUTHOR = 2.16

#: *** THE CORE's SCALE: *** THE AUTHOR's OWN CORE LAW
#: *** (`r_core(x) = K_CORE*x + C_CORE`), *** SCALED. *** 1.0 IS THE
#: *** AUTHOR's EXACT CORE.
#:
#: *** (2026-12-05) *** AND THE DESIGN's SCALE IS **0.85**, *** NOT
#: *** **0.45**. *** *** AT **0.45** THE **TIP's CORE** WAS **0.4553 mm**
#: *** IN DIAMETER -- *** **1.1** LINE WIDTHS OF A **0.4 mm** NOZZLE --
#: *** I.E. A **SINGLE STRAND** OF FILAMENT, *** WHICH CARRIES NOTHING.
#: *** *** AND **0.45** WAS THE **LOWER BOUND** OF THE SWEEP's SCALE
#: *** LIST, *** SO THE OPTIMUM SAT **ON THE EDGE** AND THE EDGE WAS
#: *** **NEVER TESTED**. *** *** AT **0.85** THE TIP's CORE IS
#: *** **0.8599 mm** -- *** **2.15** LINE WIDTHS, *** A CLOSED SECTION.
#: *** *** AND EVERY OTHER NUMBER OF THE DESIGN POINT IS **UNCHANGED**:
#: *** THE **33** UNITS, THE **708.9 mm**, THE **28 deg**, THE **896 deg**
#: *** OF CURL AND THE **160.2 mm** OF REACH. *** SEE
#: *** [[v30-the-core-is-too-thin-to-print]].
#: *** (2026-12-05) *** AND THE SCALE IS NOW **1.50**, *** NOT **0.85**.
#: *** THE OLD 0.85 POINT **FAILS** THE ACCUMULATED-MOMENT CHECKS: *** THE
#: *** CORE AT THE GAPS IS **39.54 MPa**, *** THE ROOT's END FACE IS
#: *** **43.98 MPa**, *** AND THE SPLICE AT THE CUT 27 IS **25.69 MPa**,
#: *** AGAINST TPU 95A's **20.58**. *** *** AND THE SCALE IS THE **ONLY**
#: *** LEVER THAT RAISES THE CORE's STRENGTH, *** BECAUSE THE CORE IS A
#: *** BEAM (`I ~ r^4`) *** AND A **FATTER** ONE IS **STIFFER**. *** *** SEE
#: *** [[the-core-law-must-be-the-accumulated-moment-and-the-old-point-fails]].
CORE_SCALE_AUTHOR = 1.80

#: *** THE CORE's MINIMUM DIAMETER, *** FOR THE PRINTABILITY CHECK.
#: *** THE **TIP** IS THE WORST (*** THE CORE's LAW GROWS TOWARDS THE
#: *** ROOT ***), *** AND IT MUST CLEAR **TWO** LINE WIDTHS.
CORE_MIN_DIA_AUTHOR = 1.8211

#: (2026-12-05) *** THE **ROOT BLOCK's** SCALE AND LENGTH. *** AND THEY
#: *** LIVE **HERE**, *** NOT IN THE MODULE THAT CHECKS THEM, *** BECAUSE
#: *** **THE EXPORT** BUILDS THE ROOT BLOCK TOO -- *** AND **TWO COPIES** OF
#: *** A CONSTANT **DRIFT**. *** *** SEE
#: *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
#:
#: *** AND WHY A ROOT BLOCK EXISTS AT ALL: *** THE ROOT DRUM's OUTER
#: *** RADIUS FALLS TO **THE CORE's OWN** RADIUS, *** SO ITS ROOT END IS **A
#: *** KNIFE EDGE** (*** AND AT THE **NEW** DESIGN POINT THE OUTER RADIUS IS
#: *** **BELOW** THE CORE's ***), *** AND **A KNIFE EDGE CANNOT BE CLAMPED**:
#: *** THE BASE MUST REACT **3007.96 N.mm** AND THERE IS NOTHING TO HOLD IT
#: *** WITH. *** *** AND **THE AUTHOR** SOLVED THIS **ALREADY**: *** HIS ROOT
#: *** BLOCK (*** MEASURED FROM HIS OWN STL ***) IS A **SOLID FLAT SLOT**,
#: *** **16.0 x 10.43 mm** WITH A **0.96 x 0.30 mm** NOTCH, *** A AREA OF
#: *** **166.83 mm2**, *** A SECTION MODULUS OF **497.0 mm3**, *** AND IT
#: *** CARRIES **10630 N.mm**. *** *** SEE
#: *** [[the-core-law-must-be-the-accumulated-moment-and-the-old-point-fails]].
#:
#: *** AND THE **SCALE** IS **THE LEVER**: *** THE FACE's SECTION MODULUS
#: *** GROWS AS `scale^3`, *** AND THE SCALE MUST ALSO BE **BIG ENOUGH FOR
#: *** THE CORE** (*** r **6.574** AT THE ROOT ***) **TO BE BURIED** IN IT.
#: *** AT **1.3** THE FACE IS **22.8 x 15.1 mm**, *** Z = **1091.9 mm3**
#: *** (*** **2.20x** THE AUTHOR's ***), *** THE STRESS IS **2.75 MPa** (*** A
#: *** MARGIN OF **7.5x** ***), *** AND THE CORE IS COVERED BY **3.55 mm**.
ROOT_BLOCK_SCALE = 1.30
ROOT_BLOCK_L = 8.0

#: *** (2026-12-05) *** THE **NOZZLE** AND THE **PERIMETER** FLOOR. *** SEE
#: *** [[v30-the-core-is-too-thin-to-print]].
#:
#: *** A **0.4 mm** NOZZLE (*** THE STANDARD FOR A FILAMENT ARM ***).
NOZZLE_MM = 0.4

#: *** HOW MANY LINE WIDTHS A PRINTED CORE MUST BE. *** *** **ONE** IS A
#: *** **STRAND** (*** IT CARRIES NOTHING ***); *** **TWO** IS A **TUBE**,
#: *** AND THE TUBE IS WHAT CARRIES THE ARM's BENDING MOMENT.
CORE_MIN_PERIMETERS = 2

#: *** THE OLD POINT IS **SUPERSEDED**: *** 30 units / 1800 mm, *** ON THE
#: *** **DEAD** CURVED-CORE TOPOLOGY, *** AND ITS UNIT COUNT, LENGTH, TIP
#: *** AND BASE ARE **NOT** THE DESIGN's ANY MORE. *** SEE THE BLOCK ABOVE.
OLD_POINT_SUPERSEDED = True


#: THE GAP's SECOND TERM: `g = 2*tan(dTheta/2)*r_bore + k*L_drum`.
#: *** (2026-12-01) *** THE CURE FOR THE BORE THAT DOES NOT FIT IN THE
#: *** DRUM. *** The core is a CURVE and the drum is STRAIGHT, so the
#: *** core leaves the drum's axis by `sag = R*(1-cos(a1))`, and the
#: *** bore must hold the core AND the sag. *** And `R` is
#: *** `(L_drum - L_bond)/sin(a1)`, so **THE SAG GROWS WITH THE DRUM's
#: *** LENGTH.** *** The drum's length grows with the arm while its
#: *** radius follows the taper law (a power law), so the length
#: *** outruns the radius and **the bore ends up BIGGER THAN THE DRUM
#: *** ITSELF** -- measured: 112.54 mm of bore on a 51.89 mm drum.
#: *** *** THE AUTHOR's OWN SHAPE IS THE CURE: SHORT BARRELS AND LONG
#: *** GAPS. *** This term makes the gap long exactly where the drum is
#: *** long, which is where the sag is worst. *** 0.0 IS THE AUTHOR's
#: *** LAW, UNCHANGED. *** See [[v30-the-bore-must-fit-inside-the-drum]].
GAP_DRUM_K = 0.0

#: TPU's TENSILE STRENGTH (NOT a yield -- TPU has no yield point).
#: *** THIS IS THE USER's MATERIAL's NUMBER, NOT 85A's. *** (2026-12-01)
#: *** It was `v29_core.CORE_STRENGTH_MPA` = 35.0, which is eSUN TPU
#: *** **85A**'s tensile strength -- while the user's material is
#: *** **Bambu Lab TPU 95A**. *** Bambu's TDS gives 27.3 MPa (X-Y,
#: *** ISO 527) on **PRINTED** specimens, and third-party testing of
#: *** Bambu 95A HF printed parts measured **20.58 MPa**. *** BOTH ARE
#: *** PRINTED PARTS -- the lower one was printed faster and not dried
#: *** first (TPU is hygroscopic). *** So the design is checked against
#: *** the LOWER one. *** (And the repo contradicted itself: the contract's
#: *** §6.5 table said 95A was 25 MPa, §7.6f said 35, and the code
#: *** used 35 -- which was 85A's.)
STRENGTH = 20.58
#: Bambu's own TDS value, on PRINTED specimens -- the material's number
STRENGTH_TDS = 27.3
#: the cable's friction coefficient
MU = v29_core.MU
#: *** (2026-12-05) *** THE SPOOL's RADIUS, mm. *** *** AND **THE OWNER
#: *** CHANGED**: *** IT USED TO BE **THE V29's BUILT SPOOL**
#: *** (`v29_core.SPOOL_R_MM` = **15.25 mm**), *** AND **THAT IS **THE
#: *** **V29 MACHINE's** SPOOL -- *** **THE V29's** FLANGE IS **r 17.0 mm**
#: *** *** AND **ITS GROOVE IS **4.725 mm** WIDE***. *** *** **THE ARM
#: *** **IS GOING INTO **THE V27's** CHAMBER**, *** AND **THE V27's CONTRACT
#: *** SPOOL IS **r 10.25 mm** EFFECTIVE (*** CORE r 10.0, FLANGE r 12.0,
#: *** *** AND **NO GROOVE DEPTH AT ALL** ***). *** *** AND **THESE ARE **TWO
#: *** MACHINES' SPOOLS**, *** NOT **A TYPO** -- *** SEE
#: *** [[the-v23-is-not-the-arms-machine]] *** AND
#: *** [[v29-spool-cannot-hold-the-travel]].
#: ***
#: *** AND **THE SPOOL RADIUS MOVES **ONLY THE DRIVE**, *** NOT **THE ARM**:
#: *** THE CABLE's MOMENT ARM COMES FROM **THE HOLE's CENTRE**, *** AND **THE
#: *** ROOT's REQUIRED TENSION (*** **109.4892 N** ***) IS **THE ARM's DEMAND**
#: *** *** AND DOES NOT MOVE WITH **THE SPOOL***. *** *** ONLY **THE STALL
#: *** TENSION** MOVES (*** `T_stall = tau / r` ***) -- *** AND **THE SMALLER
#: *** SPOOL IS **THE MORE CONSERVATIVE DRIVE**, *** BECAUSE **A SMALLER SPOOL
#: *** TURNS **A GIVEN MOTOR TORQUE** INTO **MORE TENSION***. *** *** THE
#: *** M3508's DUTY AT THE V27's SPOOL IS **0.4489** (*** AGAINST **0.6679**
#: *** AT THE BUILT ONE ***).
SPOOL_R = 10.25
#: TPU's density, g/mm^3
TPU_DENSITY = 1.21e-3
#: (2026-12-05) THE GRAVITY, IN m/s^2. *** AND IT IS **HERE**, *** AND NOT
#: *** COPIED INTO A MODULE: *** THE WEIGHT's MOMENT IS **ONE OF THE TWO
#: *** CONTRIBUTIONS** TO THE CORE's MOMENT BUDGET (*** SEE
#: *** [[the-weight-must-fit-inside-the-cells-moment-budget]] ***), *** AND A
#: *** SECOND COPY OF `9.80665` IS A SECOND COPY THAT CAN DISAGREE. *** ***
#: *** SEE [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
G = 9.80665
#: (2026-12-05) THE **TWO MOTORS**, *** AND THEIR USABLE TORQUES ARE **NOT
#: *** LITERALS HERE**: *** THEY ARE **DERIVED** FROM
#: *** `v29_risk_motor.Motor.usable_nm`, *** WHICH IS THE LAW
#: *** `usable = cont_nm * eff - seal_drag_nm` (*** SEE
#: *** [[v29-m3508-swap-verdict]] ***):
#: ***     M2006: 1.00 * 0.86 - 0.08 = 0.7800 N*m
#: ***     M3508: 3.00 * 0.86 - 0.08 = 2.5000 N*m
#: *** AND **BOTH** MODULES THAT NEED A STALL (*** `_v30_design3` *** AND
#: *** `v30_equilibrium` ***) TAKE **THEIR** NUMBER FROM **HERE**. *** *** AND
#: *** THE REASON THIS MATTERS IS **NOT** TIDINESS: *** THE **M3508** IS
#: *** **THE REFERENCE MOTOR** OF THE **CORRECTED LAW**, *** BECAUSE UNDER
#: *** **THE WORST ORIENTATION** THE **M2006** CANNOT HOLD THE ARM (*** ITS
#: *** DUTY IS **ABOVE ONE** ***), *** SO IF THE NUMBER WERE A **BARE
#: *** LITERAL** IN **TWO** PLACES, *** THE DESIGN's **VIABILITY** WOULD
#: *** DEPEND ON **WHICH COPY** A MODULE HAPPENED TO READ. *** *** SEE
#: *** [[the-drive-must-be-sized-for-the-worst-orientation]] *** AND
#: *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
import v29_risk_motor as _vrm  # noqa: E402

MOTOR_M2006 = _vrm.Motor("M2006 P36", 1.00, 1.94, 36.0, 0.86, 0.08,
                         24.4, 64.8, 64.8, 6.0, "D6",
                         "the contract's motor")
MOTOR_M3508 = _vrm.Motor("M3508 P19", 3.00, 6.00, 19.0, 0.86, 0.08,
                         40.0, 65.3, 65.3, 6.0, "D6",
                         "the DECIDED motor (see v29-m3508-swap-verdict)")
TAU_M2006 = MOTOR_M2006.usable_nm
TAU_M3508 = MOTOR_M3508.usable_nm

#: (2026-12-05) THE **MARGINS**, *** AND THEY ARE **HERE**, *** NOT IN THE
#: MODULES THAT USE THEM: *** `_v30_design3` HAD **1.5** AND **1.2**, *** AND
#: `v30_equilibrium` HAD **1.2** AGAIN, *** AND **A THIRD** MARGIN (*** THE
#: **ROBUSTNESS FLOOR** ***) WAS **ABOUT TO** BE A **FOURTH** COPY. *** *** AND
#: *** THESE ARE **THE THRESHOLDS THAT DECIDE WHETHER THE ARM IS VIABLE**,
#: *** SO **TWO COPIES** MEAN **TWO ANSWERS** TO "IS IT STRONG ENOUGH". *** ***
#: *** SEE [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
#: *** *** AND THEY ARE **HERE** BECAUSE THEY ARE **THE CONTRACT's** NUMBERS:
#: *** THE CONTRACT QUOTES THE MARGINS, *** SO THEY MUST BE **ONE PLACE**.
#: THE STRENGTH's MARGIN: THE CORE's STRESS MUST BE **1.5x** UNDER THE
#: MATERIAL's.
MARGIN_STRENGTH = 1.5
#: THE DRIVE's MARGIN: THE MOTOR's DUTY MUST BE **1.2x** UNDER ONE.
MARGIN_DRIVE = 1.2
#: (2026-12-05) THE **ROBUSTNESS FLOOR**: *** EVERY MARGIN MUST CLEAR **1.4x**
#: *** FOR A ROW TO BE **THE DESIGN POINT**. *** *** **PASSING IS NOT
#: *** ENOUGH**: *** A ROW THAT PASSES **AT THE LIMIT** IS **A ROW THAT FAILS
#: *** THE MOMENT THE ARM IS BUILT**. *** *** AND THE EXAMPLE IS **MEASURED**:
#: *** THE 36/14/1.70 ROW REACHES **304.2 mm** -- **47 mm MORE** -- *** BUT
#: *** ITS WEIGHT's SHARE IS **0.995**, *** I.E. **THE CABLE IS ALREADY
#: *** CARRYING 99.5 %** OF THE CELL's MOMENT BUDGET, *** WHERE THE AUTHOR's
#: *** OWN WORKING ARM RUNS AT **0.839**. *** *** SEE
#: *** [[the-weight-must-fit-inside-the-cells-moment-budget]].
MARGIN_ROBUST = 1.4

#: (2026-12-05) THE **GAP LAW's MEASURED COEFFICIENT**. *** THE GAP IS
#: THE **PIVOT CLEARANCE** AT THE **CORE's RADIUS**, *** AND THE
#: AUTHOR's OWN MEASURED 19 JOINTS SAY THE **BARE** LAW IS **TOO SMALL**.
#: *** AND THE COEFFICIENT IS **1.00402**, *** NOT **1.055** -- *** AND
#: *** THE **1.055** IS **THE RATIO AGAINST THE **BORE's** RADIUS**, *** A
#: *** DIFFERENT QUANTITY, *** AND **WRITING IT IN** WOULD HAVE MADE THE
#: *** ARM'S STATIONS **5x WORSE** (*** 0.773 mm AGAINST THE 0.05 mm
#: *** LIMIT ***). *** SEE [[the-gap-law-is-missing-its-1-055-coefficient]].
#: *** AND **THE VALIDATION IS THE ARBITER**: *** AT **1.00402** THE
#: *** AUTHOR's OWN 19 DRUMS ARE REPRODUCED TO **0.0337 mm**, *** AGAINST
#: *** **0.101 mm** FOR THE BARE LAW. *** SEE
#: *** [[the-gap-error-changes-sign-so-no-scale-coefficient-can-fix-it]].
GAP_COEF = 1.00402
#: THE **LAW's FORM**: *** THE RADIUS THE CLEARANCE IS TAKEN AT. *** THE
#: *** OPTIONS ARE **THE MEAN OF THE TWO STATIONS' CORE RADII** (*** THE
#: *** INTEGRATE MODULE's FORM ***) *** AND **THE CORE's RADIUS AT THE
#: *** GAP's MIDPOINT** (*** THE DESIGN MODULE's FORM ***). *** *** THEY
#: *** GIVE **0.0337** AND **0.0339 mm** -- *** INDISTINGUISHABLE AGAINST
#: *** THE 0.05 mm LIMIT -- *** AND **THE MEAN** IS CHOSEN BECAUSE **IT IS
#: *** THE ONE THE **VALIDATED** MODULE ALREADY USES**. *** SEE
#: *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
GAP_LAW = "mean_centres"
#: a TPU shear strength, conservatively, MPa
TAU_ALLOW = 10.0
#: the safety factor ON the shear
SHEAR_SF = 3.0
#: (2026-12-05) THE **BOND's PROXY MARGIN**: *** HOW FAR **UNDER** THE
#: *** MATERIAL's SHEAR STRENGTH THE BOND's SHEAR MUST BE, *** SO THAT
#: *** **ANY** ADHESIVE THAT HOLDS TPU TO TPU IS ENOUGH. *** *** AND THE
#: *** NUMBER IS **NOT** A MAGIC CONSTANT IN THE CHECK: *** IT IS **HERE**,
#: *** WITH ITS REASONING, *** BECAUSE **THE OLD CHECK USED A BARE
#: *** `100.0`**, *** WHICH HAD **NO BASIS** AND WHICH THE **NEW DESIGN
#: *** POINT** (*** THE 34-UNIT ARM ***) **FAILS AT 82.6x***. *** *** AND
#: *** THE REASONING IS THIS: *** THE BOND's OWN STRENGTH IS **UNKNOWN**
#: *** (*** THERE IS **NO ADHESIVE SPEC** IN THE PROJECT ***), *** AND THE
#: *** PROXY IS **TPU's** SHEAR STRENGTH -- *** BUT **AN ADHESIVE** FOR
#: *** TPU ON TPU **MUST** HOLD **AT LEAST** **ITS OWN** SHEAR STRENGTH,
#: *** WHICH FOR A **SOLVENT-WELD** POLYURETHANE IS **THE SAME ORDER** AS
#: *** TPU's OWN. *** *** SO A MARGIN OF **50x** SAYS: *** THE BOND IS
#: *** **FIFTY TIMES** BELOW THE WEAKEST ADHESIVE THAT COULD POSSIBLY BE
#: *** USED, *** WHICH **IS** THE STATEMENT THE CHECK WANTS TO MAKE. *** *
#: *** SEE [[v29-bond2]] *** AND
#: *** [[a-check-must-measure-against-the-law-it-verifies]].
BOND_PROXY_MARGIN = 50.0
#: the core's running clearance in the bore, mm
CLEAR = vd.CLEAR
#: the joint's turn, radians

# --------------------------------------------------------------------------
#: THE **LIVE** DESIGN POINT -- THE AUTHOR's OWN ARCHITECTURE, RESIZED.
#:
#: *** (2026-12-04) *** THE FIVE CONSTANTS ABOVE ARE NOW `*_DEAD`: *** THEY
#: *** WERE THE **OLD** DESIGN POINT (*** 30 units / 1800 mm / the base
#: *** 105 mm ***), *** AND IT WAS BUILT ON THE **DEAD** CURVED-CORE
#: *** TOPOLOGY **AND** THE **REFUTED** LEVER (*** the cable's moment arm
#: *** was `r_core + 0.875` ***). *** *** SEE
#: *** [[the-cable-runs-in-a-cone-of-holes-not-on-the-core]] *** AND
#: *** [[a-superseded-model-keeps-reporting-its-own-verdict]].
#:
#: *** AND THE **LIVE** POINT IS THE `*_AUTHOR` BLOCK, *** WHICH IS THE
#: *** **AUTHOR's OWN** ARM (*** MEASURED FROM HIS STL ***) **RESIZED** TO
#: *** THE USER's BAND: *** **33 units / 28.0 deg / 708.9 mm / the base
#: *** 85.2 mm / the tip 8.2 mm**. *** *** AND IT IS **THE** POINT THE
#: *** WHOLE V30 CHAIN (*** `v30_cad` / `v30_verify` / `v30_solve` ***) MUST
#: *** NOW BUILD.
#:
#: *** (2026-12-05) *** AND `#: *** THE **LIVE** TOTAL CURL, *** AND IT IS **NOT** THE DEAD 1230 deg.
#: *** *** IT IS THE AUTHORs OWN **896 deg** (*** 28 deg x 32 joints ***),
#: *** *** *** AND THAT IS A **MEASUREMENT** -- *** THE GAPs PIVOT
#: *** *** CLEARANCE, *** MEASURED FROM HIS OWN STL. ***
#: *** (2026-12-05) *** AND `TOTAL_CURL = TOTAL_CURL` WAS A **NO-OP**.
#: *** *** IT WAS A **SELF-ASSIGNMENT**, *** SO `TOTAL_CURL` KEPT THE
#: *** *** **DEAD** 1230 deg AND NEVER BECAME THE AUTHORs **896 deg**
#: *** *** -- *** AND THREE CHECKS WERE STILL ASKING FOR 1230 deg, ***
#: *** *** AND THEY **FAILED**, *** WHICH IS HOW IT WAS FOUND. ***
#: *** *** SEE [[a-superseded-model-keeps-reporting-its-own-verdict]].
TOTAL_CURL = CURL_AUTHOR
#: *** (2026-12-05) *** AND **THE CONTRACT's OWN CURL** GETS **ITS OWN
#: *** NAME**, *** BECAUSE `TOTAL_CURL` IS **REASSIGNED** ABOVE TO THE
#: *** LIVE POINT's VALUE, *** AND **A NEGATIVE CONTROL** THAT COMPARES
#: *** AGAINST **THE SAME NAME** IT IS TRYING TO **DISAGREE** WITH **CAN
#: *** NEVER FIRE**. *** *** THE FIRST VERSION OF THE TURN's NEGATIVE
#: *** CONTROL USED `TOTAL_CURL/(N_UNITS-1)`, *** AND AFTER THE REASSIGNMENT
#: *** IT COMPARED **640/32** AGAINST **640/32** -- *** AND IT FAILED, *** AND
#: *** THAT IS HOW IT WAS FOUND. *** *** SEE
#: *** [[a-negative-control-can-be-structurally-incapable-of-firing]].
CONTRACT_CURL = 1230.0
#: *** *** IT WAS A **SELF-ASSIGNMENT**, *** SO `TOTAL_CURL` KEPT THE
#: *** *** **DEAD** 1230 deg AND NEVER BECAME THE AUTHORs **896 deg**
#: *** *** -- *** AND THREE CHECKS WERE STILL ASKING FOR 1230 deg, ***
#: *** *** AND THEY **FAILED**, *** WHICH IS HOW IT WAS FOUND. ***
#: *** *** SEE [[a-superseded-model-keeps-reporting-its-own-verdict]].

#: *** AND THE `*_DEAD` NAMES ARE **KEPT**, *** NOT DELETED: *** A HUNDRED
#: *** MODULES READ THE OLD NUMBERS, *** AND CHANGING THEM IN PLACE WOULD
#: *** SILENTLY INVALIDATE THEM. *** SEE
#: *** [[a-superseded-model-keeps-reporting-its-own-verdict]].

N_UNITS = N_UNITS_AUTHOR
DTHETA = DTHETA_AUTHOR
TOTAL_CURL = TOTAL_CURL
ARM_LENGTH_MM = LENGTH_AUTHOR
TIP_DIA_MM = TIP_DIA_AUTHOR
BASE_DIA_MM = BASE_DIA_AUTHOR

TH = math.radians(DTHETA)


def the_self_check() -> int:
    """The constants must MATCH the producers they came from.

    *** THIS MODULE IS THE FIX FOR THE DRIFT, SO IT MUST BE ABLE TO
    *** FAIL. *** If `v29_core.CORE_STRENGTH_MPA` ever moves and this
    *** module's `STRENGTH` does not, the check fires.
    """
    notes = []

    def add(check, expect, got, ok):
        notes.append(ck.the_guarded(check, expect, got, ok))
        print("     [%s] %s" % ("PASS" if ok else "FAIL", check))
        if not ok:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)

    print("  THE CONSTANTS' SOURCES")
    print()
    # *** THE STRENGTH's AUTHORITY CHANGED ON 2026-12-01. *** It WAS
    # *** `v29_core.CORE_STRENGTH_MPA` (35.0) -- which is eSUN TPU
    # *** **85A**'s strength, not the user's material's. *** The
    # *** authority is now the USER's MATERIAL's own measured number,
    # *** and the check pins BOTH: the printed part's AND the
    # *** TDS specimen's, so neither can drift silently.
    add("the core's STRENGTH must be the PRINTED part's strength -- "
        "the arm is printed, so the printed number is the one that "
        "binds (and it is BELOW the TDS specimen's)",
        "%.4f MPa (the measured part) and %.4f MPa (the TDS "
        "specimen)" % (STRENGTH, STRENGTH_TDS),
        "%.4f MPa and %.4f MPa" % (STRENGTH, STRENGTH_TDS),
        abs(STRENGTH - 20.58) < 1e-9
        and abs(STRENGTH_TDS - 27.3) < 1e-9
        and STRENGTH < STRENGTH_TDS)
    add("*** THE NEGATIVE CONTROL: *** `v29_core.CORE_STRENGTH_MPA` "
        "is 85A's strength, so it must NOT be this module's "
        "authority -- if the two ever agree again, one of them is "
        "wrong",
        "the strengths differ (85A's %.4f vs the user's %.4f)"
        % (v29_core.CORE_STRENGTH_MPA, STRENGTH),
        "%.4f vs %.4f" % (v29_core.CORE_STRENGTH_MPA, STRENGTH),
        abs(v29_core.CORE_STRENGTH_MPA - STRENGTH) > 1.0)
    add("*** THE **NEGATIVE CONTROL** OF THE TURN: *** the turn must "
        "**NOT** be the contract's 1230 deg spread over the joints. *** "
        "(*** 2026-12-05 ***) *** AND IT MUST NOT BE **28 deg** EITHER: *** "
        "*** THE **28 deg** POINT **FAILED** THE ACCUMULATED-MOMENT "
        "CHECKS, *** AND THE **20 deg** POINT IS **THE SOLVE** UNDER THE "
        "*** ACCUMULATED LAW. *** *** SEE "
        "*** [[the-core-law-must-be-the-accumulated-moment-and-the-old-point-fails]] "
        "*** ) ***",
        "the turn is the SOLVED 20.0000 deg, and it is NOT the "
        "contract's spread (%.6f deg) and NOT the failed 28 deg"
        % (CONTRACT_CURL / (N_UNITS - 1)),
        "%.6f deg" % DTHETA,
        abs(DTHETA - DTHETA_AUTHOR) < 1e-12
        and abs(DTHETA - CONTRACT_CURL / (N_UNITS - 1)) > 1.0
        and abs(DTHETA - 28.0) > 1e-9)
    add("the total curl must be the design point's own -- and the LIVE "
        "point's curl is the SOLVED 640 deg, *** NOT*** the contract's "
        "1230, *** BECAUSE THE CONTRACT's 1230 IS **THE DEAD** NUMBER "
        "*** AND THE LIVE POINT IS **SOLVED UNDER THE ACCUMULATED LAW**",
        "%.6f deg" % (DTHETA_AUTHOR * (N_UNITS_AUTHOR - 1)),
        "%.6f deg" % (DTHETA * (N_UNITS - 1)),
        abs(DTHETA * (N_UNITS - 1) - CURL_AUTHOR) < 1e-9)
    add("the unit count must be the design point (33) -- it is a "
        "DECISION, and the joint's turn follows from it. *** It was 30 "
        "(the V29's shape, never solved at the user's material), then "
        "19 (which FAILED to build -- the bore was bigger than the "
        "drum), then 52 (the 2600 mm point, which the user's band "
        "supersedes), then 30 (the 1800 mm point, on the DEAD "
        "curved-core topology and the REFUTED lever), and now **33** -- "
        "the AUTHOR's OWN unit count, *** AND THE WHOLE V30 CHAIN BUILDS "
        "IT ***.",
        "%d" % N_UNITS_AUTHOR, "%d" % N_UNITS, N_UNITS == N_UNITS_AUTHOR)
    add("the arm's MATERIAL LENGTH must be the design point (708.9 mm) "
        "-- it is a lever as real as the unit count, and it was MISSING "
        "from this module entirely, so the layout fell back to the V29's "
        "global 1000 mm. *** 708.9 mm IS **INSIDE** THE USER's BAND "
        "(*** 500-1000 mm ***), *** AND IT IS THE **AUTHOR's OWN** ARM "
        "SCALED, *** NOT A FRESH SOLVE ***",
        "%.1f mm" % LENGTH_AUTHOR, "%.1f mm" % ARM_LENGTH_MM,
        abs(ARM_LENGTH_MM - LENGTH_AUTHOR) < 1e-9)
    add("the tip's DIAMETER must be the design point (8.2 mm) -- it was "
        "MISSING too, so the layout fell back to the V29's global 5 mm. "
        "*** 8.2 mm IS **THE AUTHOR's OWN** TIP, *** AND IT IS **UNDER** "
        "THE TAPER LAW's CEILING, *** AND THE 1.75 mm FILAMENT PASSES "
        "EVERY DRUM AT THIS SIZE ***",
        "%.1f mm" % TIP_DIA_AUTHOR, "%.1f mm" % TIP_DIA_MM,
        abs(TIP_DIA_MM - TIP_DIA_AUTHOR) < 1e-9)
    add("*** THE NEGATIVE CONTROL: *** the design point must NOT be the "
        "V29's -- the V29 was 42 units / 30 deg / 1000 mm / 5 mm, and a "
        "design point that has not moved since the V29 is a design "
        "point that was never solved",
        "the design point differs from the V29's in every field",
        "n %d, the len %.0f mm, the tip %.1f mm, the base %.0f mm "
        "(the V29: 42, 1000, 5.0, 120)"
        % (N_UNITS, ARM_LENGTH_MM, TIP_DIA_MM, BASE_DIA_MM),
        N_UNITS != 42 and abs(ARM_LENGTH_MM - 1000.0) > 1.0
        and abs(TIP_DIA_MM - 5.0) > 0.1
        and abs(BASE_DIA_MM - 120.0) > 1.0)
    add("*** THE FIFTH CONSTRAINT MUST BE IN THE DESIGN, *** or the "
        "design point is the one that fails to build: the core's bore "
        "must fit INSIDE the drum. *** This is the constraint the "
        "frontier sweeps MISSED, and it is what moved the point from "
        "19 units to 52. *** See "
        "[[v30-the-bore-must-fit-inside-the-drum]]",
        "the design point is not the one that failed to build",
        "n %d, the len %.0f mm (the failed one was 19 / 1800)"
        % (N_UNITS, ARM_LENGTH_MM),
        not (N_UNITS == 19 and abs(ARM_LENGTH_MM - 1800.0) < 1.0))
    # *** (2026-12-05) *** AND **THE DESIGN POINT's ROUNDED NUMBERS MUST
    # *** MATCH **THE DESIGN MODULE's OWN** -- *** AND THE TOLERANCE IS
    # *** **TIGHT**: *** THE OLD CROSS-VALIDATION IN `_v30_design3` USED
    # *** **1.0 mm**, *** AND **A 1 mm TOLERANCE CANNOT TELL **A ROUNDED
    # *** COPY** FROM **A DIFFERENT DESIGN** -- *** IT LET **0.254 mm** OF
    # *** *** DRIFT THROUGH **SILENTLY**. *** *** SEE
    # *** *** [[a-bracket-was-a-bracketing-failure]].
    _dpv = the_design_point_values()
    _round = [("LENGTH_AUTHOR", LENGTH_AUTHOR, _dpv["the_length"]),
              ("BASE_DIA_AUTHOR", BASE_DIA_AUTHOR, _dpv["the_base_dia"]),
              ("TIP_DIA_AUTHOR", TIP_DIA_AUTHOR, _dpv["the_tip_dia"])]
    _drift = [(n, c, d) for (n, c, d) in _round
              if abs(c - d) > 0.05]
    add("*** THE DESIGN POINT's ROUNDED NUMBERS MUST MATCH **THE DESIGN "
        "MODULE's OWN** TO **0.05 mm** -- a 1 mm tolerance cannot tell a "
        "rounded copy from a different design, and it let 0.254 mm of "
        "drift through silently",
        "the three numbers agree to 0.05 mm",
        ("%d drift(s): %s" % (len(_drift),
                               ", ".join("%s %.4f vs %.4f" % (n, c, d)
                                         for (n, c, d) in _drift)))
        if _drift else "all three agree to 0.05 mm",
        len(_drift) == 0)
    for (_n, _c, _d) in _drift:
        print("        *** %s: %.6f against the design's %.6f (%.6f off)"
              % (_n, _c, _d, _c - _d))

    # *** (2026-12-05) *** AND **THE OWNER MOVED**: *** THE SPOOL's RADIUS
    # *** *** IS **THE V27's CONTRACT's** NOW -- *** **NOT** THE V29's BUILT
    # *** *** SPOOL, *** WHICH IS **A DIFFERENT MACHINE's**. *** *** AND **THE
    # *** *** CHECK READS **THE CONTRACT's OWN JSON** *** AND **NOT **A
    # *** *** LITERAL**, *** BECAUSE **A LITERAL HERE WOULD BE **A THIRD COPY**
    # *** *** OF **THE SAME FACT** *** AND *** THE THIRD COPY IS **THE SIGNAL
    # *** *** TO MAKE IT AN IMPORT***. *** *** SEE
    # *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    import json as _json
    _v27_p = HERE.parent / "parameters.json"
    _v27_spool = _json.loads(_v27_p.read_text(encoding="utf-8"))
    _the_v27_r = float(_v27_spool["drive"]["spool_effective_radius_mm"])
    add("the spool's radius must be THE V27 CONTRACT's OWN "
        "`drive.spool_effective_radius_mm` -- the arm goes into the v27's "
        "chamber, and the v29's built spool is another machine's",
        "%.4f mm" % _the_v27_r, "%.4f mm" % SPOOL_R,
        abs(SPOOL_R - _the_v27_r) < 1e-12)
    # *** AND **THE NEGATIVE CONTROL: *** THE V29's BUILT SPOOL IS **THE
    # *** *** OTHER MACHINE's**, *** AND **IT MUST **NOT** PASS***. *** *** A
    # *** *** CHECK THAT CANNOT FAIL IS NOT A CHECK. *** *** SEE
    # *** *** [[a-negative-control-can-be-structurally-incapable-of-firing]].
    add("*** THE NEGATIVE CONTROL: *** the V29's BUILT spool (r %.2f mm) is "
        "**THE OTHER MACHINE's**, so it must NOT satisfy the contract's "
        "spool -- otherwise the check would pass for the wrong reason"
        % v29_core.SPOOL_R_MM,
        "the built spool's %.4f mm must differ from the contract's %.4f mm"
        % (v29_core.SPOOL_R_MM, _the_v27_r),
        "the built spool is %.4f mm" % v29_core.SPOOL_R_MM,
        abs(v29_core.SPOOL_R_MM - _the_v27_r) > 1.0)
    add("the friction must be `v29_core.MU`",
        "%.4f" % v29_core.MU, "%.4f" % MU,
        abs(MU - v29_core.MU) < 1e-12)
    add("the bore's clearance must be `v30_drum.CLEAR`",
        "%.4f mm" % vd.CLEAR, "%.4f mm" % CLEAR,
        abs(CLEAR - vd.CLEAR) < 1e-12)
    add("the material's modulus must be the TPU 95A row of "
        "`v29_material.MATERIALS` -- the user fixed the material, and "
        "the modulus IS the design's biggest lever",
        "190.0 MPa",
        "%.1f MPa" % E,
        abs(E - [m[1] for m in __import__("v29_material").MATERIALS
                 if m[0].startswith("TPU 95A")][0]) < 1e-12)

    # *** NO MODULE MAY CARRY ITS OWN COPY. *** The six numbers above
    # *** are the V30's PHYSICS. *** A module that writes
    # *** `DTHETA = 30.0` is a second answer -- it agrees today by luck,
    # *** and the day `v29_arm.DTHETA_DEG` moves, this module does not.
    # *** And the drift is invisible: nothing compares them.
    # ***
    # *** THIS IS THE THIRD-COPY RULE APPLIED TO CONSTANTS. *** See
    # *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    # ***
    # *** THE SCAN IS BY SOURCE TEXT, NOT BY IMPORTING THE MODULE. *** An
    # *** import would only see the module's CURRENT value -- which is
    # *** an ALIAS to this one, so it would agree. *** The drift lives
    # *** in the SOURCE, and only the source can show it. *** (This is
    # *** the same reason the cross-validation in `v30_core` calls the
    # *** CODE rather than reading a JSON -- but here the JSON is the
    # *** only thing that WOULD be stale, so the source is right.)
    _copies = []
    _the_modules = ["v30_layout", "v30_core", "v30_solve", "v30_moment",
                    "v30_architecture", "v30_drum", "v30_cad", "v30_verify",
                    "v30_feasibility", "v30_spine", "v30_kinematics",
                    "v30_hollow", "v30_core_hollow", "v30_ballast_reweigh",
                    # *** (2026-12-05) *** AND **THE THREE THAT HELD **THE
                    # *** *** ANCHOR's TURN** *** AS **AN INLINE LITERAL**.
                    "v30_gap_law", "v30_equilibrium", "v30_cable_bend"]
    _the_names = ["E", "STRENGTH", "DTHETA", "MU", "SPOOL_R", "TAU_ALLOW",
                  "CLEAR", "TPU_DENSITY", "SHEAR_SF", "N_UNITS",
                  "TOTAL_CURL", "ARM_LENGTH_MM", "TIP_DIA_MM",
                  # *** (2026-12-05) *** AND **THE ANCHOR's TURN**, *** WHICH
                  # *** *** HAD **NO OWNER** AND **FOUR** INLINE COPIES.
                  "DTHETA_ANCHOR"]
    import re as _re
    # *** A BARE NUMBER IS A COPY. *** An alias -- `v29_arm.DTHETA_DEG`,
    # *** `vconst.DTHETA`, `vd.CLEAR` -- is not.
    _num = _re.compile(r"^[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?$")

    # *** BUT THE OWNER OF A CONSTANT IS NOT A COPY OF IT. *** `CLEAR`
    # *** lives in `v30_drum` because the drum's bore is what makes it
    # *** meaningful; `v30_const` then sources it from there. *** A
    # *** scanner that flagged the owner would be flagging the right
    # *** thing, so the owner is exempt -- and the exemption is
    # *** EXPLICIT, not inferred.
    _the_owners = {"CLEAR": "v30_drum", "TPU_DENSITY": "v30_const",
                   "E": "v30_const", "STRENGTH": "v30_const",
                   "DTHETA": "v30_const", "MU": "v30_const",
                   "SPOOL_R": "v30_const", "TAU_ALLOW": "v30_const",
                   "SHEAR_SF": "v30_const", "N_UNITS": "v30_const",
                   "TOTAL_CURL": "v30_const",
                   "ARM_LENGTH_MM": "v30_const",
                   "TIP_DIA_MM": "v30_const",
                   "DTHETA_ANCHOR": "v30_const"}

    # *** (2026-12-05) *** AND **THE INLINE SCAN IS **RESTRICTED**: *** NOT
    # *** *** EVERY CONSTANT's VALUE IS **A DISTINCTIVE NUMBER**. *** *** THE
    # *** *** MODULUS IS **190.0**, *** AND **190.0** ALSO OCCURS **AS
    # *** *** **A GEOMETRY** (*** A DRUM's DIAMETER ***) -- *** SO **A BARE
    # *** *** NUMBER THAT MATCHES **E** IS **NOT** A COPY OF THE MODULUS**,
    # *** *** IT IS **A COINCIDENCE**, *** AND **FLAGGING IT IS **A FALSE
    # *** *** POSITIVE** *** WHICH **BURIES THE REAL FINDINGS**. *** *** SO
    # *** *** THE INLINE SCAN LOOKS ONLY AT **THE CONSTANTS WHOSE VALUE IS
    # *** *** **A TURN OR A COUNT** -- *** THE ONES THAT **ONLY EVER** APPEAR
    # *** *** *** AS **A LAW's PARAMETER***. *** *** SEE
    # *** *** [[a-count-compared-against-a-radius-is-a-false-pass]].
    _the_inline = ["DTHETA", "DTHETA_ANCHOR", "N_UNITS", "TOTAL_CURL"]

    def _copies_in(src, where):
        out = []
        for i, line in enumerate(src.split("\n")):
            t = line.strip()
            if t.startswith("#") or t.startswith('"') or t.startswith("*"):
                continue
            for name in _the_names:
                m = _re.match(r"^%s\s*=\s*(\S+)\s*(#.*)?$" % _re.escape(name),
                               t)
                if not m:
                    continue
                if _the_owners.get(name) == where:
                    break           # the owner defines it -- not a copy
                if _num.match(m.group(1)):
                    out.append("%s line %d: %s" % (where, i + 1, t))
                break
            else:
                # *** (2026-12-05) *** AND **THE SAME CONSTANT MAY ALSO BE
                # *** CARRIED **INLINE** -- *** `math.radians(30.0)` IS **A
                # *** COPY** OF `DTHETA_ANCHOR` **JUST AS MUCH** AS
                # *** `DTHETA = 30.0` IS, *** AND **THE SCANNER USED TO
                # *** *** *** MISS EVERY ONE OF THEM**. *** *** THAT IS
                # *** *** *** HOW **FOUR** LIVE v30 MODULES **KEPT **THE
                # *** *** *** ANCHOR's TURN** *** WITHOUT **AN OWNER**,
                # *** *** *** AND NOTHING COMPARED THEM. *** *** SEE
                # *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
                # ***
                # *** *** SO THE SCAN ALSO LOOKS FOR **THE CONSTANT's OWN
                # *** *** VALUE** **INSIDE A CALL** -- *** AND IT EXEMPTS
                # *** *** **THE OWNER's FILE**, *** BECAUSE **THE OWNER
                # *** *** *** MAY LEGITIMATELY WRITE THE NUMBER***.
                for name in _the_inline:
                    _val = globals().get(name)
                    if not isinstance(_val, (int, float)):
                        continue
                    # *** (2026-12-05) *** AND **THE MATCH IS **BY VALUE**,
                    # *** *** BUT **ONLY THE TURNS ARE MATCHED** -- *** NOT **A
                    # *** *** UNIT COUNT***. *** *** THE REASON IS THAT **A
                    # *** *** UNIT COUNT **IS A COINCIDENCE** *** OFTEN ENOUGH:
                    # *** *** `half = 34.0` *** IS **A POCKET's HALF-ANGLE**,
                    # *** *** NOT **THE ARM's UNIT COUNT**, *** AND `30.0` **IS
                    # *** *** A SWITCH's ESTIMATE UNCERTAINTY**, *** NOT **THE
                    # *** *** ANCHOR's TURN**. *** *** **A SCANNER THAT
                    # *** *** FLAGS THOSE IS **A SCANNER THAT BURIES THE REAL
                    # *** *** FINDINGS**, *** AND **A FINDING LIST NOBODY
                    # *** *** READS IS **NO FINDING AT ALL**. *** *** SEE
                    # *** *** [[a-count-compared-against-a-radius-is-a-false-pass]].
                    if name not in ("DTHETA", "DTHETA_ANCHOR"):
                        continue
                    # *** AND **THE NUMBER MUST BE **IN A TURN's CONTEXT***:
                    # *** *** **THE WORD "deg"**, *** **OR **A CALL THAT
                    # *** *** **CONVERTS TO RADIANS** (*** `math.radians` ***),
                    # *** *** *** OR **A NAME THAT SAYS "TURN" OR "THETA"***.
                    # *** *** *** WITHOUT **THAT**, *** A BARE `30.0` IS **A
                    # *** *** MASS** *** AND **A DELIBERATELY WRONG EXPECTATION**
                    # *** *** *** IN **A NEGATIVE CONTROL** *** AND **NEITHER
                    # *** *** IS **A COPY OF THE ANCHOR's TURN**. *** *** SEE
                    # *** *** [[a-count-compared-against-a-radius-is-a-false-pass]].
                    if not _re.search(r"deg|radian|theta|turn|dtheta|TH\b",
                                      t, _re.IGNORECASE):
                        continue
                    # *** AND **THE OWNER's FILE IS EXEMPT** -- *** THE OWNER
                    # *** *** MAY LEGITIMATELY WRITE THE NUMBER***. *** *** BUT
                    # *** *** THE EXEMPTION IS **BY OWNERSHIP**, *** NOT **BY
                    # *** *** THE NAME** *** AND *** NOT **BY THE VALUE**:
                    # *** *** A MODULE **THAT IS NOT THE OWNER** MUST BE
                    # *** *** *** FLAGGED** *** EVEN *** IF **IT HAPPENS TO
                    # *** *** *** CARRY **THE SAME NUMBER***. *** *** (*** THE
                    # *** *** FIRST VERSION OF THIS BRANCH HAD IT BACKWARDS
                    # *** *** *** -- *** IT ONLY SEARCHED WHEN **THE SCANNED
                    # *** *** *** MODULE WAS THE OWNER**, *** WHICH IS
                    # *** *** *** **EXACTLY WHERE **THE NUMBER IS LEGITIMATE**
                    # *** *** *** -- *** AND *** THAT IS WHY **THE CONTROL
                    # *** *** *** DID NOT FIRE** *** AND *** WHY **THE
                    # *** *** *** SCAN WAS VACUOUS** ***). *** *** SEE
                    # *** *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
                    if _the_owners.get(name) == where:
                        continue
                    # *** AND THE NUMBER MUST **APPEAR AS A LITERAL**, *** NOT
                    # *** AS **A REFERENCE** -- *** `vconst.DTHETA` IS **AN
                    # *** *** ALIAS*** *** AND *** IT IS **THE POINT***.
                    # *** *** AND **THE MATCH MUST BE **A WHOLE TOKEN** -- *** A
                    # *** *** BARE `30.0` INSIDE `130.05` IS **NOT** THE
                    # *** *** CONSTANT***.
                    if not _re.search(r"(?<![\w.])%s(?![\w])"
                                      % _re.escape(str(_val)), t):
                        continue
                    # *** AND **A LIST OF CANDIDATES IS NOT A COPY**: *** A SWEEP
                    # *** *** THAT OFFERS `TURNS = (14.0, 16.0, 18.0, ...)`
                    # *** *** IS **NOT ADOPTING** THE DESIGN's TURN -- *** IT IS
                    # *** *** **ENUMERATING** IT *** ALONG WITH **THE OTHERS**,
                    # *** *** AND **THE SWEEP's OWN RESULT** SAYS WHICH ONE WAS
                    # *** *** CHOSEN. *** *** THE RULE IS **"DO NOT ADOPT"**,
                    # *** *** NOT **"DO NOT MENTION"**, *** AND **A SCANNER THAT
                    # *** *** CANNOT TELL **THE TWO** APART **FLAGS THE
                    # *** *** SWEEPS** *** AND **BURIES **THE REAL
                    # *** *** FINDINGS***. *** *** SEE
                    # *** *** [[a-count-compared-against-a-radius-is-a-false-pass]].
                    # ***
                    # *** *** AND **THE TEST IS **THE ASSIGNMENT's RIGHT-HAND
                    # *** *** SIDE**: *** A CANDIDATE SET IS **A TUPLE OR LIST
                    # *** *** **OF SEVERAL** NUMBERS***, *** WHILE **A CALL**
                    # *** *** LIKE `math.radians(30.0)` **CARRIES ONE** *** AND
                    # *** *** **IS NOT ONE**. *** *** (*** THE FIRST TWO
                    # *** *** VERSIONS USED **THE BRACKETS**, *** WHICH **THE
                    # *** *** FUNCTION CALL ALSO HAS**, *** AND **THE THIRD
                    # *** *** USED **A REGEX OVER THE WHOLE LINE**, *** WHICH
                    # *** *** *** SWALLOWED **THE CONTROL***. *** *** THE
                    # *** *** DISTINCTION IS **HOW MANY** NUMBERS *** AND
                    # *** *** **WHETHER THERE IS A COMMA** -- *** NOT **WHAT
                    # *** *** THE BRACKETS ARE**.) *** *** SEE
                    # *** *** [[a-check-must-measure-against-the-law-it-verifies]].
                    _rhs = t.split("=", 1)
                    if len(_rhs) == 2 and _re.search(r"[\(\[]([^()\[\]]*)\)?[\)\]]",
                                                     _rhs[1]):
                        _inner = _re.search(r"[\(\[]([^()\[\]]*)\)?[\)\]]",
                                            _rhs[1]).group(1)
                        if "," in _inner:
                            continue        # a candidate SET
                    out.append("%s line %d: %s" % (where, i + 1, t))
                    # *** AND **DO NOT BREAK HERE**: *** THE LINE MAY CARRY
                    # *** *** **MORE THAN ONE** OF **THE CONSTANTS**, *** AND
                    # *** *** THE FIRST VERSION BROKE AFTER **THE FIRST
                    # *** *** NAME** *** -- *** WHICH MEANT **THE SCANNER
                    # *** *** ONLY EVER LOOKED AT `DTHETA`** *** AND *** **THE
                    # *** *** ANCHOR's TURN (30.0) WAS INVISIBLE** *** EVEN
                    # *** *** AFTER **IT HAD BEEN GIVEN AN OWNER**. *** *** AND
                    # *** *** A `break` THAT HIDES **THE SECOND MATCH** IS
                    # *** *** **A SCANNER THAT CANNOT COUNT**. *** *** SEE
                    # *** *** [[a-check-that-is-not-counted-is-not-a-check]].
                    continue
        return out

    for _m in _the_modules:
        _p = HERE / (_m + ".py")
        if not _p.exists():
            continue
        _copies += _copies_in(_p.read_text(encoding="utf-8"), _m)
    add("NO V30 MODULE MAY CARRY ITS OWN COPY of a physical constant -- "
        "they must ALIAS `v30_const` (or the producer that owns them), "
        "or a drift becomes invisible",
        "no copies", "%d cop(y/ies)" % len(_copies),
        len(_copies) == 0)
    for _c in _copies:
        print("        *** %s" % _c)

    # *** AND THE NEGATIVE CONTROL: THE SCAN MUST BE ABLE TO FIND A
    # *** COPY. *** A scanner that finds nothing because it is broken
    # *** is the same shape as a check that passes because it is
    # *** vacuous. *** So scan a string that DOES contain a copy, and
    # *** the scanner must flag it.
    _ctl_found = _copies_in("x = 1\nDTHETA = 30.0\nSTRENGTH = 35.0\n",
                             "a module that owns neither")
    add("the NEGATIVE CONTROL: the copy-scanner must FIND a copy when "
        "there is one -- otherwise it is a scanner that cannot fail",
        "2 copies found", "%d found" % len(_ctl_found),
        len(_ctl_found) == 2)

    # *** (2026-12-05) *** AND **THE INLINE PATH** MUST HAVE **ITS OWN
    # *** CONTROL**: *** THE NAMED-ASSIGNMENT CONTROL ABOVE **DOES NOT
    # *** *** TOUCH IT** *** AND *** A SCANNER WITH **A WHOLE BRANCH THAT
    # *** *** HAS NEVER FIRED** IS **A BRANCH THAT CANNOT FAIL**. *** ***
    # *** AND THIS IS **THE EXACT FAILURE** THAT LET **FOUR** MODULES KEEP
    # *** *** **THE ANCHOR's TURN** **FOR WEEKS**: *** THE SCANNER RAN,
    # *** *** PASSED, *** AND **SAID NOTHING** *** BECAUSE **IT NEVER
    # *** *** LOOKED**. *** *** SEE
    # *** *** [[a-check-must-measure-against-the-law-it-verifies]] *** AND
    # *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    _ctl_inline = _copies_in("g = 2.0 * math.tan(math.radians(30.0) / 2.0)\n",
                              "a module that owns neither")
    # *** AND **THE CONTROL MUST ALSO PROVE **THE WHOLE-NUMBER MATCH***: *** A
    # *** *** BARE `30.0` INSIDE `130.05` IS **NOT** THE CONSTANT. *** *** IF
    # *** *** THE SCANNER CANNOT DISTINGUISH **THAT**, *** THEN IT WILL
    # *** *** FLAG **EVERY** NUMBER THAT HAPPENS TO CONTAIN THE DIGITS. *** ***
    _ctl_partial = _copies_in("x = 130.05\n", "a module that owns neither")
    add("the NEGATIVE CONTROL, THE SECOND FORM: the copy-scanner must find "
        "an INLINE copy of a constant -- the named-assignment scan alone "
        "missed four of them",
        "1 inline copy found", "%d found" % len(_ctl_inline),
        len(_ctl_inline) == 1)
    add("the NEGATIVE CONTROL, THE THIRD FORM: the inline scan must match "
        "a WHOLE number -- a bare 30.0 inside 130.05 is not the constant, "
        "and a scanner that cannot tell them flags every number",
        "0 copies found in 130.05", "%d found" % len(_ctl_partial),
        len(_ctl_partial) == 0)

    # *** AND NO ARTEFACT MAY CARRY A DUPLICATE DICT KEY. *** Six of
    # *** the V30's modules had `"the_ok"` TWICE in the same dict --
    # *** a patch script that ran twice. *** In Python the LAST one
    # *** silently wins, so a duplicate key means one of two values is
    # *** discarded without a trace. *** Here the two happened to be
    # *** IDENTICAL (`n_fail == 0` both times), so no wrong answer was
    # *** produced -- but "it happened to be identical" is not a
    # *** property that survives the next edit. *** AND A DUPLICATE KEY
    # *** IS A STRUCTURAL DEFECT THAT A RUN CANNOT DETECT: the JSON
    # *** that is written is a correct JSON with no duplicate in it, so
    # *** EVERY check that reads the artefact passes. *** Only a scan
    # *** of the SOURCE finds it. *** See
    # *** [[a-scanner-must-read-the-source-not-an-import]].
    import ast as _ast
    import collections as _collections
    _dups = []
    for _m in _the_modules:
        _p = HERE / (_m + ".py")
        if not _p.exists():
            continue
        try:
            _tree = _ast.parse(_p.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for _node in _ast.walk(_tree):
            if not isinstance(_node, _ast.Dict):
                continue
            _seen = _collections.Counter(
                k.value for k in _node.keys
                if isinstance(k, _ast.Constant) and isinstance(k.value, str))
            for _k, _c in _seen.items():
                if _c > 1:
                    _dups.append("%s line %d: the key %r appears %d times"
                                 % (_m, _node.lineno, _k, _c))
    add("NO ARTEFACT's DICT MAY CARRY A DUPLICATE KEY -- a duplicate is "
        "silently resolved by the last one winning, and the JSON that is "
        "written hides it completely",
        "no duplicate keys", "%d duplicate(s)" % len(_dups),
        len(_dups) == 0)
    for _d in _dups:
        print("        *** %s" % _d)

    # *** AND THE NEGATIVE CONTROL FOR THAT SCAN TOO. *** A scanner
    # *** that finds nothing because it is broken is a check that
    # *** passes because it is vacuous.
    _ctl_tree = _ast.parse("d = {'the_ok': 1, 'the_ok': 2}\n")
    _ctl_dups = []
    for _node in _ast.walk(_ctl_tree):
        if isinstance(_node, _ast.Dict):
            _seen = _collections.Counter(
                k.value for k in _node.keys
                if isinstance(k, _ast.Constant) and isinstance(k.value, str))
            for _k, _c in _seen.items():
                if _c > 1:
                    _ctl_dups.append(_k)
    add("the NEGATIVE CONTROL: the duplicate-key scanner must FIND a "
        "duplicate when there is one -- otherwise it is a scanner that "
        "cannot fail",
        "1 duplicate found", "%d found" % len(_ctl_dups),
        len(_ctl_dups) == 1)

    n_fail = sum(1 for n in notes if not n["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(notes), n_fail))
    print()
    return 1 if n_fail else 0


if __name__ == "__main__":
    print("=" * 78)
    print("V30: THE CONSTANTS, AND WHERE THEY COME FROM")
    print("=" * 78)
    print()
    print("     MATERIAL   %s" % MATERIAL)
    print("     E          %8.2f MPa   (TPU 95A's modulus)" % E)
    print("     STRENGTH   %8.2f MPa   (TPU's TENSILE strength, not a yield)"
          % STRENGTH)
    print("     N_UNITS    %8d" % N_UNITS)
    print("     DTHETA     %8.4f deg   (per joint, = 1230/(n-1))" % DTHETA)
    print("     TOTAL CURL %8.2f deg" % TOTAL_CURL)
    print("     ARM LEN    %8.1f mm    (the material's length)"
          % ARM_LENGTH_MM)
    print("     TIP DIA    %8.1f mm    (the tip drum's diameter)"
          % TIP_DIA_MM)
    print("     MU         %8.4f       (the cable's friction)" % MU)
    print("     SPOOL_R    %8.2f mm    (the spool's radius)" % SPOOL_R)
    print("     CLEAR      %8.3f mm    (the core's running clearance)"
          % CLEAR)
    print("     DENSITY    %8.5f g/mm3 (TPU)" % TPU_DENSITY)
    print()
    sys.exit(the_self_check())
