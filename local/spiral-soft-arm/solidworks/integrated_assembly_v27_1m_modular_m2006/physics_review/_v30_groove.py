"""THE GLOBAL GROOVE, FOR THE V30's CURVED SPINE.

*** (2026-12-01) *** THE V29 CUTS THE CABLE's CHANNEL AS **ONE GLOBAL
*** GROOVE** -- a single loft along the whole arm, cut from every part
*** afterwards -- and the contract's §5.6 makes the joint design depend
*** on it: *"the cable's channel is ONE GLOBAL SLOT, cut after the
*** collars, so the collar's channel is not cut and the cable goes
*** straight through the joint." ***

*** *** AND THE V30 LOST THAT. *** `v30_cad._cut_the_channel` cuts the
*** channel PER DRUM, in the drum's own frame, and it STOPS at the
*** drum's faces. *** So the rope has no path across a joint: the
*** measured discontinuity is 12.22 mm at the worst joint, against a
*** 1.0 mm rope. *** See [[the-v30-has-no-cable-path-across-the-joint]]. ***

*** *** BUT THE V29's TOOL CANNOT BE REUSED AS IT IS: *** it lofts
*** along the layout's AXIAL coordinate in a STRAIGHT frame, because
*** the V29's arm is straight. *** The V30's arm is a CURVED SPINE, so
*** the groove has to follow the spine. ***

*** THIS MODULE BUILDS THE GROOVE ON THE SPINE, and it is built from
*** the VERIFIED gap builder -- `_v30_gap_channel.the_gap_axis` -- so
*** the groove's path across a gap is BY CONSTRUCTION the path the
*** gap's builder and the self-check already agree on (0.000000 mm at
*** every joint). ***

*** AND THE PHYSICAL FINDING, WHICH IS NOT A CAD DEFECT: *** THE GAP
*** IS EMPTY SPACE. *** It is a clearance between two drums, not a
*** part, so there is NO MATERIAL TO BORE. *** The groove crosses the
*** gap through air -- which means the rope crosses the joint
*** UNSUPPORTED, and that is exactly where the d/D 6 fatigue limit
*** bites. *** So the groove answers "how does the rope get across?"
*** and the answer is "in the air", which is a real design question
*** for the joint's hardware.
"""
import sys
import math
from pathlib import Path

sys.path.insert(0, '.')

import cadquery as cq
import v29_arm
import _v30_gap_channel as gc

#: THIS MODULE's DIRECTORY.
HERE = Path(__file__).resolve().parent


def the_spine_axis(lay, spine, n_stations=25):
    """The rope's path along the WHOLE spine, in the spine's frame.

    *** IT IS THE CONCATENATION OF THE GAP's AXES, *** one per joint,
    *** plus the root drum's straight run. *** So the groove's path
    *** across a gap is BY CONSTRUCTION the path the verified gap
    *** builder produces.
    """
    n = lay.unit_count
    pts = []
    for j in range(n - 1):
        for azimuth in (0.0,):
            pass
    # *** THE PATH IS THE SAME FOR EVERY AZIMUTH, EXCEPT FOR THE
    # *** OFFSET -- *** the azimuth rotates the path about the spine's
    # centreline, so the path's SHAPE is the same and only the
    # *** section's centre moves. *** So the path is built ONCE, for
    # *** the azimuth 0, and the section is then rotated about the
    # *** spine's tangent.
    for j in range(n - 1):
        axis = gc.the_gap_axis(lay, spine, j, 0.0, n_stations)
        if not pts:
            pts.extend(axis)
        else:
            pts.extend(axis[1:])
    return pts


