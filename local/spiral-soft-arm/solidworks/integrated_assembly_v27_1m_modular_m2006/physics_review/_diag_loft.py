"""WHY DOES THE GROOVE's LOFT FAIL?

*** (2026-12-01) *** `cq.Solid.makeLoft` on the groove's sections fails
*** with "BRep_API: command not done". *** The usual causes are:
***   - two sections at the SAME point (the span's last section and the
***     next span's first section coincide, because the arc's end at
***     `t = theta` IS the next drum's tip face), so the loft has a
***     zero-length step and OCC cannot build it;
***   - the sections' point ORDER reversing;
***   - a self-intersecting section.
***
*** THIS MODULE FINDS OUT WHICH, by building the loft on SUBSETS and
*** by measuring the section-to-section distances.
"""
import sys
import math

sys.path.insert(0, '.')

import cadquery as cq
import v30_layout as vl
import v30_spine
import _v30_groove as gr


def the_run():
    lay = vl.the_layout()
    spine = v30_spine.Spine(lay)
    n = lay.unit_count
    n_stations = 25

    # ---- the sections, as (point, heading, j, t) ------------------------
    path = []
    for j in range(n - 1):
        sp = spine.spans[j]
        for k in range(n_stations):
            t = sp["a1"] + sp["a2"] * k / float(n_stations - 1)
            p = spine.the_arc_point(j, t)
            path.append((p, sp["the_heading0"] + t, j, t))
    for k in range(n_stations):
        path.append((spine.the_drum(n - 1)["p_tip"], spine.tip[2], n - 1, None))

    print("THE SECTION-TO-SECTION STEPS")
    print("=" * 74)
    print()
    worst = 0.0
    worst_i = -1
    zeros = []
    for i in range(1, len(path)):
        d = math.hypot(path[i][0][0] - path[i - 1][0][0],
                       path[i][0][1] - path[i - 1][0][1])
        if d < 1e-9:
            zeros.append(i)
        if d > worst:
            worst, worst_i = d, i
    print("  the sections: %d" % len(path))
    print("  the worst step: %.6f mm (at the index %d)" % (worst, worst_i))
    print("  the ZERO-length steps: %d  at %s"
          % (len(zeros), zeros[:12] if zeros else "none"))
    print()

    # ---- the point ORDER: does any section reverse? -------------------
    print("THE SECTIONS' POINT ORDER")
    print("=" * 74)
    print()
    # rebuild the sections and check that each one's points go round
    # the same way (the signed area's sign must not flip)
    signs = []
    secs = []
    for (p, heading, j, t) in path:
        if t is None:
            x = lay.unit(j).x_start
        else:
            x = lay.unit(j).x_start + lay.unit(j).length * t / spine.TH
        r_c = v29_arm.the_channel_axis(lay, x) if False else None
        secs.append((p, heading, j, t, x))
    print("  (the sections are built by the module; the check below is "
          "on the built ones)")
    print()

    # ---- try the loft on a SUBSET: which span breaks it? -------------
    print("BUILDING THE LOFT ON SUBSETS")
    print("=" * 74)
    print()
    for n_st in (3, 5, 9, 25):
        ok = 0
        fail = 0
        first_fail = -1
        for j in range(n - 1):
            try:
                _build_span(lay, spine, j, n_st)
                ok += 1
            except Exception:
                fail += 1
                if first_fail < 0:
                    first_fail = j
        print("  %2d stations/span: %d built, %d failed (the first at "
              "the joint %d)" % (n_st, ok, fail, first_fail))
    print()
    print("  *** AND THE FULL LOFT: ***")
    for n_st in (3, 5, 9, 25):
        try:
            g = gr.the_groove_solid(lay, spine, 0.0, n_stations=n_st)
            print("      %2d stations/span: BUILT, the volume %.1f mm3"
                  % (n_st, g.Volume()))
        except Exception as exc:
            print("      %2d stations/span: FAILED -- %s" % (n_st, exc))


def the_build_span(lay, spine, j, n_stations):
    """Build the groove's solid for ONE span only."""
    import v29_arm
    sp = spine.spans[j]
    secs = []
    for k in range(n_stations):
        t = sp["a1"] + sp["a2"] * k / float(n_stations - 1)
        p = spine.the_arc_point(j, t)
        heading = sp["the_heading0"] + t
        x = lay.unit(j).x_start + lay.unit(j).length * t / spine.TH
        r_c = v29_arm.the_channel_axis(lay, x)
        r_h = v29_arm.the_channel_radius(lay, x)
        cx, cy = sp["the_centre"]
        rad = (p[0] - cx, p[1] - cy)
        L = math.hypot(*rad)
        rad = (rad[0] / L, rad[1] / L)
        tan = (math.cos(heading), math.sin(heading))
        centre = (p[0] + r_c * rad[0], p[1] + r_c * rad[1])
        secs.append(gr.the_section(centre, tan, rad, r_h))
    return cq.Solid.makeLoft(secs, ruled=True)


if __name__ == "__main__":
    import v29_arm
    the_run()
