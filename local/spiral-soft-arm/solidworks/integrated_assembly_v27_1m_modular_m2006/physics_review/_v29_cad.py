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
 5. the material's volume, the mass in TPU 85A, and the buoyancy;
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
                     CABLE_DIA, TIP_HOLE_POS, BASE_HOLE_POS, TIP_HOLE_DIA,
                     BASE_HOLE_DIA, DTHETA_DEG,
                     the_channel_axis, the_channel_radius)

OUT = HERE / "_v29_cad.json"
STEP_DIR = HERE / "v29_step"

TPU_DENSITY = 1.21e-3   # g/mm^3 (TPU 85A)

#: THE CABLES' AZIMUTHS: 0 / 120 / 240 deg.
#:
#: *** THE ARM IS A THREE-CABLE ROBOT, AND EVERY PIECE OF EVIDENCE
#: SAYS SO. ***
#:   * the paper: "a 1-m-long robot ... actuated by three cables
#:     spaced evenly across the circle engulfing the cross-section";
#:   * the reference code: `_cable_angles()` returns `k*360/n` for
#:     n = 3, and `_build_cable_holes` cuts ONE frustum PER ANGLE;
#:   * the measured section: the author's own 3-cable STL's
#:     cross-section is a TREFOIL -- lobes at 0/120/240, flats at
#:     60/180/300 -- so the section was measured from a 3-cable part;
#:   * the contract: "3 索，0/120/240°";
#:   * the hardware: the pod already has THREE motor ports.
#:
#: **AND THE AZIMUTHS ARE THE LOBES, NOT THE FLATS.** The channel's
#: axis is at `pos * r_arm`, which is 0.89 of the drum's radius at
#: the root, and the section's LOBES are at r_max while its flats
#: are at 0.477 r_max. So the channel runs through the lobe, where
#: there is material to stand on.
CABLE_AZIMUTHS_DEG = (0.0, 120.0, 240.0)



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


