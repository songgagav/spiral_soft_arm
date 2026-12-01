"""PATCH: THE DESIGN POINT, INTO `v30_const`.

*** (2026-12-01) *** The design point is 52 units / 2600 mm / the tip
*** Ø8.8, and it is the FIRST point that clears all FIVE constraints:
*** the core's margin, the seat's balance, the rope's bend, the bore
*** fits inside the drum, and the layout solving at all.

*** THE HISTORY, BECAUSE IT IS THE REASON FOR EVERY NUMBER: ***

*** | the point | why it was replaced |
*** |---|---|
*** | 42 units / 1000 mm / Ø5.0 | the V29's shape, carried over; never solved at the user's material |
*** | 19 units / 1800 mm / Ø8.8 | the frontier sweep's shortest closing arm; **FAILED when it was actually built** -- the bore was 112.54 mm on a drum of 51.89 mm |
*** | 52 units / 2600 mm / Ø8.8 | clears all five constraints |

*** AND THE FIFTH CONSTRAINT IS WHAT DECIDED IT: *** the core's bore
*** must fit INSIDE the drum. *** The bore must hold the core's SAG,
*** and the sag grows with the drum's length, and the drum's length
*** grows with the arm while its radius follows the taper law. *** So
*** the bore outgrows the drum, and the design point has to move.
"""
import io

P = "v30_const.py"
src = io.open(P, "r", encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in src else "\n"


def rep(old, new):
    global src
    o = old.replace("\n", nl)
    n = new.replace("\n", nl)
    assert o in src, "NOT FOUND: " + old[:80]
    src = src.replace(o, n, 1)


rep("""#: *** (2026-12-01) *** THE DESIGN POINT MOVED FROM 30 TO 19. *** The
#: *** 30-unit layout was the V29's shape carried over; it was NEVER
#: *** SOLVED AT THE USER's MATERIAL. *** The full design sweep (the
#: *** length 1600-2400 mm x the tip 6.0-8.8 mm x 16-24 units, every
#: *** layout solved with the CORE LAW) found:
#: ***
#: *** | the len | the tip | n | the core | the margin | the balanced | the d/D |
#: *** |---|---|---|---|---|---|---|
#: *** | 1800 | 8.8 | 19 | 13.5389 MPa | 1.5201x | 2.0695x | 17.36 |
#: *** | 1900 | 8.8 | 22 | 13.3607 | 1.5403x | 2.1092x | 14.86 |
#: *** | 2000 | 8.8 | 22 | 12.7924 | 1.6088x | 2.1828x | 15.65 |
#: *** | 2400 | 8.8 | 19 | 10.6322 | 1.9356x | 2.5060x | 23.34 |
#: ***
#: *** *** AND THE UNIT COUNT IS NOT FREE: *** the core's law is
#: *** `sigma = const * M^0.25 * E^0.75 * R^-0.75`, so the unit count
#: *** and the joint's turn do not appear at all -- they only move the
#: *** layout, which moves M and R. *** FEWER UNITS MEANS LONGER DRUMS
#: *** MEANS A BIGGER ARC RADIUS MEANS A LOWER STRESS. *** So fewer
#: *** units is better, down to the point where the layout has no
#: *** solution. *** See [[the-frontier-is-1800mm-not-2000mm]].
N_UNITS = 19""",
    """#: *** (2026-12-01) *** THE DESIGN POINT IS 52 UNITS. *** It was 30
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
N_UNITS = 52""")

rep("""#: *** 1800 mm IS THE SHORTEST LENGTH THAT CLOSES ALL THREE
#: *** CONSTRAINTS, and it closes with exactly ONE design. *** See
#: *** [[the-frontier-is-1800mm-not-2000mm]].
ARM_LENGTH_MM = 1800.0""",
    """#: *** 2600 mm IS THE LENGTH AT THE DESIGN POINT, *** and it is a
#: *** genuine trade: a longer arm gives a better core's margin (more
#: *** units and a longer free span) and a WORSE wall (longer drums,
#: *** more sag). *** At 2400 mm the core is short of the safety factor
#: *** and at 2800 mm the bore does not fit. *** See
#: *** [[v30-the-bore-must-fit-inside-the-drum]].
ARM_LENGTH_MM = 2600.0""")

rep("""#: the joint's turn, degrees. *** NOT A FREE NUMBER: *** it is the
#: contract's 1230 deg spread over the joints, and the unit count is
#: what makes it 68.3333 deg rather than 30.""",
    """#: the joint's turn, degrees. *** NOT A FREE NUMBER: *** it is the
#: contract's 1230 deg spread over the joints, and the unit count is
#: what makes it 24.1176 deg rather than 30.""")

io.open(P, "w", encoding="utf-8", newline="").write(src)
print("patched v30_const.py")
