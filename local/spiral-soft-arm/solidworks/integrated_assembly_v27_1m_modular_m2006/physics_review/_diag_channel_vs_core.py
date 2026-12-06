"""DOES THE CABLE's CHANNEL FIT AGAINST THE CORE?

*** (2026-12-01) *** The gap's channel is the rope's path across the
*** joint. *** Its radius from the core's centrelines is `r_c` -- the
*** MOMENT ARM -- the same radius at which the cable runs inside the
*** drum. *** So the question is: *** across the gap, is that path
*** inside the CORE's material? *** If `r_c < r_core`, the rope runs
*** through the rod -- a hard stop. *** And the rod is the load path,
*** so it is the last place a collision could hide.
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v29_arm
import v30_spine

lay = vl.the_layout()
n = lay.unit_count
lengths = [u.length for u in lay.units]
gaps = [vl.the_span_gap(lay, j) for j in range(n)]
M = vl.the_accumulated_moments(lay)
radii, bonds = vl.the_core_radii(lay, lengths, gaps, M)

print("THE CABLE's CHANNEL vs THE CORE, at every drum")
print("=" * 78)
print()
print("  %-4s %10s %10s %10s %10s %8s" %
      ("j", "r_core", "r_c(tip)", "r_out", "the wall", "r_c<r_core"))
print()
worst = 1e9
worst_j = -1
for j in range(n):
    u = lay.unit(j)
    x_face = u.x_start + u.length
    r_c = v29_arm.the_channel_axis(lay, x_face)
    r_h = v29_arm.the_channel_radius(lay, x_face)
    r_out = u.r_out_max
    slack = r_c - radii[j]
    if slack < worst:
        worst, worst_j = slack, j
    if j % max(1, n // 12) == 0 or j == n - 1:
        print("  %-4d %10.4f %10.4f %10.4f %10.4f %8s" %
              (j, radii[j], r_c, r_out, r_h, "YES" if slack < 0 else "no"))
print()
print("  the tightest clearance (r_c - r_core): %.4f mm at the unit %d"
      % (worst, worst_j))
print()
print("  *** IF THIS IS NEGATIVE, THE ROPE RUNS THROUGH THE ROD "
      "ACROSS THE JOINT: ***")
print("  *** the gap's channel cannot be cut, because the core is "
      "already there. ***")
