"""THE ARM's REACH -- THE CONSTRAINT THE SWEEP CANNOT SEE.

*** (2026-12-01) *** The sweep found that the core's margin RISES
*** steadily with the arm's length (18.63 MPa at 1300 mm, and the
*** trend says ~13.7 MPa -- the allowable -- somewhere near 2000 mm).
*** *** AND THAT IS A PROBLEM, NOT A SOLUTION: *** the user's arm is
*** a FIXED-BASE LAB GRASPING ARM. *** A 2 m arm is not a 1 m arm.
*** And a curled spiral arm's REACH is not its material length -- the
*** 1230 deg of curl folds it into a log spiral, so the tip comes back
*** toward the axis.
***
*** *** SO THE REACH MUST BE COMPUTED, *** and the sweep's "longer is
*** safer" result has to be weighed against it. *** The question is:
*** for a given material length, where does the tip actually END UP,
*** and how far can it REACH when it is deployed to grasp? ***

*** AND THE ANSWER HAS A SHARP CONSEQUENCE: *** the arm's material
*** length is NOT the reach. *** The reach is the spiral's extent. ***
*** So "make the arm longer to relieve the core" and "keep the arm
*** compact enough to grasp with" are in DIRECT TENSION -- and the
*** design point has to be chosen where BOTH are satisfied.

*** THE MEASUREMENT: *** the spine's tip position, relative to the
*** base, at the design point's full curl -- and the SPREAD of the
*** whole arm, which is the volume of space the arm can reach into.
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_spine


def the_report(n, tip, length):
    dtheta = vc.TOTAL_CURL / (n - 1)
    lay = vl.the_layout(n_units=n, dtheta_deg=dtheta, tip_dia_mm=tip,
                        length_mm=length)
    spine = v30_spine.Spine(lay)

    # the base's centre, and the spine's tip
    base = (0.0, 0.0)
    the_tip_pt = spine.tip

    # the arm's SPREAD: the maximum distance of any spine point from
    # the base's centre, and the bounding box
    pts = []
    for sp in spine.spans:
        for k in range(21):
            t = sp["a1"] + sp["a2"] * k / 20.0
            p = spine.the_arc_point(sp["j"], t)
            pts.append(p)
    pts.append(the_tip_pt[:2])
    rmax = max(math.hypot(p[0] - base[0], p[1] - base[1]) for p in pts)
    xmin = min(p[0] for p in pts)
    xmax = max(p[0] for p in pts)
    ymin = min(p[1] for p in pts)
    ymax = max(p[1] for p in pts)

    # the tip's distance from the base -- the "curl-in" reach
    d_tip = math.hypot(the_tip_pt[0] - base[0], the_tip_pt[1] - base[1])

    # the FULL extent if the arm were STRAIGHT: the material length
    return {
        "the_n": n, "the_tip_dia": tip, "the_length": length,
        "the_dtheta": lay.dtheta_deg,
        "the_material_len": length,
        "the_tip_x": the_tip_pt[0], "the_tip_y": the_tip_pt[1],
        "the_tip_distance": d_tip,
        "the_spread_rmax": rmax,
        "the_bbox": (xmax - xmin, ymax - ymin),
        "the_axial": spine.axial,
        "the_arc_len": spine.arc_len,
    }


if __name__ == "__main__":
    print("=" * 116)
    print("THE ARM's REACH, AT THE FULL 1230 deg CURL")
    print("=" * 116)
    print()
    print("  %-6s %-6s %-5s %-11s %-11s %-11s %-13s %-11s"
          % ("the len", "the tip", "n", "the material", "the tip's d",
             "the spread", "the bounding box", "the axial"))
    for n, tip, length in (
            (30, 5.0, 1000), (24, 8.8, 1000), (23, 8.8, 1200),
            (22, 8.8, 1300), (22, 8.8, 1500), (22, 8.8, 1800),
            (22, 8.8, 2000), (22, 8.8, 2400), (20, 8.8, 2400)):
        try:
            r = the_report(n, tip, length)
        except Exception as e:
            print("  %-6.0f %-6.1f %-5d: FAILED %s"
                  % (length, tip, n, str(e)[:50]))
            continue
        bb = r["the_bbox"]
        print("  %-6.0f %-6.1f %-5d %-11.1f %-11.3f %-11.3f %-13s %-11.1f"
              % (r["the_length"], r["the_tip_dia"], r["the_n"],
                 r["the_material_len"], r["the_tip_distance"],
                 r["the_spread_rmax"],
                 "%.0f x %.0f" % (bb[0], bb[1]), r["the_axial"]))
    print()
    print("  *** THE TIP's DISTANCE IS THE CURLED REACH: *** the 1230 deg")
    print("  *** of curl folds the arm into a log spiral, so the tip comes")
    print("  *** back toward the axis. *** And the MATERIAL LENGTH is what")
    print("  *** the core's stress is sized from. *** So the two are")
    print("  *** DIFFERENT QUANTITIES, and a longer arm is not a longer")
    print("  *** reach. ***")
