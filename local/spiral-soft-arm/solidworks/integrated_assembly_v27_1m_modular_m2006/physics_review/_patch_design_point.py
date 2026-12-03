"""PATCH THE DESIGN POINT INTO "v30_const".

*** (2026-12-03) *** THE DESIGN POINT MOVED. *** THE USER's BAND IS
*** *** 500-1600 mm WITH A PREFERENCE FOR 500-1000 mm, *** and THE
*** *** PROBES MEASURED WHERE THE ARM ACTUALLY CLOSES:
***
*** *** THE SHORTEST ARM THAT CLEARS ALL FOUR CONSTRAINTS AT THE
*** *** CONSERVATIVE 20.58 MPa PRINTED STRENGTH IS 1800 mm, *** AND AT
*** *** THE TDS's 27.30 MPa IT IS 1200 mm. *** *** THE POINT BELOW
*** *** HOLDS AT BOTH. ***

*** THE FOUR PARAMETERS, AND WHY EACH ONE IS NOW HERE:
***
*** *** THE UNIT COUNT 52 -> 30. *** The unit count TRADES THE BORE
*** *** AGAINST THE CORE: more units mean a smaller sag (so the bore
*** *** fits) but a shorter free span (so the core is thinner and its
*** *** stress rises), while the root's moment does not fall. MEASURED at
*** *** 1600 mm, the base 65 and the tip 13: n = 40 gives the core
*** *** 1.3857 and the bore +0.508; n = 48 gives 1.3354 and +1.304;
*** *** n = 56 gives 1.2636 and +1.822. The core FALLS MONOTONICALLY
*** *** with n while the bore RISES. See
*** *** [[the-unit-count-trades-the-bore-against-the-core]].
***
*** *** THE TIP 8.8 -> 16.0. *** The tip's diameter sets the tip drum's
*** *** radius, the cable hole's radius, the moment arm and the drum's
*** *** length, AND the seat's neck is capped by the spigot's root,
*** *** which is capped by the drum's radius -- so a fatter tip gives
*** *** the tip-side joints a fatter neck and RAISES THE BALANCE. It
*** *** also moves the core: the tip 16 gives the core 1.5258x where
*** *** the tip 12 gives 1.4894x.
***
*** *** THE LENGTH 2600 -> 1800. *** The length raises the core's margin
*** *** because the root's torque DOES NOT CONTAIN THE ARM LENGTH
*** *** (tau_root = t_tip * r_spool * e^(mu*dTheta*(n-1)), and
*** *** dTheta*(n-1) IS the fixed 1230 deg), so the moment arm grows
*** *** with the length while the moment does not.
***
*** *** THE BASE -- NEW, AND IT WAS A GLOBAL. *** 120 -> 105 mm. The
*** *** base's diameter sets the taper, the taper sets the root drum's
*** *** length, the root drum's length sets the free arc's radius, and
*** *** the arc sets the core's radius: the base 65 gives the root drum
*** *** 72.80 mm and the margin 1.3857x, the base 135 gives 93.70 mm and
*** *** 1.4485x. But the base is ALSO THE LENGTH's FLOOR -- at the base
*** *** 135 and 160 the 1000 mm and 1200 mm arms report "no solution for
*** *** p: the span is outside the layout's reachable range". AN ARM
*** *** CANNOT BE SHORTER THAN ITS OWN ROOT. See
*** *** [[the-root-diameter-was-a-global-and-a-lever]].

*** AND THE POINT IS PROVEN, NOT ASSUMED: *** "_design_point.py" reports
*** *** the core 1.5258x, the balance 1.5402x, the d/D 14.3893, the
*** *** bore's slack +0.7495 mm, nine print segments with the longest
*** *** at 229.74 mm and the largest at 105.00 mm (so it FITS the
*** *** 250 x 210 mm bed), no binding constraint, and its NEGATIVE
*** *** CONTROL FIRES -- the tip 12 FAILS the bore. See
*** *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]].
"""

import io

