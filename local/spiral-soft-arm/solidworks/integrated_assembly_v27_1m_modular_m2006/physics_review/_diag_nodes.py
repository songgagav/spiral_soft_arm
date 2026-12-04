import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v29_arm

n = 36
dth = 1230.0 / 35
TIP = 8.8
BASE = 120.0

lay = v29_arm.solve(verbose=False, n_units=n, dtheta_deg=dth, tip_dia_mm=TIP,
                    length_mm=1600.0, base_dia_mm=BASE)
holder = vl.the_bore_law_holder(lay)
nodes = vl.the_bore_nodes(holder.radii, holder.sags, holder.angles,
                          holder.spans)

print("THE NODE LIST AROUND THE ROOT (the last 8 nodes)", flush=True)
for i, (x, v) in enumerate(nodes[-8:]):
    print("  %3d %14.6f %14.6f" % (len(nodes) - 8 + i, x, v), flush=True)
print()
print("THE UNITS 32-35 SPANS", flush=True)
for j in (32, 33, 34, 35):
    u = lay.unit(j)
    print("  the unit %2d: %14.6f -> %14.6f  the bore %14.6f"
          % (j, u.x_start, u.x_end, holder.the_bore(j)), flush=True)
print()
print("THE NODE X's MUST BE STRICTLY INCREASING", flush=True)
bad = 0
for i in range(len(nodes) - 1):
    if nodes[i + 1][0] <= nodes[i][0]:
        bad += 1
        print("  *** NOT INCREASING at the node %d: %.9f -> %.9f  (%.3e)"
              % (i, nodes[i][0], nodes[i + 1][0],
                 nodes[i + 1][0] - nodes[i][0]), flush=True)
print("  the non-increasing pairs: %d of %d" % (bad, len(nodes) - 1),
      flush=True)
print()
print("AND THE SPANS' OWN ORDER", flush=True)
bad2 = 0
for j in range(n - 1):
    if lay.unit(j).x_end > lay.unit(j + 1).x_start + 1e-12:
        bad2 += 1
        print("  *** THE UNIT %d's END (%14.6f) IS PAST THE UNIT %d's "
              "START (%14.6f) ***" % (j, lay.unit(j).x_end, j + 1,
                                      lay.unit(j + 1).x_start), flush=True)
print("  the overlapping pairs: %d of %d" % (bad2, n - 1), flush=True)
