"""THE FIX: THE GAP's LAW MUST USE A DEFINED BORE, NOT A RAMPED ONE.

*** (2026-12-03) *** THE ROOT CAUSE, MEASURED: ***

*** *** THE GAP BETWEEN TWO UNITS IS `g = the_gap_law(dth, cell_len,
*** *** bore_r(x_joint), k_drum)`, *** AND `x_joint = X[j] + c_j` -- THE
*** *** END OF THE CELL, *** WHICH IS **IN THE GAP**. *** *** AND WITH
*** *** THE CONTINUOUS LAW, THE BORE IN THE GAP IS THE **RAMP** BETWEEN
*** *** THE TWO UNITS, *** SO THE GAP's LAW SEES A VALUE THAT DEPENDS ON
*** *** WHERE IN THE RAMP THE JOINT FALLS. ***

*** *** AND THE MEASUREMENT SHOWS THE DAMAGE: *** the separation came
*** *** out NEGATIVE *** (-0.261830 mm and -19.283103 mm), *** so the
*** *** units OVERLAP, *** and the trim's bisection lands on whichever
*** *** side of the ramp it finds. ***

*** *** *** BUT THE POINT IS DEEPER THAN THE RAMP: *** THE GAP's LAW
*** *** *** NEEDS A SINGLE, WELL-DEFINED BORE. *** A bore that DEPENDS
*** *** *** ON WHERE THE JOINT FALLS MAKES THE WHOLE LAYOUT A FIXED
*** *** *** POINT WITH A DISCONTINUITY IN IT, *** because the joint's
*** *** *** position moves with the separation. *** SEE
*** *** *** [[the-span-function-has-a-jump-discontinuity]].

*** *** SO THE CURE IS: *** THE GAP's LAW USES **THE JOINT's OWN BORE**
*** *** -- THE MAXIMUM OF THE TWO UNITS it separates, *** WHICH IS THE
*** *** BORЕ THAT THE JOINT ACTUALLY HAS TO CLEAR. *** *** That is a
*** *** SINGLE VALUE, *** it does not move with the joint's position,
*** *** and it is the physically right one: *** the joint's wedge opens
*** *** at the larger of the two bores. ***

*** *** AND THE VALUE IS THE SAME ONE THE LAW USES AT THE BOUNDARY, *** so
*** *** the two agree. *** SEE [[a-third-copy-of-a-constant-is-the-signal-
*** *** to-make-it-an-import]].
"""

import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v29_arm

n = 36
dth = 1230.0 / 35
TIP = 8.8
BASE = 120.0

b = math.log(BASE / TIP) / ((n - 1) * math.radians(dth))

lay = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dth, tip_dia_mm=TIP,
                    length_mm=1600.0, base_dia_mm=BASE)
holder = vl.the_bore_law_holder(lay)
cached = vl.the_bore_law_cached(holder)

print("THE JOINT's OWN BORE vs THE RAMPED ONE AT THE JOINT", flush=True)
print("=" * 100, flush=True)
print()
print("  %4s %14s %14s %14s %14s"
      % ("j", "the joint at", "the ramped bore", "the joint's own",
         "the gap's law"), flush=True)
print()

for j in (30, 31, 32, 33, 34):
    xj = lay.unit(j).x_end
    ramped = cached(xj)
    own = max(holder.the_bore(j), holder.the_bore(j + 1))
    g = v29_arm.the_gap_law(dth, lay.unit(j).length, own, 0.0)
    print("  %4d %14.6f %14.6f %14.6f %14.6f"
          % (j, xj, ramped, own, g), flush=True)

print()
print("  *** AND THE TRIMS' SUM, TOO: ***", flush=True)
for j in (33, 34):
    u = lay.unit(j)
    print("  the joint %d/%d: the trim_r %10.6f the trim_a %10.6f  the sum "
          "%10.6f" % (j, j + 1, u.trim_r, lay.unit(j + 1).trim_a,
                      u.trim_r + lay.unit(j + 1).trim_a), flush=True)
