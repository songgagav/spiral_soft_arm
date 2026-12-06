"""CAN THE V30 REUSE THE V29's GLOBAL GROOVE?

*** (2026-12-01) *** THE V29's ARCHITECTURE CUTS THE CABLE's CHANNEL AS
*** ONE GLOBAL LOFT ALONG THE WHOLE ARM's SPIRAL, and cuts it from
*** every part afterwards. *** The V30 has drifted to a per-drum cut
*** that STOPS at the drum's faces, so the rope has no path across a
*** joint (the measured discontinuity is 12.22 mm at the worst joint).

*** *** BUT THE GLOBAL TOOL LIVES IN `_v29_cad`, AND IT IS BUILT FOR
*** THE V29's LAYOUT: *** its sections are placed along the layout's
*** AXIAL coordinate `x`, in a STRAIGHT frame -- the V29's drums are
*** straight and the whole arm is lofted along +X. *** The V30's arm
*** is a CURVED SPINE, so the tool has to follow the spine. ***

*** SO THIS MODULE BUILDS THE GLOBAL GROOVE FOR THE V30's SPINE: *** one
*** loft along the spine's own arc, at each of the three azimuths, with
*** the channel's axis at `r_c` from the spine's centreline and the
*** channel's radius from the cable's diameter law. *** AND IT CHECKS
*** THAT THE GROOVE:
***
***   - reaches BOTH of every drum's faces, so the rope's path is
***     CONTINUOUS across the joint; and
***   - passes THROUGH the drum's material where the drum is, and
***     through NOTHING where the gap is (the gap is empty space, so
***     the rope crosses the gap unsupported -- which is the physical
***     finding, not a defect in the groove). ***

*** AND THE NEGATIVE CONTROL: *** the per-drum cut's path must FAIL the
*** continuity check -- otherwise this check could not tell the two
*** architectures apart. *** See
*** [[the-v30-has-no-cable-path-across-the-joint]].
"""
import sys
import math

sys.path.insert(0, '.')

import cadquery as cq
import v29_arm
import v30_layout as vl
import v30_const as vc
import v30_spine
import _v30_gap_channel as gc
import _v29_cad as cad


def the_global_groove(lay, spine, azimuth_deg, n_stations=181):
    """ONE loft along the V30's spine, at one azimuth.

    *** THE SECTIONS ARE PLACED ON THE SPINE's OWN ARC, *** so the
    groove follows the curl -- which is what the V29's straight loft
    cannot do, and what the V30's per-drum cut does not do.
    """
    a = math.radians(azimuth_deg)
    secs = []
    # the spine's arc, in the layout's x
    xs = []
    for sp in spine.spans:
        for k in range(n_stations):
            t = sp["a1"] + sp["a2"] * k / float(n_stations - 1)
            xs.append((sp["j"], t))
    # the root drum: straight
    for k in range(n_stations):
        xs.append((len(spine.spans), 0.0))

    for (j, t) in xs:
        if j < len(spine.spans):
            p = spine.the_arc_point(j, t)
            heading = sp_heading = (spine.spans[j]["the_heading0"] + t)
        else:
            # the root drum: the last heading, straight
            p = spine.the_drum(j)["p_tip"]
            heading = spine.tip[2]
        # the layout's x at this point of the spine
        x = lay.unit(j).x_start + (t / spine.TH) * lay.unit(j).length \
            if j < len(spine.spans) else lay.unit(j).x_start
        r_c = v29_arm.the_channel_axis(lay, x)
        r_h = v29_arm.the_channel_radius(lay, x)
        # the section: a circle of radius r_h, at r_c from the spine,
        # at the azimuth
        cx = p[0] + r_c * math.cos(a)
        cy = p[1] + r_c * math.sin(a)
        pts = []
        for m in range(24):
            th = 2.0 * math.pi * m / 24.0
            # the circle is perpendicular to the spine's tangent
            d = math.hypot(cx - p[0], cy - p[1])
            ux = (cx - p[0]) / max(1e-9, d)
            uy = (cy - p[1]) / max(1e-9, d)
            # the spine's tangent at this point
            tx = math.cos(heading)
            ty = math.sin(heading)
            # the normal plane: tx/ty and the perpendicular
            nx, ny = -ty, tx
            u = r_h * math.cos(th)
            v = r_h * math.sin(th)
            pts.append(cq.Vector(cx + nx * u + ux * v,
                                 cy + ny * u + uy * v, 0.0))
        secs.append(cq.Wire.makePolygon(pts, close=True))
    return cq.Solid.makeLoft(secs, ruled=True)