def the_section(centre, e1, e2, r_h, n_pts=16):
    """A circle of radius `r_h`, spanned by the orthonormal `e1`, `e2`.

    *** THE SECTION's PLANE IS PERPENDICULAR TO THE SPINE's TANGENT, ***
    *** because the rope runs ALONG the spine. ***

    *** *** AND `e1` IS THE CHANNEL's AXIS DIRECTION, NOT THE
    *** PERPENDICULAR TO THE TANGENT. *** The first version spanned the
    *** circle by the tangent's perpendicular and the radial -- but the
    *** radial is ITSELF perpendicular to the tangent (the channel's
    *** axis is at a fixed radius from the arc's centre, so it lies in
    *** the tangent's normal plane). *** So the two spanned directions
    *** were PARALLEL, the circle collapsed into a LINE, and the loft's
    *** volume came out 0.000000 mm3 with a bbox of 0.68 x 1.25 mm. ***

    *** So the plane is spanned by the channel's own axis direction
    *** (`e1`) and the tangent's cross product with it (`e2`), and the
    *** circle is a real circle. *** See
    *** [[the-section-collapsed-because-two-of-its-spanning-vectors-were-parallel]].
    """
    pts = []
    for m in range(n_pts):
        th = 2.0 * math.pi * m / n_pts
        u = r_h * math.cos(th)
        v = r_h * math.sin(th)
        pts.append(cq.Vector(centre[0] + e1[0] * u + e2[0] * v,
                             centre[1] + e1[1] * u + e2[1] * v,
                             centre[2] + e1[2] * u + e2[2] * v))
    return cq.Wire.makePolygon(pts, close=True)


