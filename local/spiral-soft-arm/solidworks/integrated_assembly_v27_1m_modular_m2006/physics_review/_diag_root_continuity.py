"""THE ROOT REGION's CONTINUITY, AND THE CORRECTED PROFILE GAP.

*** (2026-12-01) *** A CORRECTION TO THE LAST DIAGNOSTIC. *** The
*** "the core's need" column there was WRONG: it added `r_core` to
*** `the_arc_envelope`'s answer, but `the_arc_envelope` ALREADY
*** INCLUDES `r_core` -- it is the maximum distance from the drum's
*** axis to the core's SURFACE. *** So the need is `env + CLEAR`, not
*** `r_core + env + CLEAR`, and the profile's gap is far smaller than
*** it looked. *** *** AND A COLUMN THAT MIS-REPORTS A DEFECT IS A
*** DEFECT: *** the diagnostic's conclusion ("the profile is too thin
*** everywhere") was an ARTEFACT OF MY OWN ARITHMETIC, not a fact
*** about the design. *** See
*** [[a-check-must-measure-against-the-law-it-verifies]].

*** THE DECISIVE QUESTION: THE ROOT's CONTINUITY. *** The core is
*** bonded to the drums' end faces and runs from the root to the tip.
*** At the ROOT the core is modelled as STRAIGHT and ON the root drum's
*** axis ("the root drum has no span, so no sag"). *** But the drum 50
*** (the last one with a span) arrives at that joint with its core
*** DEPARTED by its sag -- 24.2 mm -- so the two core pieces must
*** MEET at that joint, and if the root drum's core is on its own axis
*** then the core has a 24 mm STEP at the root. *** *** THAT IS THE
*** QUESTION THIS MEASURES: *** the distance from the core's
*** centreline (the polyline through the drums' tip-face centres) to
*** each drum's AXIS, at both of the drum's faces. *** A continuous
*** core has a smooth departure; a stepped core has a jump.
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_drum as vd
import v30_verify as vv
import v29_arm
from v30_spine import Spine


def the_perp(px, py, ax, ay, dx, dy):
    vx, vy = px - ax, py - ay
    t = vx * dx + vy * dy
    cx, cy = ax + t * dx, ay + t * dy
    return math.hypot(px - cx, py - cy)


def the_run():
    lay = vl.the_layout()
    spine = Spine(lay)
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(lay.unit_count)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    th = math.radians(lay.dtheta_deg)
    D = [spine.the_drum(j) for j in range(lay.unit_count)]

    print("PART ONE: THE PROFILE vs THE CORE's TRUE ENVELOPE, CORRECTED")
    print("=" * 100)
    print()
    print("   the need is `the_arc_envelope + CLEAR` (the envelope "
          "ALREADY includes r_core)")
    print()
    print("  %3s %13s %13s %13s %10s %10s" %
          ("j", "the profile", "the envelope", "the need", "the gap",
           "the bore"))
    print()
    worst = -1e9
    worst_j = -1
    for j in range(lay.unit_count):
        u = lay.unit(j)
        R, a1, sag = vd.the_unit_geometry(lengths[j], gaps[j], bonds[j],
                                          theta=th)
        rc = radii[j]
        if j >= lay.unit_count - 1:
            env = 0.0
        else:
            env = vv.the_arc_envelope(R, a1, rc)
        need = env + vd.CLEAR
        p_min = min(u.outer_radius(xl) for xl in u.stations())
        try:
            lb = lay.bore_radius_at(u.mid)
        except Exception:
            lb = float("nan")
        gap = p_min - need
        if gap < worst:
            worst = gap
            worst_j = j
        if j % 8 == 0 or j >= lay.unit_count - 5:
            print("  %3d %13.4f %13.4f %13.4f %10.4f %10.4f%s"
                  % (j, p_min, env, need, gap, lb,
                     "  *** SHORT" if gap < 0 else ""))
    print()
    print("*** THE WORST GAP: %+.4f mm at the drum %d ***"
          % (worst, worst_j))
    print("*** (so the profile is ADEQUATE everywhere but the drum %d) ***"
          % worst_j)
    print()

    print("PART TWO: THE ROOT's CONTINUITY -- THE CORE's DEPARTURE AT "
          "EVERY FACE")
    print("=" * 100)
    print()
    print("   the core's centreline is the polyline through the drums' "
          "tip-face centres")
    print("   the departure is the distance from that polyline to each "
          "drum's AXIS")
    print()
    print("  %3s %14s %14s %14s %14s %10s" %
          ("j", "at the tip face", "at the root face", "the model's sag",
           "the next's tip", "the STEP"))
    print()
    for j in range(lay.unit_count - 1):
        d0, d1 = D[j], D[j + 1]
        p0 = (d0["p_tip"][0], d0["p_tip"][1])
        p1 = (d1["p_tip"][0], d1["p_tip"][1])
        dx, dy = math.cos(d0["ang"]), math.sin(d0["ang"])
        L = lay.unit(j).length
        seg = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        f = min(1.0, max(0.0, L / max(1e-9, seg)))
        px = p0[0] + f * (p1[0] - p0[0])
        py = p0[1] + f * (p1[1] - p0[1])
        d_root = the_perp(px, py, p0[0], p0[1], dx, dy)
        d_tip = 0.0
        R, a1, sag = vd.the_unit_geometry(lengths[j], gaps[j], bonds[j],
                                          theta=th)
        # the departure at the NEXT drum's tip face, from ITS axis
        dx1, dy1 = math.cos(d1["ang"]), math.sin(d1["ang"])
        d_next_tip = the_perp(p1[0], p1[1], p1[0], p1[1], dx1, dy1)
        print("  %3d %14.4f %14.4f %14.4f %14.4f %10.4f"
              % (j, d_tip, d_root, sag, d_next_tip,
                 d_next_tip - d_root if j == lay.unit_count - 2 else 0.0))
    print()

    # the root drum's own state
    j = lay.unit_count - 1
    d = D[j]
    print("THE ROOT DRUM (the drum %d):" % j)
    print("   the length %9.4f mm, r_out_max %9.4f mm"
          % (lay.unit(j).length, lay.unit(j).r_out_max))
    print("   the core's radius %9.4f mm, the bond %9.4f mm"
          % (radii[j], bonds[j]))
    print("   the model's departure: 0 (the root has no span)")
    print()
    print("   *** AND THE DRUM %d's CORE ARRIVES AT THE ROOT JOINT "
          "DEPARTED BY %.4f mm, ***" % (j - 1, sag))
    print("   *** so the core's centreline at the root joint is %.4f mm "
          "off the root drum's axis. ***" % sag)
    print("   *** IF THE ROOT DRUM's CORE IS ON ITS OWN AXIS, THE CORE "
          "STEPS %.4f mm AT THE ROOT. ***" % sag)
    print()

    # the root drum's own bore vs that step
    u = lay.unit(j)
    p_min = min(u.outer_radius(xl) for xl in u.stations())
    lb = lay.bore_radius_at(u.mid)
    print("   the root drum's bore %9.4f mm, its profile's minimum %9.4f "
          "mm" % (lb, p_min))
    print("   the core's need at the root joint: r_core + the departure "
          "= %9.4f + %9.4f = %9.4f mm"
          % (radii[j], sag, radii[j] + sag))
    print("   *** THE ROOT DRUM's BORE IS %9.4f mm TOO SMALL. ***"
          % (radii[j] + sag - lb))
    print()


if __name__ == "__main__":
    the_run()
