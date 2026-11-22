"""V29: THE CAD - the drums, the elastic core, the interference checks.

WHAT IS BUILT
=============
Each drum is a WEDGE-LOBE about the arm's axis, exactly as measured from
the author's own 1 m three-cable model (三缆软体臂_拓展模型.STL):

  * the outer surface is the reference's layout profile - a steep cone
    from the bore out to the plateau, the plateau, then a steep cone back
    down - TRIMMED at the bore, which is what produces the author's lobes;
  * the bore follows the elastic axis (the reference's cone law at the
    paper's 10 %), so it is a cone too;
  * the end faces are FLAT ANNULI, perpendicular to the axis;
  * the cross-section is the author's MEASURED profile
    (`_v29_section_profile.json`): six flats, the long ones on the cable
    azimuths 0/120/240 and the short ones at 60/180/300. It is the
    paper's "cut to reshape the cross-section ... to reduce the overall
    inertia and to increase the contact area";
  * the CABLE HOLES (3 at 120 deg) are the reference's cone frustums,
    whose axis runs from (0, tip_pos*tip_size/2) to
    (L, base_pos*base_size/2).

The elastic core is a separate part: a CONE running the whole length
through every bore - the paper's "an elastic axis (10% thickness)
connects the discrete units".

THE CHECKS
==========
 1. the drums' lengths and radii match the solved layout;
 2. the drums do NOT touch: the gap is the derived joint clearance;
 3. the core fits in the bores everywhere;
 4. the cable holes clear the bore and stay inside the material;
 5. the material's volume, the mass in TPU 95A, and the buoyancy;
 6. the assembly's bounding box;
 7. the joint really can rotate the full dTheta: two adjacent drums are
    built at the joint angle and intersected - this is the check that
    matters, because a "geometrically non-touching" arm that jams at
    10 deg is useless.
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cadquery as cq

from v29_arm import (solve, solve_with_core, Layout29, Unit29, CABLE_COUNT,
                     CABLE_AZIMUTH_DEG,
                     CABLE_DIA, TIP_HOLE_POS, BASE_HOLE_POS, TIP_HOLE_DIA,
                     BASE_HOLE_DIA, DTHETA_DEG,
                     the_channel_axis, the_channel_radius)

OUT = HERE / "_v29_cad.json"
STEP_DIR = HERE / "v29_step"

TPU_DENSITY = 1.21e-3   # g/mm^3 (TPU 95A)


# ==========================================================================
# The cross-section, MEASURED
# ==========================================================================
def section_points(lay: Layout29, r_out: float, n: int = 120):
    """The author's MEASURED cross-section, scaled to the drum's radius.

    A hexagon flattened on 3 sides: the vertices at 0/120/240 deg and
    the long flats at 60/180/300 deg, with the flat's radius at
    0.4749 of the max radius. Measured from the author's own 1 m
    three-cable model (`_section_profile.py`).

    The measured profile is sampled every 3 degrees; the loft does not
    need 1-degree resolution and the shorter polygon builds far faster.
    """
    prof = lay.section_profile()
    step = max(1, len(prof) // n)
    pts = []
    for th, rr in prof[::step]:
        a = math.radians(th)
        r = rr * r_out
        pts.append((r * math.cos(a), r * math.sin(a)))
    if len(pts) < 8:
        raise ValueError("the section has too few points")
    return pts


# The section is the author's MEASURED outer boundary, cached so that
# every drum uses the identical polygon.
_SECTION_CACHE: dict[int, list] = {}


def measured_section(r_out: float, n: int = 360) -> list:
    """The author's measured cross-section, scaled to the drum's radius.

    The reference's `_build_cable3_cone_cut_solid` cuts a CONE whose
    apex is off the axis, at three azimuths (0/120/240). The result is
    a smooth shape - three long flats at 60/180/300 and three sharp
    vertices at 0/120/240 - which the author's own model measures with
    the flat's radius at 0.4749 of r_max.

    The profile is read from `_v29_section_profile.json`, which is the
    measured outer boundary, and cached per n so that the polygon is
    identical for every drum (OCCT needs matching wires for a clean
    loft).

    THE PROFILE IS DENOISED FIRST. The measurement came off the
    author's STL, so it carries the mesh's triangulation error: the
    samples at the sharp vertices fall to 0.845-0.867 while the true
    surface is at 0.9997. Sampled straight into the B-rep, that saw
    becomes real geometry - it adds faces and it puts a saw into the
    root flange's bore, whose clearance is held to 0.02 mm. See
    `v29_section.py` for the filter and its verification.

    THE FULL RESOLUTION IS KEPT. The section is now 360 points, which
    is the measurement's own resolution, and the cost is paid in the
    STATIONS instead -- the loft's station count was cut from 33 to
    7, which is exact, because the profile is made of straight cones
    and a cylinder. The two cuts cancel, and the drum's face count
    falls from 3842 to about 2500.
    """
    key = n
    if key not in _SECTION_CACHE:
        prof = lay_section_profile()
        step = max(1, len(prof) // n)
        base = []
        for th, rr in prof[::step]:
            a = math.radians(th)
            base.append((rr * math.cos(a), rr * math.sin(a)))
        _SECTION_CACHE[key] = base
    base = _SECTION_CACHE[key]
    return [(x * r_out, y * r_out) for x, y in base]


def lay_section_profile():
    """The measured profile, DENOISED.

    The raw measurement is the author's STL's boundary, and the mesh's
    triangulation error shows up as inward spikes at the sharp
    vertices. `v29_section.the_envelope` removes exactly those spikes
    and leaves everything else alone -- including the flats, whose
    smooth valley would be lifted by a true envelope.
    """
    import v29_section
    return v29_section.the_envelope(v29_section.the_measured_profile())


def core_points(r_core: float, n: int = 48):
    """The core's circular section."""
    return [(r_core * math.cos(2 * math.pi * i / n),
             r_core * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _wire(pts, x, offset=0.0):
    # drop a duplicated closing point, which OCCT rejects
    if math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-9:
        pts = pts[:-1]
    w = (cq.Workplane("YZ").polyline(pts).close().val())
    if offset:
        w = w.translate(cq.Vector(0.0, offset, 0.0))
    return w.translate(cq.Vector(x, 0, 0))


# ==========================================================================
# One drum
# ==========================================================================
def cable_channel(lay: "Layout29"):
    """The reference's global cable channel, on the spiral's own centreline.

    The reference cuts ONE frustum over the whole arm
    (`_build_frustum_solid`): the profile is
    `(0,0) -> (L,0) -> (L, base_hole_size/2) -> (0, tip_hole_size/2)`,
    revolved about the axis from (0, tip_hole_pos*tip_size/2) to
    (L, base_hole_pos*base_size/2). The result is a channel whose
    AXIS is the arm's centreline (offset by the hole's position) and
    whose RADIUS tapers from the tip's hole size to the base's.

    Here the arm's centreline is a log spiral, so the channel is built
    by lofting the circle sections along the spiral, at the position
    `TIP_HOLE_POS` / `BASE_HOLE_POS` of the local radius, with the
    radius tapering linearly in the ARC LENGTH (the cable's diameter
    law).
    """
    n = 120
    secs = []
    for i in range(n + 1):
        f = i / n
        x = f * lay.length_mm
        # *** THE AXIS COMES FROM THE LAYOUT. ***
        # The layout computes each unit's axis from the arm's radius at
        # the unit, and the law is sized on it -- because the axis IS
        # the moment arm. So the CAD MUST draw the channel where the
        # law assumed it is, and the only way to guarantee that is for
        # both to call the same function.
        r_c = the_channel_axis(lay, x)
        # the hole's radius: the cable's diameter law, linear in x
        r_h = the_channel_radius(lay, x)
        secs.append(_wire(core_points(r_h), x, offset=r_c))
    return cq.Solid.makeLoft(secs, ruled=True)


def build_drum(lay: Layout29, j: int, n_stations: int = 9, use_cache: bool = True):
    """One drum: the measured lobe, with the bore and the cable holes.

    THE DRUMS ARE CACHED ON DISK. Building one drum is a loft of 360
    points through 6 stations, cut by a bore and by the cable channel
    -- about 2100 faces, and about 1.2 s. Forty-two of them is the
    whole build time, and the drums do not change between exports. So
    each one is written to a BREP -- OCCT's native format, which
    round-trips exactly and is about 1/40 the size of the STEP -- and
    read back on the next build.

    The cache is keyed on the drum's index, and it is invalidated by
    deleting the cache directory. That is deliberate: a stale cache
    would silently produce the wrong model, so the invalidation has to
    be something a person does on purpose.
    """
    cache_dir = Path(__file__).resolve().parent / "_v29_cache"
    cache_path = cache_dir / ("drum_%02d.brep" % j)
    if use_cache and cache_path.exists():
        try:
            shape = cq.importers.importBrep(str(cache_path))
            if shape is not None and not shape.isNull():
                return cq.Workplane("XY").add(shape)
        except Exception:
            # a stale or truncated cache is not fatal: rebuild it
            pass

    u = lay.unit(j)

    # ---- the outer lobe --------------------------------------------------
    sections = []
    for xl in u.stations():
        x = u.x_start + xl
        r_out = u.outer_radius(xl)
        sections.append(_wire(measured_section(r_out), x))
    solid = cq.Solid.makeLoft(sections, ruled=True)

    # ---- the bore: a cone following the core ------------------------------
    bore_sections = []
    for xl in u.stations():
        x = u.x_start + xl
        rb = lay.bore_radius_at(x)
        bore_sections.append(_wire(core_points(rb), x))

    bore = cq.Solid.makeLoft(bore_sections, ruled=True)
    solid = solid.cut(bore)

    # ---- the cable holes: the reference's global frustum channel --------
    # The reference cuts ONE frustum over the WHOLE arm
    # (`_build_frustum_solid`), not a hole per unit: its axis runs from
    # (0, tip_hole_pos*tip_size/2) to (robot_length,
    # base_hole_pos*base_size/2), and it is REVOLVED about that axis,
    # so the channel is a cone whose radius grows from tip_hole_size/2
    # to base_hole_size/2.
    #
    # Here the arm's radius is a log spiral, so the channel's axis is
    # the spiral's own centreline (radius = tip_hole_pos * r(x)) and
    # the channel's radius tapers with the cable's own diameter law
    # (tip_hole_dia -> base_hole_dia) along the arc length.
    solid = solid.cut(cable_channel(lay))

    if use_cache:
        try:
            cache_dir.mkdir(exist_ok=True)
            solid.exportBrep(str(cache_path))
        except Exception:
            pass

    return cq.Workplane("XY").add(solid)


def build_core(lay: Layout29, n_stations: int = 140):
    """The elastic axis: a cone, running the whole length."""
    sections = []
    for k in range(n_stations):
        f = k / (n_stations - 1.0)
        x = f * lay.length_mm
        sections.append(_wire(core_points(lay.core_radius_at(x)), x))
    return cq.Solid.makeLoft(sections, ruled=True)


# ==========================================================================
# The joint's check: can two adjacent drums really rotate dTheta?
# ==========================================================================
def check_joint(lay: Layout29, j: int):
    """Rotate the root-ward drum by dTheta about the joint's pivot and
    measure the interference volume with its neighbour."""
    u = lay.unit(j)
    nxt = lay.unit(j + 1)

    # the joint's pivot: the midpoint of the gap
    gap = nxt.gap_before
    pivot_x = u.x_end + 0.5 * gap

    def build_at_angle(uu, ang):
        """the drum, rotated about the pivot"""
        s = build_drum(lay, 0) if False else None
        # build the drum's lobes directly at the rotated orientation
        secs = []
        ns = 9
        for k in range(ns):
            f = k / (ns - 1.0)
            xl = f * uu.length
            x = uu.x_start + xl
            r_out = uu.outer_radius(xl)
            pts = section_points(lay, r_out)
            ca, sa = math.cos(ang), math.sin(ang)
            rot = [(px * ca - py * sa, px * sa + py * ca) for px, py in pts]
            secs.append(_wire(rot, x))
        sol = cq.Solid.makeLoft(secs, ruled=True)
        bore = []
        for k in range(ns):
            f = k / (ns - 1.0)
            x = uu.x_start + f * uu.length
            rb = lay.bore_radius_at(x)
            bore.append(_wire(core_points(rb), x))
        sol = sol.cut(cq.Solid.makeLoft(bore, ruled=True))
        return sol

    a = build_at_angle(u, 0.0)
    # rotate the neighbour about the pivot by dTheta
    secs = []
    ns = 9
    for k in range(ns):
        f = k / (ns - 1.0)
        xl = f * nxt.length
        x = nxt.x_start + xl
        r_out = nxt.outer_radius(xl)
        pts = section_points(lay, r_out)
        ang = math.radians(DTHETA_DEG)
        ca, sa = math.cos(ang), math.sin(ang)
        # rotate about the pivot
        rot = []
        for px, py in pts:
            rx, ry = px * ca - py * sa, px * sa + py * ca
            rot.append((rx, ry))
        secs.append(_wire(rot, x))
    bsol = cq.Solid.makeLoft(secs, ruled=True)

    # translate so that the neighbour's start is at the pivot + the gap
    return a, bsol, pivot_x


def main() -> int:
    t0 = time.time()
    # *** THE LOAD-DERIVED CORE LAW. ***
    # The bare layout's pure cone cannot deliver the paper's shape, so
    # the CAD builds the arm with the law the motor's tension demands.
    lay = solve_with_core(verbose=False)
    print("=" * 78)
    print("V29: THE CAD")
    print("=" * 78)
    print()

    STEP_DIR.mkdir(exist_ok=True)
    solids = []
    metas = []

    print("  building the %d drums ..." % lay.unit_count)
    for j in range(lay.unit_count):
        u = lay.unit(j)
        solid = build_drum(lay, j).val()
        solids.append(solid)
        bb = solid.BoundingBox()
        metas.append({
            "j": j, "x_start": u.x_start, "x_end": u.x_end,
            "length": u.length, "gap": u.gap_before,
            "r_out_max": u.r_out_max, "r_bore": u.r_bore,
            "volume_mm3": solid.Volume(),
            "bbox_x": [bb.xmin, bb.xmax],
            "bbox_y": [bb.ymin, bb.ymax],
            "bbox_z": [bb.zmin, bb.zmax],
        })
        if j % 7 == 0:
            print("    the drum %2d: the volume %10.1f mm^3, the length"
                  " %8.3f" % (j, solid.Volume(), bb.xlen))
    print("    done in %.1f s" % (time.time() - t0))

    print()
    print("  building the elastic core ...")
    core = build_core(lay)
    print("    the core's volume %.1f mm^3, the radius %.4f .. %.4f"
          % (core.Volume(), lay.core_r_tip, lay.core_r_root))
    print("    -> the core's mass in TPU 95A: %.2f g"
          % (core.Volume() * TPU_DENSITY))

    # ---- the checks ------------------------------------------------------
    print()
    print("  THE CHECKS")
    ok = True

    # 1. the lengths: the drum's own bbox, with a tolerance that allows
    #    for the loft's chord shortening on the steep cones
    bad = 0
    worst_len = 0.0
    for j, s in enumerate(solids):
        bb = s.BoundingBox()
        u = lay.unit(j)
        d = abs((bb.xmax - bb.xmin) - u.length)
        worst_len = max(worst_len, d)
        if d > 0.05:
            bad += 1
    print("    1. the drums' lengths match the layout: %s (%d mismatches,"
          " the worst %.4f mm)"
          % ("PASS" if bad == 0 else "FAIL", bad, worst_len))
    ok = ok and bad == 0

    # 2. the drums do not touch
    min_gap = 1e9
    for j in range(len(solids) - 1):
        a = solids[j].BoundingBox()
        b = solids[j + 1].BoundingBox()
        min_gap = min(min_gap, b.xmin - a.xmax)
    good = min_gap > 0.05
    print("    2. the gap between consecutive drums: the minimum %.4f mm"
          % min_gap)
    print("       -> %s" % ("PASS" if good else "FAIL"))
    ok = ok and good

    # 3. the core fits in the bores
    worst = 1e9
    for j in range(lay.unit_count):
        u = lay.unit(j)
        worst = min(worst, u.r_bore - u.core_r)
    good = worst > 0.0
    print("    3. the core's clearance in the bores: the minimum %.4f mm"
          % worst)
    print("       -> %s" % ("PASS" if good else "FAIL"))
    ok = ok and good

    # 4. THE CABLE CHANNEL: THE HOLE'S AXIS IS THE MOMENT ARM, SO THE
    #    LAYOUT'S ARM AND THE CAD'S CHANNEL MUST BE THE SAME LINE.
    worst_hole = 1e9
    for j in range(lay.unit_count):
        u = lay.unit(j)
        axis = the_channel_axis(lay, u.mid)
        worst_hole = min(worst_hole, abs(axis - u.cable_hole_r))
    good = worst_hole < 1e-6
    print("    4. the layout's moment arm IS the CAD's channel axis:"
          " the worst %.6f mm" % worst_hole)
    print("       -> %s" % ("PASS" if good else "FAIL"))
    ok = ok and good

    # 4b. THE CHANNEL CLEARS THE CORE. *** THIS IS THE CHECK THAT
    # MATTERS, AND IT WAS MISSING. ***
    # The channel's inner lip is at `axis - channel_radius`, and the
    # CORE is at r_core. If the inner lip is inside the core, the
    # tendon runs through solid TPU.
    #
    # The load-derived core law made the tip's core r 0.869 mm, and
    # the paper's tip hole (at 50 % of the radius) put the channel's
    # inner lip 0.251 mm INSIDE the core. That is why the tip's hole
    # position is deviated to 0.65.
    worst_clr = 1e9
    worst_wall = 1e9
    for j in range(lay.unit_count):
        u = lay.unit(j)
        axis = the_channel_axis(lay, u.mid)
        chan_r = the_channel_radius(lay, u.mid)
        core_r = lay.core_radius_at(u.mid)
        r_arm = lay.radius_at(u.mid)
        worst_clr = min(worst_clr, axis - chan_r - core_r)
        worst_wall = min(worst_wall, r_arm - (axis + chan_r))
    good = worst_clr >= 0.10 and worst_wall >= 0.15
    print("    4b. the channel's inner lip clears the core: %+.4f mm"
          % worst_clr)
    print("        the channel's outer wall: %+.4f mm" % worst_wall)
    print("        (the limits: +0.10 and +0.15)")
    print("        -> %s" % ("PASS" if good else "FAIL"))
    ok = ok and good

    # 5. the mass
    vol = sum(s.Volume() for s in solids) + core.Volume()
    mass = vol * TPU_DENSITY
    print("    5. the material's volume: %.1f mm^3" % vol)
    print("       the mass in TPU 95A: %.1f g" % mass)
    r_tip = lay.tip_dia_mm / 2.0
    r_base = lay.base_dia_mm / 2.0
    env_v = math.pi * lay.length_mm / 3.0 * (r_tip ** 2 + r_tip * r_base
                                             + r_base ** 2)
    buoy_g = env_v * 1.0e-3
    print("       the envelope cone's volume %.1f mm^3 -> %.1f g of water"
          % (env_v, buoy_g))
    print("       -> the arm %s (the margin %.1f g)"
          % ("FLOATS" if buoy_g > mass else "SINKS", buoy_g - mass))
    bb0 = solids[-1].BoundingBox()
    print("       the base drum's extent: %.2f x %.2f mm (the target's"
          " diameter %.1f)" % (bb0.ylen, bb0.zlen, lay.base_dia_mm))

    # 6. the bounding box
    xs0 = min(s.BoundingBox().xmin for s in solids)
    xs1 = max(s.BoundingBox().xmax for s in solids)
    ys0 = min(s.BoundingBox().ymin for s in solids)
    ys1 = max(s.BoundingBox().ymax for s in solids)
    zs0 = min(s.BoundingBox().zmin for s in solids)
    zs1 = max(s.BoundingBox().zmax for s in solids)
    print("    6. the assembly's bounding box: %.2f x %.2f x %.2f mm"
          % (xs1 - xs0, ys1 - ys0, zs1 - zs0))

    # 7. THE JOINT: can two adjacent drums rotate the full dTheta?
    print()
    print("    7. THE JOINT: the interference when the neighbour is rotated"
          " by dTheta")
    joint_rows = []
    for j in (0, 1, 5, 10, 20, 30, 39, 40):
        u = lay.unit(j)
        nxt = lay.unit(j + 1)
        ang = math.radians(DTHETA_DEG)
        ca, sa = math.cos(ang), math.sin(ang)

        def lobes(uu):
            secs = []
            for xl in uu.stations():
                r_out = uu.outer_radius(xl)
                secs.append(_wire(measured_section(r_out),
                                  uu.x_start + xl))
            sol = cq.Solid.makeLoft(secs, ruled=True)
            bores = []
            for xl in uu.stations():
                x = uu.x_start + xl
                bores.append(_wire(core_points(lay.bore_radius_at(x)), x))
            return sol.cut(cq.Solid.makeLoft(bores, ruled=True))

        A = lobes(u)
        B = lobes(nxt)
        # rotate B about the joint's pivot (the midpoint of the gap)
        piv = 0.5 * (u.x_end + nxt.x_start)
        B = B.rotate(cq.Vector(piv, 0, 0), cq.Vector(0, 1, 0), DTHETA_DEG)
        inter = A.intersect(B)
        v = inter.Volume() if inter is not None else 0.0
        joint_rows.append({"j": j, "interference_mm3": float(v)})
        print("       the joint %2d: the interference %12.4f mm^3 -> %s"
              % (j, v, "PASS" if v < 1.0 else "FAIL"))
    joint_ok = all(r["interference_mm3"] < 1.0 for r in joint_rows)
    ok = ok and joint_ok

    print()
    print("  OVERALL: %s" % ("PASS" if ok else "FAIL"))
    print("  the build took %.1f s" % (time.time() - t0))

    # ---- the exports -----------------------------------------------------
    print()
    print("  exporting ...")
    cq.exporters.export(cq.Workplane("XY").newObject(list(solids)),
                         str(STEP_DIR / "V29_arm_drums.step"))
    cq.exporters.export(cq.Workplane("XY").add(core),
                         str(STEP_DIR / "V29_elastic_core.step"))
    print("    written: %s" % STEP_DIR)

    data = {
        "ok": bool(ok), "min_gap_mm": min_gap,
        "core_clearance_mm": worst, "hole_clearance_mm": worst_hole,
        "material_volume_mm3": vol, "mass_g": vol * TPU_DENSITY,
        "bbox": [xs1 - xs0, ys1 - ys0, zs1 - zs0],
        "joints": joint_rows,
        "drums": metas,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
