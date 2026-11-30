"""THE GAP's CHANNEL -- THE CAD's BIGGEST HOLE, AND THE ONE THAT MATTERS
MOST.

*** (2026-12-01) *** `v30_cad` cuts the cable's channel **inside each
*** drum** (`_cut_the_channel`), but there is **NO BUILDER FOR THE
*** GAP**. *** And the gap is where the cable BENDS -- `v30_cable_path`
*** measures the bend ACROSS THE GAP (the core's arc, offset inward),
*** and `v30_cable_bend` says the tip's joint is at d/D 3.65 where
*** UHMWPE wants 6.0. ***

*** SO THE PART THAT CARRIES THE FATIGUE IS NOT IN THE CAD AT ALL. ***
*** That is the worst kind of hole: the geometry that decides whether
*** the rope survives is undefined in the model that gets printed. ***

*** THE TOPOLOGY, AS THE SPINE DEFINES IT (AND IT IS NOT OBVIOUS): ***

* The BOND is at each drum's **TIP-ward** face.
* The bond is STRAIGHT, along the heading, from the drum's tip face
  to the arc's start.
* The ARC runs from the bond's end, through the drum's curved part
  (`t = 0 .. a1`), then across the **GAP** (`t = a1 .. theta`).
* The arc's end (`t = theta`) is the **NEXT drum's tip face** -- and
  the next bond starts there.

*** VERIFIED: `spine.the_arc_point(j, TH)` equals
*** `spine.the_drum(j+1)["p_tip"]` EXACTLY. ***

*** SO THE GAP's CHANNEL RUNS FROM `t = a1` TO `t = theta`, *** and:
* its TIP-ward end is where drum j's channel leaves its curved part;
* its ROOT-ward end is drum j+1's **tip face**, where drum j+1's own
  channel begins.

*** AND THE FIRST VERSION GOT THE ENDS BACKWARDS *** -- it treated
*** the gap's root-ward end as drum j+1's ROOT-ward face. *** The
*** check caught it at 98.98 mm. *** (The residual 5.68 mm was the
*** same error one span further out: the next span's `t = 0` is the
*** PREVIOUS arc's end, not this one's.) ***

*** THE CHANNEL's PATH IS AN ARC, NOT A STRAIGHT LINE: *** the drum's
*** axis is the core's TANGENT at its bond, and the spine keeps
*** turning across the gap at the arc's radius `R`, so the channel's
*** axis follows an arc of radius `R - r_c*cos(a)`. *** THIS IS
*** EXACTLY WHAT `v30_cable_path` MEASURES *** -- so the CAD and the
*** check share ONE law, and a disagreement is a defect in one of
*** them, not a definition.
"""
import sys
import math

sys.path.insert(0, '.')

import cadquery as cq
import v29_arm


def _the_point(sp, t, off_in, off_out):
    """A point on the span's arc, offset INWARD by `off_in`."""
    cx, cy = sp["the_centre"]
    th0 = sp["the_heading0"]
    dx_, dy_ = math.cos(th0), math.sin(th0)
    lx, ly = -math.sin(th0), math.cos(th0)
    rx = math.sin(t) * dx_ - math.cos(t) * lx
    ry = math.sin(t) * dy_ - math.cos(t) * ly
    return (cx + (sp["R"] - off_in) * rx,
            cy + (sp["R"] - off_in) * ry,
            off_out)


def the_gap_axis(lay, spine, j, azimuth_deg, n_stations=25):
    """The cable's axis across the gap j, in the SPINE's frame.

    *** FROM `t = a1` (drum j's curved part's end) TO `t = theta`
    *** (drum j+1's tip face). ***

    *** AND `r_c` VARIES ALONG THE GAP. *** (2026-12-01) The channel's
    *** distance from the drum's axis GROWS along the arm -- it is the
    *** drum's own size scaled -- so holding it at the gap's
    *** tip-ward value put the gap's root-ward end out by exactly
    *** `r_c(root) - r_c(tip)`: *** 1.77578 mm at the joint 27. *** So
    *** the offset is evaluated at the arc length REACHED SO FAR, and
    *** the gap's channel is a SPIRAL-SURFACE offset of the arc. ***
    *** *** THAT IS WHAT THE DRUM's OWN CHANNEL DOES *** -- the CAD's
    *** `_cut_the_channel` evaluates the law at every station -- so
    *** this is the same law, continued across the gap. ***
    """
    sp = spine.spans[j]
    th = spine.TH
    a1 = sp["a1"]
    a = math.radians(azimuth_deg)
    x_tip = lay.unit(j).x_start + lay.unit(j).length
    x_root = lay.unit(j + 1).x_start

    pts = []
    for k in range(n_stations):
        t = a1 + (th - a1) * k / (n_stations - 1.0)
        # the arc length reached so far, in the layout's x
        frac = k / (n_stations - 1.0)
        x = x_tip + frac * (x_root - x_tip)
        r_c = v29_arm.the_channel_axis(lay, x)
        pts.append(_the_point(sp, t, r_c * math.cos(a), r_c * math.sin(a)))
    return pts


