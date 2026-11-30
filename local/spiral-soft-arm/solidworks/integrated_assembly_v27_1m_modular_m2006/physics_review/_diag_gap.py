"""DIAGNOSE THE GAP's CHANNEL's END MISMATCH."""
import sys
import math
sys.path.insert(0, '.')
import v30_layout as vl
import v30_spine
import v30_cad as cad
import v29_arm
import _v30_gap_channel as gc

lay = vl.the_layout()
spine = v30_spine.Spine(lay)
n = lay.unit_count

print("the spans: %d, the units: %d" % (len(spine.spans), n))
print("the azimuths: %s" % (cad.CABLE_AZIMUTHS,))
print()
for j in (0, 1, 5, 15, 26, 27, 28):
    if j >= len(spine.spans):
        continue
    for azimuth in cad.CABLE_AZIMUTHS:
        axis = gc.the_gap_axis(lay, spine, j, azimuth)
        ex, ey, _ = gc.the_drum_channel_axis(lay, spine, j, azimuth,
                                             "the tip-ward face")
        d1 = math.hypot(axis[0][0] - ex, axis[0][1] - ey)
        ex2, ey2, _ = gc.the_drum_channel_axis(lay, spine, j, azimuth,
                                               "the root-ward face")
        d2 = math.hypot(axis[-1][0] - ex2, axis[-1][1] - ey2)
        u = lay.unit(j)
        x_tip = u.x_start + u.length
        x_root = lay.unit(j + 1).x_start
        rc_tip = v29_arm.the_channel_axis(lay, x_tip)
        rc_root = v29_arm.the_channel_axis(lay, x_root)
        print("j=%2d az=%5.1f: the tip-ward end %8.4f mm, the root-ward "
              "end %8.4f mm | r_c the tip %.4f the root %.4f | a1 %.4f a2 "
              "%.4f" % (j, azimuth, d1, d2, rc_tip, rc_root,
                        spine.spans[j]["a1"], spine.spans[j]["a2"]))
    print()
