"""PROBE THE ROOT DRUM: ARE THE THREE CABLE CHANNELS REALLY THERE?

**THE QUESTION.** The three-cable fix cut one channel per azimuth
(0/120/240). The CAD's own checks pass, but none of them PROVES
that the channels are open -- a check that compares a layout's
moment arm with the channel's axis proves the two AGREE about where
the channel is, not that the channel is a void.

**SO THIS CLASSIFIES POINTS.** It asks the solid itself whether a
point is inside it. The reference points are:

  * on a cable's axis        -> must be VOID (the cable passes there)
  * on a flat (60/180/300)   -> must be SOLID (the shell's wall)
  * far outside              -> must be VOID (the sanity check)
  * the hollow cavity's centre -> VOID if the shell was cut

**AND THE SANITY CHECK COMES FIRST.** A classifier that says
"material" for everything is not measuring the drum, it is measuring
the classifier, and the reference points are what tell the two apart.
"""
import math
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

import cadquery as cq
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN, TopAbs_OUT, TopAbs_ON

import _v29_cad as C
import v29_arm

STATE = {TopAbs_IN: "MATERIAL", TopAbs_OUT: "void", TopAbs_ON: "on the face"}


def the_classifier(shape):
    cl = BRepClass3d_SolidClassifier(shape.wrapped)
    return cl


def classify(cl, x, y, z, tol=1e-6):
    cl.Perform(gp_Pnt(x, y, z), tol)
    return STATE.get(cl.State(), "unknown(%d)" % cl.State())


def main() -> int:
    lay = v29_arm.solve_with_core(verbose=False)
    j = 41
    u = lay.unit(j)
    solid = C.build_drum(lay, j).val()
    cl = the_classifier(solid)

    axis = C.the_channel_axis(lay, u.mid)
    rad = C.the_channel_radius(lay, u.mid)
    x = u.mid
    print("THE ROOT DRUM")
    print("  r_out %.3f   the channel's axis %.3f   the channel's radius %.3f"
          % (u.r_out_max, axis, rad))
    print("  the drum's x span %.3f .. %.3f   the mid %.3f"
          % (u.x_start, u.x_end, x))
    print()

    # ---- THE SANITY CHECK ------------------------------------------------
    print("THE SANITY CHECK (a classifier that says MATERIAL for"
          " everything is broken)")
    rows = [
        ("far outside, y = 400", (x, 400.0, 0.0), "void"),
        ("the web's mid, r = 10", (x, 10.0, 0.0), "MATERIAL"),
    ]
    for name, p, want in rows:
        got = classify(cl, *p)
        print("  %-26s -> %-12s (want %s) %s"
              % (name, got, want, "OK" if got == want else "*** MISMATCH"))
    print()

    # ---- THE CHANNELS ----------------------------------------------------
    print("THE THREE CABLES' AXES (must be void -- the cable passes there)")
    for az in C.CABLE_AZIMUTHS_DEG:
        a = math.radians(az)
        p = (x, axis * math.cos(a), axis * math.sin(a))
        got = classify(cl, *p)
        print("  the cable at %5.1f deg        -> %-12s %s"
              % (az, got, "OK" if got == "void" else "*** BLOCKED"))
    print()

    # ---- THE RADIAL SCAN -------------------------------------------------
    # *** A SINGLE POINT PROVES NOTHING, AND THE FIRST TWO PROBES
    # PROVED IT: the root drum's BORE is 8.723 mm, so r = 0 is void
    # (the core passes through the bore), and the section's FLAT is
    # at 0.477 r_max = 28.6 mm, so a point at 53.3 mm on a flat is
    # OUTSIDE the drum entirely. *** Both "mismatches" were the
    # probe's expectations, not the geometry.
    #
    # **SO THE SCAN IS RADIAL.** At a given azimuth, walk out from the
    # axis and record where the material starts and stops. The
    # intervals ARE the section: the bore, the web, the cavity, the
    # shell, and -- at a cable's azimuth -- the channel's void.
    print("THE RADIAL SCAN AT THE DRUM'S MID")
    print("  (the intervals: MATERIAL = solid, void = empty)")
    print()
    for az in list(C.CABLE_AZIMUTHS_DEG) + list(C.RIB_AZIMUTH_DEG):
        a = math.radians(az)
        r_max_probe = u.r_out_max * 1.05
        n = 400
        step = r_max_probe / n
        intervals = []
        state = None
        start = 0.0
        for i in range(n + 1):
            r = i * step
            got = classify(cl, x, r * math.cos(a), r * math.sin(a))
            solid_here = (got == "MATERIAL")
            if state is None:
                state = solid_here
                start = r
            elif solid_here != state:
                intervals.append((state, start, r - step))
                state = solid_here
                start = r
        intervals.append((state, start, r_max_probe))
        tag = "a CABLE" if az in C.CABLE_AZIMUTHS_DEG else "a FLAT"
        print("  the azimuth %5.1f deg (%s):" % (az, tag))
        for solid_here, r0, r1 in intervals:
            kind = "MATERIAL" if solid_here else "void     "
            print("      %s  r %7.3f .. %7.3f" % (kind, r0, r1))
        print()

    # ---- THE CAVITY ------------------------------------------------------
    print("THE CAVITY (a hollow shell's centre is void)")
    # the cavity's inner boundary is the section offset inward; its
    # centre is inside the web, so probe just outside the web
    r_probe = (lay.bore_radius_at(x) + 5.0)
    got = classify(cl, x, r_probe, 0.0)
    print("  just outside the web, r=%.3f -> %-12s" % (r_probe, got))
    print()

    # ---- THE VOLUME, AND HOW MUCH OF IT IS THE SHELL ---------------------
    print("THE VOLUMES")
    print("  the drum's volume        %10.1f mm^3" % solid.Volume())
    bb = solid.BoundingBox()
    print("  the bounding box         %8.3f x %8.3f x %8.3f mm"
          % (bb.xlen, bb.ylen, bb.zlen))
    print("  the section's area       %10.1f mm^2"
          % (solid.Volume() / max(u.length, 1e-9)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