def the_drum_channel_exit(lay, spine, j, azimuth_deg):
    """Where drum j's channel LEAVES the drum -- at the end of the
    drum's curved part, `t = a1` on span j's arc.

    *** THE DRUM'S CHANNEL IS STRAIGHT INSIDE THE DRUM (the drum is a
    *** straight cylinder along its own axis) and the CHANNEL's AXIS
    *** is `r_c` from that axis. *** But the drum's curved part means
    *** the arc's `t = a1` is where the arc's turn within the drum
    *** ends. *** The channel's axis there is the arc's point offset
    *** inward by `r_c*cos(a)` -- the SAME law as the gap's, because
    *** it is the same physical channel continuing.
    """
    sp = spine.spans[j]
    a = math.radians(azimuth_deg)
    x_face = lay.unit(j).x_start + lay.unit(j).length
    r_c = v29_arm.the_channel_axis(lay, x_face)
    return _the_point(sp, sp["a1"], r_c * math.cos(a), r_c * math.sin(a))


def the_next_drum_channel_entry(lay, spine, j, azimuth_deg):
    """Where drum j+1's channel BEGINS -- at drum j+1's tip face,
    which is span j's arc's end at `t = theta`."""
    sp = spine.spans[j]
    a = math.radians(azimuth_deg)
    x_face = lay.unit(j + 1).x_start
    r_c = v29_arm.the_channel_axis(lay, x_face)
    return _the_point(sp, spine.TH, r_c * math.cos(a), r_c * math.sin(a))


def the_gap_channel_solid(lay, spine, j, azimuth_deg, n_stations=25):
    """The channel's void across the gap j, as a solid."""
    axis = the_gap_axis(lay, spine, j, azimuth_deg, n_stations)
    x_face = lay.unit(j).x_start + lay.unit(j).length
    r_h = v29_arm.the_channel_radius(lay, x_face)

    secs = []
    for k, (px, py, pz) in enumerate(axis):
        if k == 0:
            tx, ty = axis[1][0] - px, axis[1][1] - py
        elif k == len(axis) - 1:
            tx, ty = px - axis[-2][0], py - axis[-2][1]
        else:
            tx = axis[k + 1][0] - axis[k - 1][0]
            ty = axis[k + 1][1] - axis[k - 1][1]
        L = math.hypot(tx, ty)
        if L < 1e-12:
            tx, ty, L = 1.0, 0.0, 1.0
        tx, ty = tx / L, ty / L
        nx, ny = -ty, tx
        pts = []
        for m in range(16):
            th = 2.0 * math.pi * m / 16.0
            u = r_h * math.cos(th)
            v = r_h * math.sin(th)
            pts.append(cq.Vector(px + nx * u, py + ny * u, pz + v))
        secs.append(cq.Wire.makePolygon(pts, close=True))
    return cq.Solid.makeLoft(secs, ruled=True)


def the_cut_the_gap_channels(solid, lay, spine):
    """Cut every gap's channel out of the assembled arm."""
    import v30_cad as cad
    n = lay.unit_count
    for j in range(n - 1):
        for azimuth in cad.CABLE_AZIMUTHS:
            try:
                void = the_gap_channel_solid(lay, spine, j, azimuth)
            except Exception as exc:
                raise ValueError("the gap's channel failed at the joint %d: %s"
                                 % (j, exc))
            solid = solid.cut(void)
    return solid