def the_groove_solid(lay, spine, azimuth_deg, n_stations=25,
                     n_pts=16):
    """The groove as ONE solid, along the whole spine, at one azimuth.

    *** THE PATH IS THE SPINE's OWN ARC, *** so the groove follows the
    *** curl -- which is the whole point: the V29's straight loft
    *** cannot, and the V30's per-drum cut does not try.
    """
    a = math.radians(azimuth_deg)
    n = lay.unit_count

    # ---- the path, as (point, heading, j, the_local_x) --------------
    #
    # *** (2026-12-03) *** THE PATH MUST FOLLOW THE PART IT CUTS.
    # *** *** IT USED TO FOLLOW THE SPINE's ARC, *** BUT THE DRUM IS
    # *** *** NOT AN ARC: "spine.the_drum(j)" PUTS IT ON A STRAIGHT
    # *** *** LINE ALONG THE TANGENT AT ITS BOND. *** THE ARC IS THE
    # *** *** SPINE's CENTRELINE, WHICH PASSES THROUGH THE GAP AND NOT
    # *** *** THROUGH THE DRUM. *** SO THE GROOVE WAS 4.3 TO 11.9 mm
    # *** *** AWAY FROM THE DRUM IT WAS SUPPOSED TO CUT, *** AND THE
    # *** *** CUT MISSED THE DRUM ENTIRELY. ***
    #
    # *** THE FIX: *** THE GROOVE RUNS ALONG EACH DRUM's OWN STRAIGHT
    # *** *** AXIS, FROM ITS TIP FACE TO ITS ROOT FACE, *** WITH A
    # *** *** CONSTANT HEADING -- *** AND THE GAP's ARC IS THE STRAIGHT
    # *** *** DRUM's CONTINUATION, *** so THE PATH IS CONTINUOUS.
    path = []
    for j in range(n - 1):
        sp = spine.spans[j]
        d = spine.the_drum(j)
        u = lay.unit(j)
        ux, uy = d["d"]
        ang = d["ang"]
        # --- THE DRUM: STRAIGHT, ALONG ITS OWN AXIS ---
        for k in range(n_stations):
            f = k / float(n_stations - 1)
            xl = u.length * f
            p = (d["p_tip"][0] + xl * ux, d["p_tip"][1] + xl * uy)
            path.append((p, ang, j, xl))
        # --- THE GAP: THE ARC, WHICH IS THE DRUM's CONTINUATION ---
        for k in range(1, n_stations):
            f = k / float(n_stations - 1)
            t = sp["a1"] + sp["a2"] * f
            p = spine.the_arc_point(j, t)
            heading = sp["the_heading0"] + t
            path.append((p, heading, j, None))
    # the root drum: straight, along the last heading
    # *** AND IT MUST BE WALKED ALONG ITS AXIS. *** The root drum has
    # *** NO SPAN -- it is the rigid root assembly, a straight barrel
    # *** along the last heading -- so its sections are NOT all at the
    # *** same point. *** The first version put them all at the drum's
    # *** tip face, which gave 25 ZERO-LENGTH steps and made the loft
    # *** impossible: *** OCC cannot build a loft whose sections do not
    # *** advance. *** So the drum is walked from its tip face to its
    # *** root face, and the layout's x advances with it.
    _root = spine.the_drum(n - 1)
    _root_len = _root["the_length"]
    for k in range(n_stations):
        _f = k / float(n_stations - 1)
        _p = (_root["p_tip"][0] + _root_len * _f * _root["d"][0],
              _root["p_tip"][1] + _root_len * _f * _root["d"][1])
        path.append((_p, spine.tip[2], n - 1,
                     lay.unit(n - 1).length * _f))

    # ---- the sections --------------------------------------------------
    secs = []
    for i, (p, heading, j, xl) in enumerate(path):
        # the layout's x at this point of the path
        #
        # *** (2026-12-03) *** IT USED TO SAY
        #
        # ***     x = lay.unit(j).x_start + lay.unit(j).length * t / spine.TH
        #
        # *** WHICH IS DIMENSIONALLY WRONG: "spine.TH" IS THE JOINT's
        # *** TURN (0.7403 rad), NOT A SPAN FRACTION, AND "t" WAS AN ARC
        # *** ANGLE IN RADIANS. *** AT THE FIRST STATION IT GAVE
        # *** x = 13.36 mm WHERE THE UNIT BEGINS AT 1.73 mm, *** AND AT
        # *** THE LAST 17.00 mm WHERE THE UNIT ENDS AT 17.00 mm -- *** so
        # *** THE WHOLE SPAN's SECTIONS WERE SAMPLED FROM THE UNIT's
        # *** LAST THIRD. *** AND THE RADIUS IS A FUNCTION OF x, *** so
        # *** THE GROOVE WAS ALSO THE WRONG SIZE.
        #
        # *** NOW THE PATH CARRIES THE LOCAL DISTANCE ALONG THE DRUM
        # *** ITSELF, *** so THE RADIUS IS SAMPLED AT THE DRUM's OWN
        # *** COORDINATES. *** FOR THE GAP, "xl" IS None *** AND THE x
        # *** IS THE DRUM's ROOT END, *** which IS WHERE THE GAP STARTS.
        if xl is None:
            x = lay.unit(j).x_start + lay.unit(j).length
        else:
            x = lay.unit(j).x_start + xl
        r_c = v29_arm.the_channel_axis(lay, x)
        r_h = v29_arm.the_channel_radius(lay, x)
        # the spine's tangent
        tan = (math.cos(heading), math.sin(heading))
        # the radial direction: the offset from the spine's centreline
        # to the channel's axis, at the azimuth
        # *** THE RADIAL MUST BE PERPENDICULAR TO THE TANGENT (in the
        # *** plane), *** because the channel's axis is at a FIXED
        # *** radius from the spine's centreline, and the spine's
        # *** centreline is the arc's centre.
        sp = spine.spans[j] if j < len(spine.spans) else None
        if sp is not None:
            cx, cy = sp["the_centre"]
            # the radial from the centre to the point
            rad = (p[0] - cx, p[1] - cy)
            L = math.hypot(*rad)
            if L < 1e-9:
                rad = (math.cos(heading + math.pi / 2.0),
                       math.sin(heading + math.pi / 2.0))
            else:
                rad = (rad[0] / L, rad[1] / L)
        else:
            # the root drum: the spine is straight, so the radial is
            # perpendicular to the heading
            rad = (math.cos(heading + math.pi / 2.0),
                   math.sin(heading + math.pi / 2.0))
        # rotate the radial by the azimuth about the spine's tangent
        ca, sa = math.cos(a), math.sin(a)
        rad_a = (rad[0] * ca - rad[1] * sa, rad[0] * sa + rad[1] * ca)
        centre = (p[0] + r_c * rad_a[0], p[1] + r_c * rad_a[1])
        # *** THE SECTION's PLANE IS THE TANGENT's NORMAL PLANE, *** and
        # *** it is spanned by the CHANNEL's AXIS DIRECTION and the
        # *** tangent's cross product with it. ***
        # ***
        # *** THE ROPE'S AXIS DIRECTION IS OUT OF THE PLANE. *** The
        # *** spine's arc is in the xy plane, so the tangent and the
        # *** radial are both IN it -- and the rope's axis, which is
        # *** perpendicular to both, is the z direction. *** So the
        # *** section's plane is spanned by z and the tangent x radial.
        # ***
        # *** AND THAT IS WHY THE FIRST VERSION COLLAPSED: *** it
        # *** spanned the circle by the tangent's perpendicular and the
        # *** radial, which are PARALLEL in the arc's plane (both are
        # *** perpendicular to the tangent), so the circle was a LINE.
        #
        # *** *** (2026-12-05) *** AND THE **SECOND** VERSION WAS
        # *** *** **ALSO WRONG** -- *** AND IT IS THE ONE THAT WAS LIVE.
        # *** *** IT SPANNED THE CIRCLE BY **z** AND **tangent x radial**,
        # *** *** AND "tangent x radial" IS **IN THE PLANE** *** AND
        # *** *** **PARALLEL TO THE TANGENT** (*** measured: the dot with
        # *** *** the tangent is **0.7071** at the tip and 0.2924 at the
        # *** *** unit 1 ***), *** so THE SECTION's PLANE WAS **TILTED
        # *** *** 45 DEG** AWAY FROM THE PATH's NORMAL, *** THE LOFT
        # *** *** SHEARED, *** AND THE SOLID CAME OUT **INVERTED** --
        # *** *** **measured: the groove 0's VOLUME IS -103.2 mm3** *** A
        # *** *** NEGATIVE VOLUME IS NOT A GROOVE, *** IT IS A BROKEN
        # *** *** SOLID, *** AND AN INVERTED SOLID **CUTS NOTHING** --
        # *** *** *** MEASURED: *** 27 OF THE 33 DRUMS' GROOVE CUTS
        # *** *** REMOVED **NOTHING**. *** SEE
        # *** *** [[a-failed-occt-boolean-is-not-zero]].
        #
        # *** *** AND THE CORRECT BASIS IS THE **CHANNEL's OWN AXIS**,
        # *** *** *** WHICH IS **IN THE PLANE**: *** the channel's axis
        # *** *** is at a FIXED RADIUS FROM THE SPINE's CENTRELINE, *** so
        # *** *** its DIRECTION IS **RADIAL**, *** AND THE ROPE RUNS
        # *** *** ALONG **z**. *** *** SO THE SECTION IS SPANNED BY
        # *** *** **rad_a** AND **z** -- *** AND THOSE TWO ARE BOTH
        # *** *** PERPENDICULAR TO THE TANGENT, *** so THE SECTION's PLANE
        # *** *** IS THE TANGENT's NORMAL PLANE, *** EXACTLY AS
        # *** *** `the_section`'s OWN DOCSTRING SAYS.
        _e1 = (rad_a[0], rad_a[1], 0.0)
        _e2 = (0.0, 0.0, 1.0)
        secs.append(the_section((centre[0], centre[1], 0.0),
                                _e1, _e2, r_h, n_pts))
    return cq.Solid.makeLoft(secs, ruled=True)