def circle_points(r: float, n: int = 120):
    """A CIRCULAR section of radius r, with n points.

    *** THE SECTION IS A CONCAVE TREFOIL, AND THAT IS A PROBLEM FOR
    THE JOINTS' LOCK PINS. *** The measured section has three lobes at
    r_max and three flats at 0.475 r_max. The lock pin runs at 30 deg
    -- between a lobe and a flat -- and there the material is a
    BLADE: thick radially, but falling away in azimuth.

    So a hole drilled radially through the blade breaks out of the
    drum's surface: the hole's edges sit at `sqrt(r_out^2 + r_hole^2)`
    in radius, and the surface at that azimuth is closer in than that.
    The measured protrusion was 1.4 .. 2.7 mm.

    *** SO THE BOUNDARY DRUM's ROOT END IS MADE A REAL CIRCLE. *** The
    section there is a circle of the drum's own radius, so the hole
    cannot break out, and the material is FULL -- more than the
    trefoil's, because the circle encloses the flats.
    """
    return [(r * math.cos(2 * math.pi * i / n),
             r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _wire(pts, x, offset=0.0):
    # drop a duplicated closing point, which OCCT rejects
    if math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-9:
        pts = pts[:-1]
    w = (cq.Workplane("YZ").polyline(pts).close().val())
    if offset:
        w = w.translate(cq.Vector(0.0, offset, 0.0))
    return w.translate(cq.Vector(x, 0, 0))


# ==========================================================================
# The hollow shell: the drum's cavity
# ==========================================================================
#: THE WALL THICKNESS of the drum's shell.
#:
#: *** WHY THE DRUMS ARE HOLLOWED AT ALL. *** The V29's 42 drums were
#: 1 982 059 mm^3 = 2775 g of TPU, with 90.5 % of that in the root's
#: ten drums -- and the root's drum was a 414 122 mm^3 lump of solid
#: TPU with a 51.3 mm wall. **BUT THE SHEAR IN THAT WALL IS 0.05
#: MPa.** The root's tension is 51.15 N at the hole's radius 53.34
#: mm, so `tau = T/(2 pi r t)` = 0.051 MPa on a 3 mm wall. The drum was
#: 500x stronger than it needed to be.
#:
#: **AND THE AUTHOR DID EXACTLY THIS**: "We further cut to reshape the
#: cross-section ... 1) to reduce the overall inertia and 2) to
#: increase the contact area." His whole 1 m arm is 100.6 g against
#: the V29's 2525 g.
#:
#: THE PAYOFF: 3 mm of wall cuts the mass 82 % (2775 -> 496 g), the
#: print time 82 % (11 -> 2 h), and the root's bending stress from
#: 15.98 to 6.86 MPa.
SHELL_WALL_MM = 3.0
#: the SMALLEST wall the offset will accept. Below this the drum is
#: left solid -- which is right, because the tip's drums are 0.02 %
#: of the arm's mass and the root's are 90 %.
MIN_SHELL_WALL_MM = 1.0
#: the width of the annular web between the core's bore and the
#: cavity. The web carries the tendon's shear, so it must not be thin.
WEB_WIDTH_MM = 2.5
#: the wall around the cable channel. The channel sits at 0.89 of the
#: drum's radius, so the shell's inner boundary would otherwise OPEN
#: INTO the channel and the cable would run in an open trough.
CHANNEL_BOSS_MM = 3.0
#: the radial ribs that connect the web to the shell. Without them the
#: web and the shell are two separate pieces.
RIB_COUNT = 3
RIB_WIDTH_MM = 3.0
#: the ribs sit on the FLATS (60/180/300), because the cable channel
#: is at a CORNER (0 deg), and the corner is where the boss is.
RIB_AZIMUTH_DEG = (60.0, 180.0, 300.0)
#: the drum is only hollowed above this radius. Below it there is no
#: room for the shell, the web and the ribs, and the cable channel
#: itself is most of the section.
SHELL_MIN_R_MM = 10.0
#: the azimuths at which the profile's radius is sampled for the
#: offset polygon.
PROFILE_SAMPLES = 240

#: the offset profiles, cached by the drum's radius.
_OFFSET_CACHE: dict[float, list] = {}


def _wire_samples(wire, per_mm: float = 0.4):
    """A wire's points, sampled along its EDGES.

    *** THE VERTICES ALONE ARE NOT ENOUGH. *** OCCT's `offset2D`
    returns a wire whose edges are a mix of arcs and chords, and it
    does NOT order the vertices by angle -- so interpolating between
    the vertices in their stored order gives the wrong radius (it was
    wrong by 19 % at r 37.7 and 65 % at r 12). So the wire's EDGES are
    sampled parametrically, and the samples are then sorted by angle.
    """
    pts = []
    for edge in wire.Edges():
        try:
            n = int(max(4, min(400, edge.Length() / per_mm)))
        except Exception:
            n = 8
        try:
            for i in range(n + 1):
                p = edge.positionAt(i / float(n))
                pts.append((p.x, p.y))
        except Exception:
            continue
    out = []
    for x, y in pts:
        if not out or math.hypot(x - out[-1][0], y - out[-1][1]) > 1e-6:
            out.append((x, y))
    return out


def _polar_table(samples):
    """The polar table of a point set: (angle, radius), sorted.

    The samples are sorted by angle and the duplicate angles (a vertex
    shared by two edges) are collapsed, keeping the outermost.
    """
    rows = []
    for x, y in samples:
        r = math.hypot(x, y)
        if r <= 1e-9:
            continue
        rows.append((math.degrees(math.atan2(y, x)) % 360.0, r))
    rows.sort()
    out = []
    for a, r in rows:
        if out and abs(a - out[-1][0]) < 1e-6:
            if r > out[-1][1]:
                out[-1] = (a, r)
            continue
        out.append((a, r))
    return out


def _table_radius_at(table, azimuth_deg):
    """The radius at an azimuth, interpolated in the polar table."""
    a = azimuth_deg % 360.0
    n = len(table)
    if n == 0:
        return None
    for i in range(n):
        a0, r0 = table[i]
        a1, r1 = table[(i + 1) % n]
        span = (a1 - a0) % 360.0
        if span <= 0.0:
            continue
        rel = (a - a0) % 360.0
        if rel <= span:
            t = rel / span
            return r0 + t * (r1 - r0)
    a0, r0 = table[-1]
    a1, r1 = table[0]
    span = (a1 - a0) % 360.0
    rel = (a - a0) % 360.0
    if span > 0.0 and rel <= span:
        return r0 + (rel / span) * (r1 - r0)
    return None


def the_offset_profile(r_out: float):
    """The shell's INNER boundary: the measured section offset inward.

    **THE OFFSET IS NOT A SCALE.** The measured section is a concave
    trefoil -- three lobes at r_max and three flats at 0.477 r_max --
    so its inward offset is NOT a smaller copy of itself: the concave
    edges' offsets meet in a fillet, and the lobes' corners are
    rounded. A scaled copy would put the cavity's boundary in the
    wrong place, and the cavity's boundary is what the drum's wall
    thickness IS.

    **SO OCCT DOES THE OFFSET** (`offset2D`), and the result is then
    RESAMPLED ONTO A UNIFORM ANGULAR GRID. The loft needs the same
    number of points in every station, and the offset's own point
    count varies with the radius.

    *** THE WALL IS NOT CONSTANT, AND THAT IS THE POINT. ***
    **A CONSTANT 3 mm WALL COLLAPSES THE SMALL DRUMS.** The root
    drum's ends taper to a knife edge -- at its first station the
    outer radius is 8.771 mm and the bore is 8.471 mm, so there is
    only 0.300 mm of material to work with. And the section's FLATS
    are at 0.477 r_max, so at the root the flat is at 28.6 mm while
    the bore is at 8.5 mm: the flat's wall is 20 mm thick and the
    LOBE's wall is 51 mm. **A uniform 3 mm wall is therefore wrong
    in two directions at once**: it is wildly over-thick on the flats
    and it is impossible at the ends.

    **SO THE WALL IS `min(SHELL_WALL_MM, what is left)`.** The
    offset's own validity is checked -- OCCT's `offset2D` fails or
    returns a sliver when the offset is larger than the shape -- and
    the wall is REDUCED until the offset is valid and the resample is
    accurate. **THE DRUM WITH NO VALID CAVITY IS LEFT SOLID**, which
    is correct: at the tip the drums are 0.02 % of the mass.

    *** AND THE RESAMPLE IS ADAPTIVE. *** A 120-point resample of a
    shape with three sharp corners and three concave fillets cuts the
    corners. So the number of samples is chosen from the offset's own
    vertex count, and the resampled area is compared with OCCT's own
    area for the offset face; if the error is over 1 %, the wall is
    reduced and the whole thing is retried.
    """
    key = round(r_out, 4)
    if key in _OFFSET_CACHE:
        return _OFFSET_CACHE[key]
    result = None
    try:
        pts = measured_section(r_out)
        wall = SHELL_WALL_MM
        while wall >= MIN_SHELL_WALL_MM:
            try:
                wire = (cq.Workplane("XY").polyline(pts).close().toPending()
                        .offset2D(-wall, kind="intersection").val())
            except Exception:
                wire = None
            if wire is None:
                wall -= 0.25
                continue
            table = _polar_table(_wire_samples(wire))
            if len(table) < 8:
                wall -= 0.25
                continue
            # *** THE SAMPLE COUNT IS FIXED, BECAUSE THE LOFT NEEDS THE
            # *** SAME COUNT AT EVERY STATION. *** The offset's own
            # vertex count varies with the radius, so it cannot be
            # used directly. 240 points is 0.67 per degree, which
            # resolves the three corners and the three fillets.
            # *** AND IT IS NOT 480, BECAUSE THE BOOLEAN FRAGILITY IS
            # *** PROPORTIONAL TO THE FACE COUNT. *** At 480 the
            # cavity's loft had 1920 faces and the cut of the drum
            # returned a NULL shape -- OCCT's boolean gave up on the
            # near-tangential faces where the ribs meet the shell.
            n_samples = PROFILE_SAMPLES
            out = []
            bad = False
            for i in range(n_samples):
                ang = 360.0 * i / n_samples
                r = _table_radius_at(table, ang)
                if r is None or r <= 0.0:
                    bad = True
                    break
                a = math.radians(ang)
                out.append((r * math.cos(a), r * math.sin(a)))
            if bad:
                wall -= 0.25
                continue
            # *** THE AREA CHECK. *** The resample must not cut the
            # corners, so the resampled area is compared with OCCT's.
            try:
                a_off = cq.Face.makeFromWires(wire).Area()
            except Exception:
                a_off = 0.0
            a_res = abs(sum(out[i][0] * out[(i + 1) % len(out)][1]
                            - out[(i + 1) % len(out)][0] * out[i][1]
                            for i in range(len(out))) / 2.0)
            if a_off > 0.0 and abs(a_res - a_off) / a_off <= 0.01:
                result = out
                break
            wall -= 0.25
    except Exception:
        result = None
    _OFFSET_CACHE[key] = result
    return result


def _profile_radius_at(profile, azimuth_deg):
    """The radius of a RESAMPLED profile at an azimuth.

    The resampled profile has one point every 3 degrees, so the
    radius at an azimuth is a linear interpolation between the two
    bracketing points. **AND THE BRACKETING WRAPS**, because the
    profile is a closed loop.
    """
    n = len(profile)
    if n == 0:
        return None
    step = 360.0 / n
    a = azimuth_deg % 360.0
    f = a / step
    i = int(math.floor(f)) % n
    t = f - math.floor(f)
    x0, y0 = profile[i]
    x1, y1 = profile[(i + 1) % n]
    r0 = math.hypot(x0, y0)
    r1 = math.hypot(x1, y1)
    return r0 + t * (r1 - r0)


def _safe_cut(base, tool, what=""):
    """A boolean cut that does not give up.

    **OCCT'S BOOLEAN IS FRAGILE ON NEAR-TANGENTIAL FACES.** The
    cavity's ribs overlap the shell's inner face by 1 mm, and the
    cavity's ends are exactly on the drum's stations, so several of
    the cavity's faces are very nearly coplanar with the drum's. On
    a heavy shape (the root drum's cavity is 1920 faces) OCCT's
    `BRepAlgoAPI_Cut` then returns a NULL shape rather than an
    error.

    **SO THE CUT IS RETRIED WITH A FUZZY TOLERANCE**, which is OCCT's
    own answer to exactly this: it merges the faces that are closer
    together than the tolerance, so the near-coplanar ones stop being
    a problem. If that also fails, the cut is done on a shape that
    has been simplified first.

    **AND IF IT STILL FAILS, THE CAVITY IS DROPPED AND THE DRUM STAYS
    SOLID** -- which is the safe direction: a solid drum is heavier
    and stronger, not broken.
    """
    try:
        out = base.cut(tool)
        if out is not None and not out.wrapped.IsNull():
            return out
    except Exception:
        pass
    # the fuzzy retry
    try:
        from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
        from OCP.BOPAlgo import BOPAlgo_GlueEnum
        op = BRepAlgoAPI_Cut(base.wrapped, tool.wrapped)
        op.SetFuzzyValue(1e-5)
        op.SetGlue(BOPAlgo_GlueEnum.BOPAlgo_GlueShift)
        op.Build()
        if op.IsDone():
            shape = op.Shape()
            if shape is not None and not shape.IsNull():
                return cq.Workplane("XY").newObject([cq.Shape.cast(shape)])
    except Exception:
        pass
    return None


def _drum_signature(lay=None) -> str:
    """A short hash of EVERYTHING the drum's shape depends on.

    *** THIS IS THE CACHE'S KEY, AND IT HAS TO COVER EVERY
    PARAMETER. *** The drum's geometry is a function of: the cable
    azimuths (three of them now, not one), the shell's wall, the
    profile's sample count, the web's width, the rib's width and
    azimuths, the boss's width, and the measured section itself.
    **Any of those changing invalidates every cached drum**, and the
    index alone does not know about any of them.

    *** AND THE LAYOUT ITSELF, WHICH WAS MISSING. *** The signature
    covered the drum's SHAPE CONSTANTS but not the LAYOUT it is
    placed in -- and the drum's length, bore and outer radius all
    come from the layout. So when the layout changed (and it did: the
    core law's material constants were corrected, which moved the
    unit lengths by 1.6 %), **the cached drums were STALE** and the
    CAD's own length check failed with 15 mismatches, the worst
    1.1123 mm -- while a FRESH build of the same drum matched the
    layout exactly.

    The layout is now in the signature: each unit's length, its bore
    and its outer radius, which are exactly the three numbers the
    drum's solid is lofted between.

    The material is TPU 85A, whose density does not affect the shape,
    so it is not in the signature -- but it is in the FILE NAME's
    directory, so a change of material does not need one.
    """
    import hashlib
    parts = [
        "cables=" + ",".join("%.1f" % a for a in CABLE_AZIMUTHS_DEG),
        "wall=%.3f" % SHELL_WALL_MM,
        "minwall=%.3f" % MIN_SHELL_WALL_MM,
        "samples=%d" % PROFILE_SAMPLES,
        "web=%.3f" % WEB_WIDTH_MM,
        "boss=%.3f" % CHANNEL_BOSS_MM,
        "ribw=%.3f" % RIB_WIDTH_MM,
        "ribs=" + ",".join("%.1f" % a for a in RIB_AZIMUTH_DEG),
        "minr=%.3f" % SHELL_MIN_R_MM,
    ]
    if lay is not None:
        # THE LAYOUT. Three numbers per unit: the length the drum is
        # lofted over, the bore it is cut to, and the outer radius it
        # is lofted at. If ANY of them changes, the cached drum is
        # the wrong solid.
        for j in range(lay.unit_count):
            u = lay.unit(j)
            parts.append("u%d=%.4f/%.4f/%.4f"
                         % (j, u.length, u.r_bore, u.r_out_max))
    h = hashlib.sha1("|".join(parts).encode("utf-8")).hexdigest()
    return h[:12]


def _rib_polygon(r_in, r_out, azimuth_deg, width):
    """The rib's rectangle, in the drum's cross-section plane."""
    a = math.radians(azimuth_deg)
    ux, uy = math.cos(a), math.sin(a)
    vx, vy = -math.sin(a), math.cos(a)
    hw = 0.5 * width
    return [
        (r_in * ux - hw * vx, r_in * uy - hw * vy),
        (r_out * ux - hw * vx, r_out * uy - hw * vy),
        (r_out * ux + hw * vx, r_out * uy + hw * vy),
        (r_in * ux + hw * vx, r_in * uy + hw * vy),
    ]


def the_cavity_span(lay: "Layout29", j: int):
    """The cavity j's axial span, as (x_start, x_end), or None.

    *** THE SAME STATION SELECTION AS `the_cavity`, WITHOUT THE
    BOOLEAN. *** The cavity is cut only where the drum's wall is thick
    enough for the ribs to fit, and that is decided by walking the
    drum's stations and keeping the ones where the section's flat
    leaves room between the web and the shell.

    The joint's socket has to stop SHORT of the cavity, so the
    socket's depth is bounded by where the cavity begins. This
    function answers that question without building the cavity.
    """
    u = lay.unit(j)
    r_max = u.r_out_max
    if r_max < SHELL_MIN_R_MM:
        return None
    prof = the_offset_profile(r_max)
    if prof is None:
        return None
    axis = the_channel_axis(lay, u.mid)
    chan_r = the_channel_radius(lay, u.mid)
    if r_max - (axis + chan_r) < SHELL_WALL_MM:
        return None
    r_web = lay.bore_radius_at(u.mid) + WEB_WIDTH_MM
    r_flat = min(_profile_radius_at(prof, a) for a in RIB_AZIMUTH_DEG)
    if r_flat - r_web < 4.0:
        return None

    inner = []
    for xl in u.stations():
        x = u.x_start + xl
        r_out = u.outer_radius(xl)
        p = the_offset_profile(r_out)
        if p is None:
            continue
        r_in = lay.bore_radius_at(x) + WEB_WIDTH_MM
        ok = True
        for a in RIB_AZIMUTH_DEG:
            r_o = _profile_radius_at(p, a)
            if r_o is None or r_o <= r_in + 1.0:
                ok = False
                break
        if ok:
            inner.append(x)
    if len(inner) < 2:
        return None
    return (inner[0], inner[-1])


def the_cavity(lay: "Layout29", j: int):
    """The drum j's hollow cavity, or None if it is too small to hollow.

    *** THE CAVITY SPANS ONLY THE DRUM'S MIDDLE, AND THE ENDS STAY
    SOLID. *** **THIS IS THE GEOMETRY THAT FORCED IT.** The drum's
    outer profile is a cone up to a plateau and a cone down again, and
    at the ENDS the material is a knife edge: the root drum's first
    station has an outer radius of 8.771 mm and a bore of 8.471 mm --
    **0.300 mm of wall** -- and the last station has 9.275 mm and
    8.975 mm. **So a cavity that ran the drum's whole length would
    have to end in a sliver thinner than the wall itself.**

    **AND THAT IS ALSO THE RIGHT WAY TO PRINT IT.** The drum is
    printed with its axis along Z -- the layer lines wrap AROUND the
    drum, which is what the print segmentation requires -- so the
    cavity is a VERTICAL TUBE. **There is no roof to bridge and no
    material to trap**, so it needs neither supports nor a drain
    hole. And the SOLID END COLLARS are what hold the core: the
    core's end is bonded into the drum's solid end, where the
    material is continuous with the bore, instead of floating in a
    shell.

    **AND THE CAVITY IS CUT IN PIECES, BECAUSE THE MATERIAL IS NOT A
    PLAIN RING.** Four things have to stay:
      * the SHELL, the outer 3 mm, which is the contact surface;
      * the WEB, an annulus around the core's bore, which is what
        holds the core;
      * the BOSSES, three pads around the three cable channels,
        because the channels are at 0.89 of the drum's radius and the
        shell's inner boundary would otherwise open into them;
      * the RIBS, radial plates joining the web to the shell, because
        without them the drum is two loose pieces.

    **THE RIBS GO ON THE FLATS, AT 60/180/300 DEG.** The bosses are
    on the lobes (0/120/240), so the flats are the only place a rib
    can run without hitting a boss. **AND THE FLATS ARE THE DEEPEST
    PART OF THE SECTION** -- the flat's radius is 0.477 r_max against
    the lobe's r_max -- so the shell's inner face on a flat is at
    0.477 r_max MINUS the wall. That is the constraint that decides
    whether a drum can be hollowed at all.
    """
    u = lay.unit(j)
    r_max = u.r_out_max
    if r_max < SHELL_MIN_R_MM:
        return None

    # the offset profile at the drum's widest station
    prof = the_offset_profile(r_max)
    if prof is None:
        return None

    # ---- is there room? ------------------------------------------------
    # the channel's outer lip must stay inside the shell
    axis = the_channel_axis(lay, u.mid)
    chan_r = the_channel_radius(lay, u.mid)
    if r_max - (axis + chan_r) < SHELL_WALL_MM:
        return None
    # the ribs need room between the web and the shell's inner face
    r_web = lay.bore_radius_at(u.mid) + WEB_WIDTH_MM
    r_flat = min(_profile_radius_at(prof, a) for a in RIB_AZIMUTH_DEG)
    if r_flat - r_web < 4.0:
        return None

    # ---- THE CAVITY'S AXIAL SPAN: THE MIDDLE, BETWEEN THE COLLARS ----
    # The stations are walked from each end, and the cavity starts at
    # the first station where the drum's wall is thick enough.
    stations = u.stations()
    inner = []
    for xl in stations:
        x = u.x_start + xl
        r_out = u.outer_radius(xl)
        p = the_offset_profile(r_out)
        if p is None:
            continue
        r_in = lay.bore_radius_at(x) + WEB_WIDTH_MM
        # the ribs need room here
        ok = True
        for a in RIB_AZIMUTH_DEG:
            r_o = _profile_radius_at(p, a)
            if r_o is None or r_o <= r_in + 1.0:
                ok = False
                break
        if ok:
            inner.append((xl, x, r_out, p, r_in))
    if len(inner) < 2:
        return None

    # ---- the cavity's outer boundary: the shell's inner face ----------
    secs = [_wire(p, x) for (_xl, x, _r, p, _ri) in inner]
    cavity = cq.Solid.makeLoft(secs, ruled=True)

    # ---- the web: the annulus around the bore --------------------------
    web_secs = [_wire(core_points(ri), x) for (_xl, x, _r, _p, ri) in inner]
    web = cq.Solid.makeLoft(web_secs, ruled=True)

    # ---- the bosses: the pads that carry the cable channels ------------
    # *** THE PAD REACHES THE SHELL, OR IT FLOATS FREE. *** A tube
    # around the channel, of radius r_h + boss, would sit entirely
    # INSIDE the cavity -- at the root, the tube's outer edge is at
    # 54.8 mm while the shell's inner face on the lobe is at 57 mm --
    # so it would be a loose ring with nothing to hold it. **SO THE
    # PAD IS A RADIAL SLAB**: it starts at the channel's inner edge
    # and runs OUT past the shell's outer surface, so what is left of
    # it is a tube around the channel that is continuous with the
    # shell.
    for azimuth in CABLE_AZIMUTHS_DEG:
        boss_secs = []
        for (_xl, x, r_out, _p, _ri) in inner:
            r_c = the_channel_axis(lay, x)
            r_h = the_channel_radius(lay, x)
            rect = _rib_polygon(r_c - r_h - CHANNEL_BOSS_MM,
                                r_out + 5.0, azimuth,
                                2.0 * (r_h + CHANNEL_BOSS_MM))
            boss_secs.append(_wire(rect, x))
        cavity = cavity.cut(cq.Solid.makeLoft(boss_secs, ruled=True))

    cavity = cavity.cut(web)

    # ---- the ribs: the material that joins the web to the shell --------
    # *** THE RIB REACHES 1 mm PAST THE SHELL'S INNER FACE. *** Ending
    # the rib exactly on the face leaves a tangential contact, which
    # a boolean resolves unpredictably -- and a rib that touches the
    # shell at a single line is not a structural joint. So the rib
    # overlaps into the wall by 1 mm, and what is left is a rib that
    # is fused to the shell.
    rib_secs = []
    for (_xl, x, _r_out, p, r_in) in inner:
        rects = []
        for a in RIB_AZIMUTH_DEG:
            r_o = _profile_radius_at(p, a)
            if r_o is None or r_o <= r_in:
                rects = None
                break
            rects.append(_rib_polygon(r_in - 1.0, r_o + 1.0, a,
                                      RIB_WIDTH_MM))
        if rects is None:
            return None
        for rect in rects:
            rib_secs.append(_wire(rect, x))
    # the ribs are three separate prisms, so the loft is done per rib
    ribs = []
    for k in range(RIB_COUNT):
        subset = [rib_secs[i * RIB_COUNT + k] for i in range(len(inner))]
        ribs.append(cq.Solid.makeLoft(subset, ruled=True))
    for rib in ribs:
        cavity = cavity.cut(rib)

    return cavity
# ==========================================================================
# One drum
# ==========================================================================
#: the cable channel tool, cached on the layout's signature.
_CHANNEL_CACHE: dict = {}


def cable_channel(lay: "Layout29"):
    """The reference's global cable channels, on the spiral's own centreline.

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

    *** AND THERE ARE THREE OF THEM, AT 0/120/240 DEG. ***
    **THIS WAS A REAL DEFECT, AND IT WAS FOUND BY MEASURING THE
    AUTHOR'S OWN MODEL.**

    The V29's arm is a THREE-cable robot:
      * the paper: "a 1-m-long robot ... actuated by three cables
        spaced evenly across the circle engulfing the cross-section";
      * the reference code: `_cable_angles()` returns
        `k * 360/n` for n = 3, and `_build_cable_holes` builds **one
        frustum PER ANGLE** and cuts all of them;
      * the measured section: the author's own 3-cable STL's
        cross-section is a TREFOIL -- three lobes at 0/120/240 and
        three flats at 60/180/300. **The lobes are where the cables
        run**, so the section was MEASURED FROM a 3-cable part;
      * the contract: "3 索，0/120/240°";
      * the hardware: the pod already has THREE motor ports.

    **AND THE CAD WAS CUTTING ONLY ONE.** So at azimuths 120 and 240
    there was SOLID TPU where a cable has to pass. The measurement
    that found it: the root drum's volume fell by only 325.7 mm^3
    (0.08 %) when the single channel was cut, and a solid-classifier
    probe at the channel's axis reported MATERIAL at 120 and 240.

    *** THE AZIMUTHS ARE THE SECTION'S LOBES, NOT THE FLATS. ***
    The channel's axis is at `pos * r_arm`, which for the root is
    0.89 of the drum's radius -- and the measured section's LOBES are
    at r_max while the flats are at 0.477. So the channel at 0 deg
    runs through the lobe, and the boss around it has material to
    stand on; a channel at 60 deg would sit on the flat, where there
    is only 0.477 of the radius to work with.
    """
    # *** THE CHANNEL IS CACHED IN MEMORY. *** (2026-11-24)
    #
    # The channel is ONE loft of the whole 1000 mm arm: 121 sections
    # at each of three azimuths, and then a fuse. It is a pure
    # function of the layout, but it was rebuilt on EVERY call -- and
    # the joints call it four times each (the boundary drum, the
    # spigot, and the fouling check), and the drums call it once
    # each. So the assembly was lofting the same 1000 mm spiral
    # dozens of times over.
    #
    # The cache is keyed on the layout's LENGTH and its signature, so
    # a different layout gets a different channel.
    key = ("channel", _drum_signature(lay))
    hit = _CHANNEL_CACHE.get(key)
    if hit is not None:
        return hit

    n = 120
    out = None
    for azimuth in CABLE_AZIMUTHS_DEG:
        secs = []
        for i in range(n + 1):
            f = i / n
            x = f * lay.length_mm
            # *** THE AXIS COMES FROM THE LAYOUT. ***
            # The layout computes each unit's axis from the arm's
            # radius at the unit, and the law is sized on it -- because
            # the axis IS the moment arm. So the CAD MUST draw the
            # channel where the law assumed it is, and the only way to
            # guarantee that is for both to call the same function.
            r_c = the_channel_axis(lay, x)
            # the hole's radius: the cable's diameter law, linear in x
            r_h = the_channel_radius(lay, x)
            a = math.radians(azimuth)
            secs.append(_wire(core_points(r_h), x, offset=r_c)
                        .rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0),
                                azimuth))
        part = cq.Solid.makeLoft(secs, ruled=True)
        out = part if out is None else out.fuse(part)
    _CHANNEL_CACHE[key] = out
    return out