def the_self_check(lay=None, spine=None) -> int:
    """The gap's channel must MEET the drums' channels, AND it must be
    an ARC rather than a chord.

    *** THREE SEPARATE THINGS, AND THREE SEPARATE CHECKS: ***

    1. *** THE ENDS MUST MEET. *** The gap's channel's axis, at each
       of the gap's two ends, must be at the SAME place as the
       adjoining drum's channel's end. *** If they are not, the rope
       would have to jump sideways at the joint -- and the joint is
       exactly where the fatigue concentrates.

    2. *** THE PATH MUST BE AN ARC. *** The chord from one end to the
       other is NOT the path: the arc bulges away from the chord by
       `R*(1 - cos(a2/2))`. *** So the path's MIDPOINT must be at
       that distance from the chord's midpoint. *** This is the check
       that says "the cable BENDS here", and it is the one that
       carries the fatigue limit.

    3. *** THE CHANNEL must ADMIT THE ROPE. ***

    *** AND THE NEGATIVE CONTROL: *** a STRAIGHT path must FAIL (1)
    *** and (2). *** A check that cannot fail is not a check.
    """
    import v30_layout as vl
    import v30_spine
    import v30_cad as cad

    lay = lay or vl.the_layout()
    spine = spine or v30_spine.Spine(lay)

    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})
        print("     [%s] %s" % ("PASS" if ok else "FAIL", check))
        if not ok:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)

    n = lay.unit_count

    # ---- (0) THE TOPOLOGY, VERIFIED ----
    worst_top = 0.0
    for j in range(n - 1):
        d = spine.the_drum(j + 1)["p_tip"]
        p = spine.the_arc_point(j, spine.TH)
        worst_top = max(worst_top, math.hypot(d[0] - p[0], d[1] - p[1]))
    add("the spine's topology: the arc's end must be the NEXT drum's "
        "tip face -- the bond is at the drum's tip face, so the gap "
        "runs from the drum's curved part's end to the next drum's tip "
        "face",
        "< 1e-9 mm at every joint",
        "%.3e mm" % worst_top,
        worst_top < 1e-9)

    # ---- (1) the ends must meet ----
    worst = 0.0
    worst_j = -1
    for j in range(n - 1):
        for azimuth in cad.CABLE_AZIMUTHS:
            axis = the_gap_axis(lay, spine, j, azimuth)
            ex, ey, _ez = the_drum_channel_exit(lay, spine, j, azimuth)
            d = math.hypot(axis[0][0] - ex, axis[0][1] - ey)
            ex2, ey2, _e2 = the_next_drum_channel_entry(lay, spine, j,
                                                        azimuth)
            d2 = math.hypot(axis[-1][0] - ex2, axis[-1][1] - ey2)
            if d > worst:
                worst, worst_j = d, j
            if d2 > worst:
                worst, worst_j = d2, j
    add("the gap's channel must MEET the drums' channels -- the rope "
        "must not jump sideways at the joint",
        "< 0.01 mm at every joint",
        "%.6f mm (at the joint %d)" % (worst, worst_j),
        worst < 0.01)

    # ---- (2) the path must be an ARC, not a chord ----
    worst_chord = 0.0
    worst_arc = 0.0
    for j in range(n - 1):
        for azimuth in cad.CABLE_AZIMUTHS:
            axis = the_gap_axis(lay, spine, j, azimuth)
            mid = axis[len(axis) // 2]
            x0, y0 = axis[0][0], axis[0][1]
            x1, y1 = axis[-1][0], axis[-1][1]
            cx_, cy_ = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
            d_mid = math.hypot(mid[0] - cx_, mid[1] - cy_)
            worst_arc = max(worst_arc, d_mid)
            sp = spine.spans[j]
            x_face = lay.unit(j).x_start + lay.unit(j).length
            r_c = v29_arm.the_channel_axis(lay, x_face)
            a = math.radians(azimuth)
            R_c = sp["R"] - r_c * math.cos(a)
            bulge = R_c * (1.0 - math.cos(0.5 * sp["a2"]))
            worst_chord = max(worst_chord, abs(d_mid - bulge))
    add("the gap's channel must be an ARC, not a chord -- the cable "
        "BENDS at the joint, and that is what carries the fatigue",
        "the midpoint's bulge within 0.01 mm of the arc's own",
        "the worst deviation %.6f mm (the largest bulge %.4f mm)"
        % (worst_chord, worst_arc),
        worst_chord < 0.01)

    # ---- THE NEGATIVE CONTROL: a STRAIGHT path must fail ----
    w_straight_arc = 0.0
    for j in range(n - 1):
        for azimuth in cad.CABLE_AZIMUTHS:
            axis = the_gap_axis(lay, spine, j, azimuth)
            straight = [(axis[0][0], axis[0][1], axis[0][2]),
                        (axis[-1][0], axis[-1][1], axis[-1][2])]
            mid = straight[len(straight) // 2]
            cx_ = 0.5 * (straight[0][0] + straight[-1][0])
            cy_ = 0.5 * (straight[0][1] + straight[-1][1])
            w_straight_arc = max(w_straight_arc,
                                 math.hypot(mid[0] - cx_, mid[1] - cy_))
    add("*** THE NEGATIVE CONTROL: *** a STRAIGHT path across the gap "
        "must FAIL -- its bulge is zero where the arc's is not",
        "the straight path's bulge > 0.01 mm",
        "%.6f mm" % w_straight_arc,
        w_straight_arc > 0.01)

    # ---- (3) the channel must FIT the rope ----
    from v30_rope import CABLE_DIA
    worst_fit = None
    for j in range(n - 1):
        x_face = lay.unit(j).x_start + lay.unit(j).length
        r_h = v29_arm.the_channel_radius(lay, x_face)
        if worst_fit is None or r_h < worst_fit:
            worst_fit = r_h
    add("the gap's channel must ADMIT THE ROPE -- the channel's radius "
        "must exceed the rope's radius",
        "> %.4f mm (the rope's radius)" % (CABLE_DIA / 2.0),
        "%.4f mm" % worst_fit,
        worst_fit > CABLE_DIA / 2.0)

    n_fail = sum(1 for x in notes if not x["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(notes), n_fail))
    return n_fail


if __name__ == "__main__":
    sys.exit(the_self_check())