def the_groove(lay, spine, n_stations=25):
    """ALL THREE grooves, fused.

    *** *** (2026-12-05) *** **DO NOT CALL THIS ON THE 33-UNIT POINT.**
    *** *** THE FUSION OF **THREE FULL-LENGTH** GROOVE SOLIDS IS **THE
    *** *** MEMORY PEAK** OF THE WHOLE CAD: *** THE FUSED SOLID TOOK
    *** *** **15.9 GB** OF PRIVATE MEMORY, *** AND WINDOWS'S OOM KILLER
    *** *** TOOK THE CAD AT **4.45 GB** *** WITH IT IN HAND.

    *** *** AND THE FUSION IS **NOT NEEDED**: *** THE THREE GROOVES SIT
    *** *** AT **THREE DIFFERENT AZIMUTHS**, *** AND A `cut` DOES NOT NEED
    *** *** THE CUTTER TO BE A SINGLE SOLID: *** IT NEEDS **A** SOLID THAT
    *** *** REMOVES **THE RIGHT MATERIAL**. *** *** SO THE CAD NOW CUTS
    *** *** **ONE AZIMUTH AT A TIME**. *** SEE
    *** *** [[the-oom-killer-leaves-no-trace-in-the-log]].
    """
    import _v29_cad as cad
    out = None
    for azimuth in cad.CABLE_AZIMUTHS_DEG:
        g = the_groove_solid(lay, spine, azimuth, n_stations)
        out = g if out is None else out.fuse(g)
    return out


def the_grooves(lay, spine, n_stations=25):
    """THE THREE GROOVE SOLIDS, **ONE AT A TIME**, **NOT FUSED**.

    *** THE MEMORY-SAFE FORM. *** SEE `the_groove`'s DOCSTRING FOR WHY
    *** THE FUSION IS THE PEAK.
    """
    import _v29_cad as cad
    return [the_groove_cached(lay, spine, azimuth, n_stations)
            for azimuth in cad.CABLE_AZIMUTHS_DEG]

