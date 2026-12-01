"""THE ARBITER: THE BORE's LAW vs THE ARC's TRUE ENVELOPE.

*** (2026-12-01) *** TWO MODELS DISAGREE ABOUT WHERE THE CORE IS, and
*** the disagreement is 10-16 % of the core's radius: ***

*** THE V30's MODEL: *** the core's departure from the drum's axis is
*** `sag = R*(1 - cos(a1))`, and the bore is `r_core + sag + CLEAR` over
*** the WHOLE drum.

*** THE MEASUREMENT (from the spine's polyline): *** the departure at
*** the drum's root end is LARGER than the model's sag -- 25.07 mm
*** against 24.22 mm at the drum 50, and 22.19 against 19.45 at the
*** drum 49.

*** *** AND THE LAYOUT's MODEL IS A THIRD ONE: *** the bore is
*** piecewise-constant per unit, assigned by the unit's MID, so at a
*** drum's root-ward end it answers with the NEXT unit's bore -- and
*** at the last drum that is the ROOT drum's 15.29 mm, which is why
*** the layout sized the drum 50's root cone down to 15.59 mm.

*** `v30_verify.py` ALREADY HAS THE INDEPENDENT CHECK: `the_arc_envelope`
*** computes the TRUE radial demand of the curved core by sampling the
*** tube's surface -- so the law is checked against the GEOMETRY, not
*** against itself. *** THIS RUNS IT AGAINST EVERY DRUM, and against
*** BOTH candidate laws, and reports which one is right. ***

*** *** AND THE TIE-BREAKER IS THE PROFILE: *** the layout's profile
*** necks down to `bore + END_WALL` at each end, so the profile is a
*** WITNESS to what the layout believed the bore was. *** If the
*** layout's belief is wrong, the profile is wrong too, and the drum
*** is too thin -- a structural defect, not a CAD defect. *** See
*** [[v30-the-bore-must-follow-the-core-not-outrun-it]].
"""
import sys
import math

sys.path.insert(0, '.')

import v30_layout as vl
import v30_const as vc
import v30_drum as vd
import v30_verify as vv
from v30_spine import Spine


def the_run():
    lay = vl.the_layout()
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(lay.unit_count)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    th = math.radians(lay.dtheta_deg)

    print("THE ARBITER: THE LAW vs THE ARC's TRUE ENVELOPE")
    print("=" * 108)
    print()
    print("  %3s %11s %11s %12s %12s %12s %10s" %
          ("j", "r_core", "the model's", "the TRUE", "the law",
           "the profile's", "the law's"))
    print("  %3s %11s %11s %12s %12s %12s %10s" %
          ("", "", "sag", "envelope", "r_core+sag", "bore", "error"))
    print()

    worst_law = 0.0
    worst_env = 0.0
    bad = 0
    for j in range(lay.unit_count - 1):
        u = lay.unit(j)
        R, a1, sag = vd.the_unit_geometry(lengths[j], gaps[j], bonds[j],
                                          theta=th)
        rc = radii[j]
        env = vv.the_arc_envelope(R, a1, rc)
        law = rc + sag + vd.CLEAR
        # the profile's minimum over the drum
        p_min = min(u.outer_radius(xl) for xl in u.stations())
        try:
            lb = lay.bore_radius_at(u.mid)
        except Exception:
            lb = float("nan")
        err_law = law - env
        err_env = (rc + env + vd.CLEAR) - env
        worst_law = max(worst_law, err_law)
        worst_env = max(worst_env, err_env)
        flag = ""
        if law < env + vd.CLEAR - 1e-6:
            flag = "  *** THE LAW IS SHORT"
            bad += 1
        if j % 6 == 0 or j >= lay.unit_count - 4:
            print("  %3d %11.4f %11.4f %12.4f %12.4f %12.4f %10.4f%s"
                  % (j, rc, sag, env, law, lb, err_law, flag))
    print()
    print("*** THE LAW's ERROR vs THE TRUE ENVELOPE: the worst %+.4f mm ***"
          % worst_law)
    print("*** (a law that is SHORT of the envelope would cut into the "
          "core) ***")
    print("*** the drums where the law is short: %d ***" % bad)
    print()

    # -- the profile's witness: at each drum's root end, what did the
    # -- layout think the bore was, and does the profile agree?
    print("THE PROFILE's WITNESS: THE LAYOUT's BORE vs ITS OWN PROFILE")
    print()
    print("  %3s %14s %14s %14s %14s %10s" %
          ("j", "the layout's", "the root's", "the profile's",
           "the core's need", "the gap"))
    print("  %3s %14s %14s %14s %14s %10s" %
          ("", "bore (mid)", "bore (root)", "min profile", "r_core+env", ""))
    print()
    for j in range(lay.unit_count):
        u = lay.unit(j)
        R, a1, sag = vd.the_unit_geometry(lengths[j], gaps[j], bonds[j],
                                          theta=th)
        rc = radii[j]
        p_min = min(u.outer_radius(xl) for xl in u.stations())
        try:
            lb_mid = lay.bore_radius_at(u.mid)
            lb_root = lay.bore_radius_at(u.x_start + u.length)
        except Exception:
            lb_mid = lb_root = float("nan")
        if j >= lay.unit_count - 1:
            need = rc
        else:
            env = vv.the_arc_envelope(R, a1, rc)
            need = rc + env + vd.CLEAR
        print("  %3d %14.4f %14.4f %14.4f %14.4f %10.4f"
              % (j, lb_mid, lb_root, p_min, need, p_min - need))
    print()


if __name__ == "__main__":
    the_run()
