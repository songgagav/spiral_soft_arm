"""THE DESIGN AT THE NEW LAYOUT -- THE WHOLE CHAIN, RE-VERIFIED.

*** THE LAYOUT HAS BEEN RE-SOLVED AT 30 UNITS / 42.4138 deg / 95A, and
*** the arc's geometry changed with the turn (the sag at the first drum
*** went from 5.96 to 8.63 mm, a 45 % change), so EVERY number has to
*** be re-measured against the NEW layout -- not against a probe that
*** used the old module-level turn. ***
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_seat as seat
import v29_print_segments as ps
from v30_drum import the_unit_geometry

STRENGTH = vc.STRENGTH
SAFETY = seat.SAFETY

lay = vl.the_layout()
n = lay.unit_count
theta = math.radians(lay.dtheta_deg)
lengths = [u.length for u in lay.units]
gaps = [vl.the_span_gap(lay, j) for j in range(n)]
m_acc = vl.the_accumulated_moments(lay)
radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)

print("=" * 100)
print("THE DESIGN AT THE NEW LAYOUT")
print("=" * 100)
print()
print("  the units: %d, the turn: %.4f deg, the span: %.4f mm"
      % (n, lay.dtheta_deg, lay.length_mm))
print("  the core's modulus: %.0f MPa, the strength: %.0f MPa"
      % (vc.E, STRENGTH))
print()

# ---- the core ------------------------------------------------------------
worst_core = 0.0
worst_j = -1
for j in range(n):
    s = 4.0 * m_acc[j] / (math.pi * radii[j] ** 3)
    if s > worst_core:
        worst_core, worst_j = s, j
print("  THE CORE")
print("     the worst stress: %.3f MPa (the unit %d), the margin %.4fx"
      % (worst_core, worst_j, STRENGTH / worst_core))
print("     the tip's core r: %.4f mm, the root's: %.4f mm"
      % (radii[0], radii[-1]))
print()

# ---- the segments and the seams -----------------------------------------
segs, _, _ = ps.the_segments(lay)
joints = ps.the_joints(lay, segs)
print("  THE SEAMS: %d segments, %d seams" % (len(segs), len(segs) - 1))
print()
print("  %-6s %-11s %-11s %-11s %-11s %-11s %-11s %-9s"
      % ("the unit", "the reach", "l_free", "r_seat", "r_core",
         "sigma_core", "sigma_seat", "the margin"))
worst_seat = 0.0
worst_seat_margin = 1e9
for jd in joints:
    x = jd["the_x_mm"]
    idx = None
    for k in range(n):
        u = lay.unit(k)
        if u.x_start <= x <= u.x_start + u.length:
            idx = k
            break
    R, a1, sag = the_unit_geometry(lengths[idx], gaps[idx], bonds[idx])
    l_free = R * theta
    res = seat.the_seat_design(m_acc[idx], theta, l_free,
                               lengths[idx] + gaps[idx], vc.E,
                               jd["the_spigot_length_mm"])
    if res is None:
        print("  %-6d *** NO DESIGN ***" % idx)
        continue
    worst_seat = max(worst_seat, res["the_sigma_seat"])
    worst_seat_margin = min(worst_seat_margin, res["the_balanced"])
    print("  %-6d %-11.4f %-11.4f %-11.4f %-11.4f %-11.3f %-11.3f %-9.3f"
          % (idx, jd["the_spigot_length_mm"], l_free, res["the_r_seat"],
             res["the_r_core"], res["the_sigma_core"],
             res["the_sigma_seat"], res["the_balanced"]))
print("  *** the seat's worst: %.3f MPa, the balanced margin %.3fx ***"
      % (worst_seat, worst_seat_margin))
print()

# ---- the tensions --------------------------------------------------------
tens = vl.the_tensions(n, lay.dtheta_deg)
print("  THE TENSIONS")
print("     the tip: %.6f N, the root: %.6f N" % (tens[0], tens[-1]))
print("     the growth: %.4fx" % (tens[-1] / tens[0]))
print()

# ---- the motor -----------------------------------------------------------
tau = tens[-1] * vc.SPOOL_R / 1000.0
print("  THE MOTOR")
print("     the torque: %.4f N*m (the M2006 has 0.78 N*m) -> %.1f %%"
      % (tau, 100.0 * tau / 0.78))
print()

# ---- the segments' geometry ---------------------------------------------
print("  THE SEGMENTS")
for s in segs:
    print("     the units %2d..%2d: the length %8.3f mm, the dia %7.3f mm"
          % (s.unit_first, s.unit_last, s.length_mm, 2 * s.max_radius_mm))
print()

# ---- the mass ------------------------------------------------------------
vol = 0.0
for j in range(n):
    u = lay.unit(j)
    vol += math.pi * u.r_out_max ** 2 * u.length * 0.30
core_mass = sum(math.pi * radii[j] ** 2
                 * (bonds[j] + (lambda R: R * theta)(
                     the_unit_geometry(lengths[j], gaps[j], bonds[j])[0]))
                 for j in range(n)) * vc.TPU_DENSITY
print("  THE MASS")
print("     the core: %.1f g" % core_mass)
print("     the arm (a 30 %% shell): %.1f g" % (vol * vc.TPU_DENSITY))
print()
print("  *** THE DESIGN AT THE NEW LAYOUT: the core %.3fx, the seat %.3fx ***"
      % (STRENGTH / worst_core, worst_seat_margin))
