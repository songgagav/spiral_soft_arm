"""Check our 1 m layout against the PAPER's stated 1 m robot."""
import math, sys, io
sys.stdout=io.TextIOWrapper(sys.stdout.buffer,encoding='utf-8',errors='replace')
from v28_design import solve_for_target
from v28_build import CORE_SCALE, build_arm, Dovetail
from v28_design import core_profile_uniform_curl

# paper: "a 1-m-long robot, 42 units, with a tip/base diameter of 5 mm/12 cm"
# tip/base DIAMETER -> radius 2.5 / 60 mm
lay = solve_for_target(length_mm=1000.0, root_drum_radius_mm=60.0,
                       tip_drum_radius_mm=2.5, dtheta_deg=30, p=0.5,
                       elastic_percent=1.0)
print("our layout: %d units, length %.2f mm" % (lay.unit_count, lay.length_mm))
print("  taper angle %.3f deg" % math.degrees(2*math.atan(lay.b)))
print("  gamma per unit %.6f" % math.exp(lay.b*math.radians(lay.dtheta_deg)))
print("  root drum R %.2f -> D %.1f ; tip drum R %.2f -> D %.1f"
      % (lay.root_drum_radius_mm, 2*lay.root_drum_radius_mm,
         lay.tip_drum_radius_mm, 2*lay.tip_drum_radius_mm))
print("  paper: 42 units, 1 m, tip/base DIAMETER 5 mm / 12 cm")
print()
# what unit count would give exactly 1 m with these radii?
import v28_design as vd
print("sweep of (dtheta, unit_count) -> length:")
for n in (41,42,43,44):
    for dt in (30,):
        try:
            l2 = solve_for_target(length_mm=1000.0, root_drum_radius_mm=60.0,
                                  tip_drum_radius_mm=2.5, dtheta_deg=dt, p=0.5,
                                  elastic_percent=1.0, unit_count=n)
            print("   n=%d dt=%d -> %d units, %.2f mm, taper %.3f deg"
                  % (n, dt, l2.unit_count, l2.length_mm, math.degrees(2*math.atan(l2.b))))
        except Exception as e:
            print("   n=%d dt=%d -> %s" % (n, dt, e))