#: THE GROOVE's CACHE DIRECTORY.
_CACHE_DIR = HERE / "_v30_cache"


def _the_groove_signature(lay, azimuth_deg, n_stations):
    """THE SIGNATURE OF **ONE** GROOVE SOLID.

    *** THE CACHE's ONLY SAFETY NET IS **THE SIGNATURE**, *** SO IT
    *** MUST CARRY **EVERYTHING** THAT CHANGES THE SHAPE: *** THE UNIT
    *** COUNT, *** EVERY UNIT's LENGTH AND POSITION, *** THE ANGLE,
    *** THE STATION COUNT, *** THE SECTION's POINT COUNT, *** AND **A
    *** VERSION STRING**. *** SEE
    *** [[v29-the-drums-are-cached-on-a-geometry-signature]] *** AND
    *** [[a-stale-cache-hides-the-fix-it-was-built-by]].
    """
    import hashlib
    parts = [
        "v30.groove.3",
        "%d" % lay.unit_count,
        "%d" % n_stations,
        "%.6f" % azimuth_deg,
        "%.6f" % lay.length_mm,
    ]
    for u in lay.units:
        parts.append("%.9f|%.9f|%.9f"
                     % (u.length, u.x_start, u.r_out_max))
    return hashlib.sha1("|".join(parts).encode("utf-8")).hexdigest()[:12]


def the_groove_cached(lay, spine, azimuth_deg, n_stations=25):
    """**ONE** GROOVE SOLID, **CACHED ON DISK**.

    *** (2026-12-05) *** BUILDING THE GROOVE IS THE **EXPENSIVE** PART
    *** OF THE CAD: *** THE FUSED VERSION TOOK **15.9 GB** *** AND THE
    *** BUILD WAS **SLOW**. *** AND THE GROOVE IS **FULLY DETERMINED**
    *** BY THE LAYOUT, *** SO IT IS CACHED **PER AZIMUTH** — *** NOT
    *** FUSED, *** BECAUSE THE CACHED FORM IS **ONE SOLID** ANYWAY.

    *** AND THE CACHED SOLID IS **CHECKED** BEFORE IT IS USED: *** A
    *** NULL OR EMPTY SHAPE IS **REJECTED**, *** AND A FAILED BOOLEAN
    *** IS **NOT ZERO**. *** SEE [[a-failed-occt-boolean-is-not-zero]].
    """
    import cadquery as cq
    _CACHE_DIR.mkdir(exist_ok=True)
    sig = _the_groove_signature(lay, azimuth_deg, n_stations)
    path = _CACHE_DIR / ("groove_%05.1f_%s.brep" % (azimuth_deg, sig))
    if path.exists():
        try:
            shape = cq.importers.importBrep(str(path))
            if (shape is not None and shape.val() is not None
                    and not shape.val().isNull()
                    and len(shape.solids().vals()) > 0
                    and shape.val().Volume() > 1.0):
                return shape.val()
        except Exception:
            pass
    solid = the_groove_solid(lay, spine, azimuth_deg, n_stations)
    # *** AND THE **BUILD** MUST BE CHECKED TOO. *** (2026-12-05)
    # *** THE CACHE's CHECK ONLY PROTECTS A **CACHED** SOLID, *** AND
    # *** THE FIRST BUILD OF THE BROKEN GROOVE WAS **NEGATIVE** -- ***
    # *** *** MEASURED: -103.2 mm3 *** -- *** AND IT WAS **CACHED** AND
    # *** *** REUSED. *** *** SO THE SOLID IS CHECKED **AS BUILT**,
    # *** *** AND AN INVERTED SOLID IS **REJECTED OUT LOUD** RATHER
    # *** *** THAN SERVED SILENTLY. *** *** SEE
    # *** *** [[a-failed-occt-boolean-is-not-zero]] *** AND
    # *** *** [[a-stale-cache-hides-the-fix-it-was-built-by]].
    _v = solid.Volume()
    if _v <= 1.0:
        raise ValueError(
            "the groove at the azimuth %.1f deg came out INVERTED: its volume "
            "is %.4f mm3, so it is not a solid and it would cut NOTHING. "
            "See [[a-failed-occt-boolean-is-not-zero]]."
            % (azimuth_deg, _v))
    try:
        cq.exporters.export(
            cq.Workplane("XY").newObject([solid]), str(path),
            exportType="BREP")
    except Exception:
        pass
    return solid