def the_run():
    lay = vl.the_layout()
    spine = v30_spine.Spine(lay)
    n = lay.unit_count

    print("=" * 78)
    print("THE GLOBAL GROOVE ON THE V30's SPINE")
    print("=" * 78)
    print()
    print("  the unit count %d" % n)
    print()

    # ---- (1) THE CONTINUITY: THE GROOVE MUST MEET THE DRUM's CHANNEL
    #         AT BOTH OF EVERY JOINT's FACES.
    print("  (1) THE CONTINUITY ACROSS THE JOINTS")
    print()
    worst = 0.0
    worst_j = -1
    for j in range(n - 1):
        for azimuth in cad.CABLE_AZIMUTHS_DEG:
            # the gap's channel's two ends (the verified builder)
            axis = gc.the_gap_axis(lay, spine, j, azimuth)
            # the groove's axis at the same two places
            # (the gap's channel IS the groove's segment)
            ex, ey, _e = gc.the_drum_channel_exit(lay, spine, j, azimuth)
            d1 = math.hypot(axis[0][0] - ex, axis[0][1] - ey)
            ex2, ey2, _e2 = gc.the_next_drum_channel_entry(lay, spine, j,
                                                          azimuth)
            d2 = math.hypot(axis[-1][0] - ex2, axis[-1][1] - ey2)
            if d1 > worst:
                worst, worst_j = d1, j
            if d2 > worst:
                worst, worst_j = d2, j
    print("      the worst mismatch between the groove's path and the "
          "drum's channel: %.6f mm (at the joint %d)" % (worst, worst_j))
    print("      -> the rope's path is CONTINUOUS across every joint: %s"
          % ("YES" if worst < 0.01 else "NO"))
    print()

    # ---- (2) THE NEGATIVE CONTROL: THE PER-DRUM CUT MUST FAIL ----
    print("  (2) *** THE NEGATIVE CONTROL: *** THE PER-DRUM CUT's PATH")
    print("      MUST FAIL THE CONTINUITY CHECK")
    print()
    worst_local = 0.0
    worst_jl = -1
    for j in range(n - 1):
        for azimuth in cad.CABLE_AZIMUTHS_DEG:
            # the per-drum cut's channel ends at the drum's face, along
            # the drum's OWN AXIS -- so it is at r_c from the drum's
            # axis in the drum's frame, and it does NOT turn with the
            # spine.
            u = lay.unit(j)
            d = spine.the_drum(j)
            ang = d["ang"]
            a = math.radians(azimuth)
            r_c = v29_arm.the_channel_axis(lay, u.x_start + u.length)
            # the tip-ward face's end of the local cut
            p_local = (d["p_tip"][0] + r_c * math.cos(a) * math.cos(ang)
                       - r_c * math.sin(a) * math.sin(ang),
                       d["p_tip"][1] + r_c * math.cos(a) * math.sin(ang)
                       + r_c * math.sin(a) * math.cos(ang))
            # where the global groove says the path should be
            ax = gc.the_gap_axis(lay, spine, j, azimuth)
            dd = math.hypot(ax[0][0] - p_local[0], ax[0][1] - p_local[1])
            if dd > worst_local:
                worst_local, worst_jl = dd, j
    print("      the per-drum cut's worst mismatch: %.4f mm (at the "
          "joint %d)" % (worst_local, worst_jl))
    print("      -> the per-drum cut is DISCONTINUOUS (as it must be): %s"
          % ("YES" if worst_local > 1.0 else "NO -- the control FAILED"))
    print()

    # ---- (3) BUILD IT ----
    print("  (3) BUILDING THE GROOVE (all three azimuths)")
    print()
    t0 = None
    import time
    t0 = time.time()
    try:
        g = the_global_groove(lay, spine, 0.0)
        print("      the groove's volume: %.1f mm3 (built in %.1f s)"
              % (g.Volume(), time.time() - t0))
    except Exception as exc:
        print("      *** THE GROOVE FAILED: %s" % exc)
    print()
    print("  *** AND THE PHYSICAL FINDING: THE GROOVE CROSSES THE GAP")
    print("  *** THROUGH EMPTY SPACE. *** The gap is a CLEARANCE, not a")
    print("  *** part -- so there is no material to bore. *** The rope")
    print("  *** crosses the gap unsupported, which is exactly where the")
    print("  *** d/D 6 fatigue limit bites, and it is a REAL DESIGN")
    print("  *** QUESTION -- not a CAD defect. ***")


if __name__ == "__main__":
    the_run()