p = 'v30_const.py'
raw = io.open(p, 'r', encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in raw else '\n'

# ---- THE UNIT COUNT ----
old = "N_UNITS = 52"
new = """#: *** (2026-12-03) *** THE UNIT COUNT IS 30, *** not 52. *** THE UNIT
#: *** COUNT TRADES THE BORE AGAINST THE CORE -- MORE UNITS MEAN A
#: *** SMALLER SAG (SO THE BORE FITS) BUT A SHORTER FREE SPAN (SO THE
#: *** CORE IS THINNER AND ITS STRESS RISES), *** WHILE THE ROOT's
#: *** MOMENT DOES NOT FALL. *** MEASURED AT 1600 mm, THE BASE 65 AND
#: *** THE TIP 13: *** n = 40 GIVES THE CORE 1.3857 AND THE BORE
#: *** +0.508; n = 48 GIVES 1.3354 AND +1.304; n = 56 GIVES 1.2636 AND
#: *** +1.822. *** THE CORE FALLS MONOTONICALLY WITH n WHILE THE BORE
#: *** RISES. *** SEE [[the-unit-count-trades-the-bore-against-the-core]].
N_UNITS = 30"""
assert raw.count(old) == 1, ("N_UNITS", raw.count(old))
raw = raw.replace(old, new)

# ---- THE LENGTH ----
old = "ARM_LENGTH_MM = 2600.0"
new = """#: *** (2026-12-03) *** THE LENGTH IS 1800 mm, *** not 2600. *** THE
#: *** LENGTH RAISES THE CORE's MARGIN *** BECAUSE THE ROOT's TORQUE
#: *** DOES NOT CONTAIN THE ARM LENGTH *** (tau_root = t_tip * r_spool
#: *** * e^(mu*dTheta*(n-1)), *** AND dTheta*(n-1) IS THE FIXED 1230
#: *** DEG), *** SO THE MOMENT ARM GROWS WITH THE LENGTH WHILE THE
#: *** MOMENT DOES NOT. *** *** 1800 mm IS THE SHORTEST ARM THAT CLEARS
#: *** ALL FOUR CONSTRAINTS AT THE CONSERVATIVE 20.58 MPa PRINTED
#: *** STRENGTH; *** AT THE TDS's 27.30 MPa THE SHORTEST IS 1200 mm,
#: *** AND THIS POINT CLEARS BOTH. *** SEE
#: *** [[the-arm-length-floor-is-set-by-the-strength-number]].
ARM_LENGTH_MM = 1800.0"""
assert raw.count(old) == 1, ("LENGTH", raw.count(old))
raw = raw.replace(old, new)

# ---- THE TIP ----
old = "TIP_DIA_MM = 8.8"
new = """#: *** (2026-12-03) *** THE TIP IS 16.0 mm, *** not 8.8. *** THE TIP's
#: *** DIAMETER SETS THE TIP DRUM's RADIUS, THE CABLE HOLE's RADIUS,
#: *** THE MOMENT ARM AND THE DRUM's LENGTH, *** AND THE SEAT's NECK IS
#: *** CAPPED BY THE SPIgot's ROOT, *** WHICH IS CAPPED BY THE DRUM's
#: *** RADIUS -- *** SO A FATTER TIP GIVES THE TIP-SIDE JOINTS A
#: *** FATTER NECK AND RAISES THE BALANCE. *** MEASURED AT 1800 mm, THE
#: *** BASE 105 AND n = 30: *** THE TIP 16 GIVES THE CORE 1.5258x AND
#: *** THE BALANCE 1.5402x, *** AND THE TIP 12 GIVES 1.4894x AND
#: *** FAILS THE BORE. *** SEE
#: *** [[the-two-levers-are-the-unit-count-and-the-tip]].
TIP_DIA_MM = 16.0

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
BASE_DIA_MM = 105.0"""
assert raw.count(old) == 1, ("TIP", raw.count(old))
raw = raw.replace(old, new)

io.open(p, 'w', encoding='utf-8', newline='').write(raw)
print("THE DESIGN POINT MOVED: 30 units, 1800 mm, the tip 16.0, the base 105.0")