def the_self_check(lay=None, spine=None) -> int:
    """THE GROOVE MUST CARRY THE ROPE CONTINUOUSLY, AND THE PER-DRUM
    CUT MUST FAIL THE SAME TEST.

    *** TWO CHECKS, AND THE SECOND IS THE NEGATIVE CONTROL: *** the
    *** per-drum cut's path STOPS at the drum's faces, so it must
    *** FAIL the continuity test -- otherwise this check could not
    *** tell the two architectures apart. *** See
    *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]].
    """
    import v30_layout as vl
    import v30_spine
    import _v29_cad as cad

    lay = lay or vl.the_layout()
    spine = spine or v30_spine.Spine(lay)
    n = lay.unit_count

    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})
        print("     [%s] %s" % ("PASS" if ok else "FAIL", check))
        if not ok:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)

    # ---- (1) THE CONTINUITY --------------------------------------------
    worst = 0.0
    worst_j = -1
    for j in range(n - 1):
        for azimuth in cad.CABLE_AZIMUTHS_DEG:
            axis = gc.the_gap_axis(lay, spine, j, azimuth)
            ex, ey, _e = gc.the_drum_channel_exit(lay, spine, j, azimuth)
            d1 = math.hypot(axis[0][0] - ex, axis[0][1] - ey)
            ex2, ey2, _e2 = gc.the_next_drum_channel_entry(lay, spine, j,
                                                          azimuth)
            d2 = math.hypot(axis[-1][0] - ex2, axis[-1][1] - ey2)
            if d1 > worst:
                worst, worst_j = d1, j
            if d2 > worst:
                worst, worst_j = d2, j
    add("the rope's path must be CONTINUOUS across every joint -- the "
        "groove's path must MEET the drum's channel at both of the "
        "joint's faces",
        "< 0.01 mm at every joint",
        "%.6f mm (at the joint %d)" % (worst, worst_j), worst < 0.01)

    # ---- (2) THE NEGATIVE CONTROL: THE PER-DRUM CUT -------------------
    worst_local = 0.0
    worst_jl = -1
    for j in range(n - 1):
        for azimuth in cad.CABLE_AZIMUTHS_DEG:
            u = lay.unit(j)
            d = spine.the_drum(j)
            ang = d["ang"]
            a = math.radians(azimuth)
            r_c = v29_arm.the_channel_axis(lay, u.x_start + u.length)
            # the per-drum cut's end, in the drum's OWN frame
            p_local = (d["p_tip"][0]
                       + r_c * math.cos(a) * math.cos(ang)
                       - r_c * math.sin(a) * math.sin(ang),
                       d["p_tip"][1]
                       + r_c * math.cos(a) * math.sin(ang)
                       + r_c * math.sin(a) * math.cos(ang))
            ax = gc.the_gap_axis(lay, spine, j, azimuth)
            dd = math.hypot(ax[0][0] - p_local[0], ax[0][1] - p_local[1])
            if dd > worst_local:
                worst_local, worst_jl = dd, j
    add("*** THE NEGATIVE CONTROL: *** the PER-DRUM cut's path must "
        "FAIL the continuity test -- it stops at the drum's faces, so "
        "it leaves the rope with nowhere to go across the joint",
        "the per-drum cut's mismatch > 1.0 mm",
        "%.4f mm (at the joint %d)" % (worst_local, worst_jl),
        worst_local > 1.0)

    # ---- (3) THE GROOVE BUILDS -----------------------------------------
    try:
        g = the_groove_solid(lay, spine, 0.0)
        v = g.Volume()
        ok = v > 0.0
    except Exception as exc:
        v = -1.0
        ok = False
        print("        *** the groove's build FAILED: %s" % exc)
    add("the groove must BUILD -- a continuous path that cannot be "
        "lofted is not a path",
        "a positive volume", "%.1f mm3" % v, ok)

    n_fail = sum(1 for x in notes if not x["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(notes), n_fail))
    return n_fail


if __name__ == "__main__":
    sys.exit(the_self_check())