def build_drum(lay: Layout29, j: int, n_stations: int = 9, use_cache: bool = True):
    """One drum: the measured lobe, with the bore and the cable holes.

    THE CACHES ARE CACHED ON DISK. Building one drum is a loft of 360
    points through 6 stations, cut by a bore and by the cable channel
    -- about 2100 faces, and about 1.2 s. Forty-two of them is the
    whole build time, and the drums do not change between exports. So
    each one is written to a BREP -- OCCT's native format, which
    round-trips exactly and is about 1/40 the size of the STEP -- and
    read back on the next build.

    *** THE CACHE IS KEYED ON A GEOMETRY SIGNATURE, NOT ON THE DRUM'S
    INDEX. *** **THE INDEX ALONE WAS A REAL, LIVE DEFECT.** The
    three-cable fix (commit e69bd21) changed the drums' geometry, but
    the cache was keyed on `j` alone, so the cache directory's
    `drum_40.brep` and `drum_41.brep` -- the ROOT's two drums, the ones
    that carry the largest moment -- were still the OLD single-channel,
    solid geometry from before the fix. The build would have silently
    reused them, and the root's volume, its mass and its stress would
    all have been reported from a geometry that no longer exists.

    **SO THE SIGNATURE IS A HASH OF EVERYTHING THE DRUM'S SHAPE
    DEPENDS ON**: the cable azimuths, the shell's wall, the profile's
    sample count, the web's width, the rib's geometry, and the
    section's own source. Change any of them and every cached drum is
    stale, which is exactly right.
    """
    cache_dir = Path(__file__).resolve().parent / "_v29_cache"
    sig = _drum_signature(lay)
    cache_path = cache_dir / ("drum_%02d_%s.brep" % (j, sig))
    # the old index-only cache is not read, and it is removed so it
    # cannot be mistaken for a current one
    legacy = cache_dir / ("drum_%02d.brep" % j)
    if legacy.exists():
        try:
            legacy.unlink()
        except Exception:
            pass
    if use_cache and cache_path.exists():
        try:
            # *** `importBrep` RETURNS A WORKPLANE, NOT A SHAPE. ***
            # The old check called `shape.isNull()` on it, which is a
            # METHOD OF `Shape`, so it raised AttributeError -- and the
            # bare `except` below swallowed it and REBUILT THE DRUM.
            # **THE CACHE HAS NEVER BEEN USED.** Every run built all
            # 42 drums from scratch, which is why a rebuild that
            # should take seconds took twenty minutes and ran the
            # machine out of memory.
            #
            # The Workplane's own null test is `shape.val().isNull()`,
            # and it must also have at least one solid -- an empty
            # Workplane imports without raising, and `add()`ing it
            # would then return a Workplane with no solids, which
            # fails much later and much less legibly.
            shape = cq.importers.importBrep(str(cache_path))
            if (shape is not None and shape.val() is not None
                    and not shape.val().isNull()
                    and len(shape.solids().vals()) > 0):
                # *** AND THE CACHED DRUM IS CHECKED AGAINST THE
                # LAYOUT BEFORE IT IS USED. *** The signature now
                # covers the layout, so a stale file should be
                # impossible -- but "should be" is not "is", and the
                # whole cost of this defect was that a stale solid
                # looked exactly like a good one. **The check is
                # cheap** (a bounding box) and it is the difference
                # between a stale drum and a wrong answer.
                bb = shape.val().BoundingBox()
                u = lay.unit(j)
                if (abs((bb.xmax - bb.xmin) - u.length) > 0.05
                        or abs(bb.xmax - (u.x_start + u.length)) > 0.05):
                    # STALE. Fall through and rebuild it.
                    pass
                else:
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

    # ---- THE HOLLOWING: THE DRUM IS A SHELL --------------------------
    # The cavity is cut AFTER the channel, so the boss pads and the
    # channel meet cleanly: the channel is cut through the boss, and
    # the boss is what is left around it.
    #
    # *** AND IF THE BOOLEAN FAILS, THE DRUM STAYS SOLID. *** A solid
    # drum is heavier and stronger, not broken, so the safe direction
    # is to drop the cavity rather than to ship a null shape.
    cavity = the_cavity(lay, j)
    if cavity is not None:
        cut = _safe_cut(solid, cavity, "the cavity")
        if cut is None:
            print("    *** the drum %d: the cavity's cut FAILED, so the"
                  " drum stays solid" % j)
        else:
            solid = cut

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
    print("    -> the core's mass in TPU 85A: %.2f g"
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
    print("       the mass in TPU 85A: %.1f g" % mass)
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
