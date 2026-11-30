"""WHAT IS THE GAP's CHANNEL's END RESIDUAL, EXACTLY?"""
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

for j in (0, 15, 27):
    sp = spine.spans[j]
    dr = spine.the_drum(j)
    print("j=%2d: the span's a1=%.4f a2=%.4f, the sag %.4f mm, R %.3f"
          % (j, sp["a1"], sp["a2"], sp["sag"], sp["R"]))
    # the drum's channel's exit at its ROOT-ward face, in the spine's
    # frame: the drum is straight along its own axis
    dr2 = spine.the_drum(j + 1)
    for name, drum, face_x in (
            ("drum j's root face", dr, lay.unit(j).x_start + lay.unit(j).length),
            ("drum j+1's tip face", dr2, lay.unit(j + 1).x_start)):
        r_c = v29_arm.the_channel_axis(lay, face_x)
        # the face's position, and the drum's axis direction
        if name.startswith("drum j's"):
            p = drum["p_root"]
            ang = drum["ang"]
        else:
            p = drum["p_tip"]
            ang = drum["ang"]
        print("    %-20s at (%.4f, %.4f), the axis %.4f deg, r_c %.4f"
              % (name, p[0], p[1], math.degrees(ang), r_c))
    # the gap's axis's ends
    for azimuth in (0.0,):
        axis = gc.the_gap_axis(lay, spine, j, azimuth)
        ex, ey, _ = gc.the_drum_channel_axis(lay, spine, j, azimuth,
                                             "the tip-ward face")
        ex2, ey2, _ = gc.the_drum_channel_axis(lay, spine, j, azimuth,
                                               "the root-ward face")
        print("    the gap's axis's start (%.4f, %.4f), the end (%.4f, %.4f)"
              % (axis[0][0], axis[0][1], axis[-1][0], axis[-1][1]))
        print("    the arc at t=a1:  (%.4f, %.4f)" % (ex, ey))
        print("    the arc at t=TH:  (%.4f, %.4f)" % (ex2, ey2))
    print()
