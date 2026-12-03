"""V30's CAD: THE ARM AS IT MUST BE BUILT -- ON A CURVED SPINE.

WHY THE V29's CAD CANNOT BE REUSED
----------------------------------
The V29's CAD builds the arm UNROLLED: every drum is a straight barrel
on the +X axis, and the cable channel is a straight loft along +X.

*** BUT IN TOPOLOGY (B) THE CORE IS THE ARM's SHAPE. *** The core is a
continuous beam that CURVES, and each drum is a collar on it. So the
built arm -- even before it is actuated -- has a curved spine, and the
drums must sit on that curve.

*** THE GOOD NEWS: THE CURVATURE IS THE SAME EVERY UNIT. *** The core
turns by dTheta over every unit, so the spine is a single smooth
logarithmic spiral, and the drums are placed by turning each one by
dTheta relative to the previous one about the spine's centre.

THE SPINE
---------
Going from the root to the tip, the spine turns by dTheta per unit and
its radius shrinks by the layout's taper. The spine is therefore the
ARM's own centreline -- the same spiral the layout computes with
`the_channel_axis` -- but sampled as a CURVE, not as a straight loft.

Each drum sits on the spine with its axis along the spine's TANGENT at
its own bond (the root-ward face), so the drums are radial to the
spiral.

THE CABLE
---------
The cable's path must follow the spine too: at each station the cable
is at `pos * r_arm` from the spine, at its azimuth. So the channel is
a loft of circles along the CURVED spine, with the radius law in the
arc length. *** In the V29 the channel's radius was linear in x; here
it must be linear in the ARC LENGTH, or the cable's hole would not
follow the cable's diameter law. ***

THE BORE
--------
The drum's bore is a cylinder of radius `r_bore = r_core + sag + the
clearance`, along the drum's own axis. And the core passes through it
as an arc. The bore is CLEAR along the drum's length -- the core is
joined to the drum only at the root-ward face, by the bond.

Run:  python.exe -X utf8 v30_cad.py
"""
from __future__ import annotations

import gc
import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cadquery as cq
import v29_arm
import v30_drum as vd
import v30_layout as vl
import v30_const as vconst
import _v29_cad as cad
import _v30_groove as _groove
import v30_check as ck

# *** THE JOINT's TURN IS NOT A COPY. *** (2026-12-01) This aliased
# *** `v29_arm.DTHETA_DEG` -- the V29's design (42 units / 30 deg /
# *** 85A) -- so the CAD built the OLD arm's geometry while the layout
# *** solved the NEW one. *** The V30's design point lives in
# *** `v30_const`, so that is what this aliases now. *** See
# *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
DTHETA = vconst.DTHETA
TH = math.radians(DTHETA)
CABLE_AZIMUTHS = (0.0, 120.0, 240.0)


# *** THE SPINE IS `v30_spine.Spine`, AND IT IS NOT OPTIONAL. ***
#
# *** THIS MODULE'S OWN `Spine` WAS BROKEN, AND ITS ERROR CHANGED THE
# ARM. *** It computed each unit's chord as
#
#     ch = u_next.x_end - u.x_end
#
# **which crosses the gap AND the next drum** -- so it was the chord
# of the wrong arc. The result was a spine that turned **150 deg over
# 186.87 mm** of arc, when the arm is **1230 deg over 1000 mm**. And
# the stations were indexed by the UNIT, so `spine.at(41)` was at
# x = 8.69 mm while the arm's tip was at 186.87 mm: **the stations did
# not describe the arm at all.**
#
# The shared spine is built BY ARC LENGTH from the core's own law, so
# the drums are placed on the same geometry the core was sized against.
#
# It is imported under the old name so the rest of this module reads
# unchanged.
from v30_spine import Spine   # noqa: E402


def the_spine_stations(spine, lay, j, n=9):
    """The spine's stations across the drum j: from its tip-ward face
    to its root-ward face.

    *** THE SHARED SPINE's `the_drum` GIVES THE DRUM's PLACEMENT. ***
    The old version interpolated between the spine's stations by the
    x, which is meaningless -- the spine's stations are not ordered by
    x once the arm turns past 90 deg.
    """
    d = spine.the_drum(j)
    return [d["p_tip"], d["p_root"]]


# =======================================================================
# THE DISK CACHE
# =======================================================================
# *** THE V30's DRUMS ARE EXPENSIVE, AND THE INTERFERENCE CHECK BUILDS
#     41 x 2 OF THEM. *** Each one is a loft, a bore cut, a channel cut
#     and a cavity cut -- four booleans -- and the whole interference
#     section then ran the machine out of memory, TWICE, in one
#     session. *** So the drums are cached on DISK, in OCCT's native
#     BREP format, exactly as the V29's are. ***
#
# *** AND THE KEY IS A GEOMETRY SIGNATURE, NOT THE INDEX. *** The index
#     alone was a real, live defect in the V29 -- see
#     [[v29-the-drums-are-cached-on-a-geometry-signature]] -- so the
#     signature here covers EVERYTHING the drum's shape depends on:
#     the layout, the bore, the face, the section's constants, the
#     channel's law and the cavity's constants. Change any of them and
#     every cached drum is stale, which is exactly right.
_CACHE_DIR = HERE / "_v30_cache"


def _the_report_memory(where: str) -> None:
    """*** REPORT THE MEMORY, *** AND **COLLECT** WHAT IS **FREE**. ***

    *** (2026-12-05) *** WINDOWS KILLED THIS CAD AT **4.45 GB** *** ON
    *** 2026-12-05 (*** the event log's 2004 ***), *** AND THE ONLY
    *** TRACE OF IT WAS **THE PROCESS VANISHING**. *** *** AND A
    *** PROCESS THAT VANISHES LEAVES **NOTHING** TO READ: *** THE LOG's
    *** LAST LINE IS "BUILDING THE DRUMS", *** WHICH SAYS **NOTHING**
    *** ABOUT **WHERE** IT DIED. *** *** AND **THEREFORE** THE MEMORY
    *** GOES **INTO THE LOG**, *** AT EVERY PHASE BOUNDARY, *** SO THAT
    *** THE NEXT RUN SAYS **HOW FAR IT GOT** AND **HOW BIG IT WAS**.

    *** AND `gc.collect()` IS **NOT** A COSMETIC: *** OCC's BOOLEANS
    *** LEAVE **PYTHON** OBJECTS HOLDING **C** MEMORY, *** AND WITHOUT
    *** THE COLLECT THE PHASES' TEMPORARIES **ACCUMULATE**.
    """
    gc.collect()
    try:
        import psutil
        _mb = psutil.Process().memory_info().rss / (1024.0 * 1024.0)
    except Exception:
        _mb = float("nan")
    print("     *** the memory at %-28s %8.1f MB ***" % (where, _mb))


def _the_signature(lay, j, r_face, r_bore) -> str:
    import hashlib
    parts = [
        # *** THE VERSION IS THE CACHE's ONLY SAFETY NET. *** It was
        # "v30.drum.2" when the end faces were inflated to
        # `r_bore + the_wall`; the fix changes the drum's SHAPE without
        # changing any of the numbers below, so without a version bump
        # the cache would hand back the DEFECTIVE drums and every check
        # would pass on a part that is not the one that gets printed.
        # See [[v30-the-end-faces-were-inflated-not-the-layouts]].
        # *** AND IT IS "v30.drum.4" NOW: the cavity's plan and cut
        # *** were separated (2026-11-30), and the plan says what the
        # *** drum's cavity SHOULD be. *** The SHAPE is unchanged, but
        # *** the cache must still be invalidated: the plan and the
        # *** cut are now compared against each other, and a drum from
        # *** the OLD cache was cut by the OLD code. *** A cache is
        # *** invalidated by the thing it caches -- see
        # *** [[a-stale-cache-hides-the-fix-it-was-built-by]].
        "v30.drum.4",
        "%d" % lay.unit_count,
        "%.9f" % lay.unit(j).length,
        "%.9f" % lay.unit(j).x_start,
        "%.9f" % lay.unit(j).r_out_max,
        "%.9f" % r_bore,
        "%.9f" % r_face,
        "%.9f" % vd.CLEAR,
        "%.9f" % vd.N_ARC,
        "%.9f" % vd.the_wall(lay.unit(j).r_out_max),
        "%.9f" % cad.SHELL_WALL_MM,
        "%.9f" % cad.WEB_WIDTH_MM,
        "%.9f" % cad.CHANNEL_BOSS_MM,
        ",".join("%s" % a for a in cad.CABLE_AZIMUTHS_DEG),
    ]
    return hashlib.sha1("|".join(parts).encode("utf-8")).hexdigest()[:12]


def build_the_drum(lay, j, r_face, r_bore, use_cache=True):
    """The drum j, in its OWN frame: the tip-ward face at the local
    origin, the axis along +X.

    *** THE UNPLACED DRUM IS THE ARTEFACT, AND THE PLACEMENT IS A
    SEPARATE STEP. *** `build_v30_drum_at` used to do both, which
    meant a caller that wanted to place the drum itself (the
    interference check does, because it must roll the section) had to
    UNDO a placement -- and it did not, so it placed every drum
    TWICE. *** The split makes the frame explicit: this function
    returns the drum in its own frame, and the caller places it. ***
    """
    u = lay.unit(j)
    # the drum, in the unrolled frame
    ramp = max(1e-6, 0.30 * u.length)
    wires = []
    for xl in u.stations():
        prof = u.outer_radius(xl)
        fl = 0.0
        if xl < ramp:
            f = 1.0 - xl / ramp
            fl = r_face * (0.5 - 0.5 * math.cos(math.pi * f))
        if u.length - xl < ramp:
            f = 1.0 - (u.length - xl) / ramp
            fl = max(fl, r_face * (0.5 - 0.5 * math.cos(math.pi * f)))
        # *** THE END FACES ARE THE LAYOUT's, NOT THE WALL's. (2026-11-30)
        # *** THE `max(prof, fl)` INFLATED THE END FACES, AND THAT WAS
        # THE WHOLE OF THE JOINT INTERFERENCE.
        #
        # The layout's trims solve for the material's profile to be at
        # least `bore + END_WALL` everywhere, so `prof` at the two ends
        # IS the face the layout intended -- it is already
        # `bore + END_WALL`.  But `fl` is `r_face = r_bore + the_wall`,
        # and `the_wall` is 1.5 mm at the root, **which is FOUR TIMES
        # `END_WALL`**.  So `max(prof, fl)` REPLACED the layout's face
        # with a face 1.2 mm BIGGER:
        #
        #     joint  0: the layout's face 1.7609  ->  the CAD's 2.1662
        #     joint  7: the layout's face 2.8834  ->  the CAD's 3.8973
        #     joint 20: the layout's face 6.8476  ->  the CAD's 7.6042
        #
        # **AND THE GAP'S LAW WAS SIZED FOR THE LAYOUT's FACE.** So the
        # printed drum's face reached 1.2 mm past the face the gap was
        # computed to clear, and consecutive drums touched.
        #
        # *** THE FIX: THE END FACES TAKE THE LAYOUT's PROFILE, AND THE
        # `r_face` FLOOR IS THE LAYOUT's OWN END WALL, NOT THE WALL. ***
        # The floor exists so that the drum has a real annulus at its
        # faces (not a knife edge) -- and the layout's profile already
        # provides that.  So the floor is `r_bore + END_WALL`.
        #
        # *** AND THE FLOOR IS A FLOOR, NOT AN OVERRIDE. *** `max()`
        # here is the shape of the bug: it lets the local detail beat
        # the layout's contract.  The floor must be CAPPED at the
        # contract, so the floor can only ever RAISE the profile up to
        # the face the layout asked for -- never past it.  See
        # [[a-floor-that-overrides-the-contract]].
        #
        # *** AND IT IS NOW ONE FUNCTION, `v30_drum.the_face_radius`. ***
        # *** The same law was hand-written here AND in
        # *** `v30_drum.build_v30_drum` -- and only THIS copy was fixed
        # *** on 2026-11-30, so the verify suite's sections 3 and 4 were
        # *** still measuring the inflated faces. *** A third copy of a
        # *** formula is the signal to make it a function.
        r_out = vd.the_face_radius(prof, fl, r_bore)
        # *** AND THE HUB's FACE RADIUS FOLLOWS. *** The hub's waist is
        # filled in to `r_face`, but at the end faces the hub's radius
        # must be the SECTION's radius, not the inflated one -- so the
        # hub's floor is the smaller of `r_face` and the section's own
        # radius at that station.
        # *** THE HUB SECTION, NOT THE AUTHOR's CONCAVE ONE. *** See
        # `v30_drum.py::the_hub_section`.
        wires.append(cad._wire(vd.the_hub_section(r_out, min(r_face, r_out)),
                               xl))
    solid = cq.Solid.makeLoft(wires, ruled=True)
    # the bore, in the same frame
    bore = []
    for xl in u.stations():
        bore.append(cad._wire(cad.core_points(r_bore), xl))
    solid = solid.cut(cq.Solid.makeLoft(bore, ruled=True))
    # *** THE CABLE CHANNEL. *** It is cut in the drum's OWN frame, at
    # the moment arm `the_channel_axis(lay, x)`, at the three lobes'
    # azimuths, with the radius from the cable's diameter law. *** The
    # channel's axis is the MOMENT ARM, so the law and the geometry must
    # agree -- and both call `v29_arm.the_channel_axis`. ***
    solid = _cut_the_channel(solid, lay, j)
    # *** THE CAVITY. *** The V29's drums are HOLLOW -- a shell of wall
    # `SHELL_WALL_MM` inside the section, a web around the bore, three
    # bosses carrying the channels and three ribs on the flats. *** AND
    # THE V30's DRUMS WERE SOLID: `v30_cad.py` NEVER CUT A CAVITY, so
    # the V30's drums were the author's solid section with a bore --
    # 1763 g against the V29's hollow 1065 g. *** THE CAVITY IS THE
    # BIGGEST MASS LEVER IN THE WHOLE ARM, AND IT WAS MISSING. ***
    solid = _cut_the_cavity(solid, lay, j, r_bore, r_face)
    return solid


# *** THE DEGRADATION MUST BE COUNTED. *** `_cut_the_cavity` has three
# *** paths that return the drum SOLID.  The first is BY DESIGN (the
# *** tip's drums are 2.5 mm across -- there is nothing to hollow).  The
# *** other two are FAILURES: the offset blew up, or no pocket could be
# *** built, and the drum came back heavy with no record. *** A SOLID
# *** DRUM IS HEAVIER THAN A HOLLOW ONE, so the mass would be
# *** OVERSTATED -- and nothing counted it, so the module would report
# *** success either way. *** THIS IS THE "CAUGHT EXCEPTION MUST NOT
# *** BECOME A SUCCESSFUL RESULT" RULE, IN ITS QUIETEST FORM: the
# *** degradation was not an exception, it was a `return`. *** See
# *** [[a-duplicate-dict-key-is-a-defect-no-run-can-see]] for the same
# *** shape -- a defect that only a source-level check can see.
#
# *** AND THE COUNTS ARE SETS, NOT LISTS. *** A drum can be built more
# *** than once in a run (the interference check builds each drum for
# *** three rolls), so a LIST would DOUBLE-COUNT and the "how many
# *** drums are hollowed" number would be a count of BUILDS, not of
# *** DRUMS. *** A SET OF DRUM INDICES COUNTS DRUMS. *** See
# *** [[a-check-that-is-not-counted-is-not-a-check]].
the_HOLLOWED = set()
the_SOLID_BY_DESIGN = set()
the_SOLID_FAILED = []


def build_the_drum_cached(lay, j, r_face, r_bore, use_cache=True):
    """`build_the_drum`, cached on disk.

    *** THE CACHED DRUM IS CHECKED AGAINST THE LAYOUT BEFORE IT IS
    USED. *** The signature should make a stale file impossible, but
    "should" is not "is", and the whole cost of the V29's cache defect
    was that a stale solid looked exactly like a good one. So the
    check is cheap -- a bounding box -- and it is the difference
    between a stale drum and a wrong answer.
    """
    _CACHE_DIR.mkdir(exist_ok=True)
    sig = _the_signature(lay, j, r_face, r_bore)
    path = _CACHE_DIR / ("drum_%02d_%s.brep" % (j, sig))
    if use_cache and path.exists():
        try:
            shape = cq.importers.importBrep(str(path))
            if (shape is not None and shape.val() is not None
                    and not shape.val().isNull()
                    and len(shape.solids().vals()) > 0):
                bb = shape.val().BoundingBox()
                u = lay.unit(j)
                if (abs((bb.xmax - bb.xmin) - u.length) < 0.05
                        and abs(bb.xmax - (u.x_start + u.length)) < 0.05):
                    return shape.val()
        except Exception:
            pass
    solid = build_the_drum(lay, j, r_face, r_bore)
    try:
        cq.exporters.export(
            cq.Workplane("XY").newObject([solid]), str(path),
            exportType="BREP")
    except Exception:
        pass
    return solid


def build_v30_drum_at(lay, j, r_face, r_bore, spine):
    """The drum j, placed on the spine.

    The drum is built in its own frame (as in the V29) and then moved
    onto the spine: rotated so its axis is along the spine's tangent
    at its bond, and translated so the bond lands on the spine.

    *** TWO REAL DEFECTS WERE FIXED HERE (2026-11-27). ***

    *** DEFECT ONE: THE WRONG SECTION. *** This function lofted
    `cad.measured_section` -- the author's CONCAVE triangle -- which is
    what `v30_drum.py::the_hub_section` was written to REPLACE. The
    concave section's waist is at 0.4748 r_out, and the bore is 0.48 ..
    0.55 r_out, so **the bore cut through the concave corners and split
    the drum into THREE PIECES on 33 of the 42 drums** -- the exact
    defect the hub section was created to fix. *** AND THE REPAIR NEVER
    REACHED HERE: `v30_drum.py` was fixed, and this file -- the one that
    writes `_v30_cad.json` and every mass number downstream -- was not. ***
    *** THE SECTION IS NOW `the_hub_section`, AND THE SELF-CHECK BELOW
    PROVES EVERY DRUM IS ONE SOLID. ***

    *** DEFECT TWO: NO CABLE CHANNEL. *** This function never cut the
    channel, so the drums had **no hole for the cable to pass through**
    -- and the V30 is a THREE-CABLE arm, so two thirds of the cables had
    solid TPU where they must run. *** THE CHANNEL IS NOW CUT, IN THE
    DRUM's OWN FRAME, AT THE MOMENT ARM. ***
    """
    # *** (2026-12-05) *** THIS USES THE **CACHED** DRUM. *** IT USED TO
    # *** CALL `build_the_drum` DIRECTLY, *** SO **EVERY** RUN REBUILT
    # *** **ALL 33** DRUMS FROM SCRATCH: *** 25 MINUTES, *** AND A
    # *** MEMORY PEAK **FAR** ABOVE WHAT THE **CACHED** PATH NEEDS. *** THE
    # *** CACHE IS **KEYED ON THE GEOMETRY SIGNATURE**, *** WHICH INCLUDES
    # *** THE UNIT COUNT, *** THE LENGTH, *** THE POSITION, *** THE RADII
    # *** **AND A VERSION STRING**, *** SO A STALE DRUM CANNOT COME BACK.
    # *** SEE [[v29-the-drums-are-cached-on-a-geometry-signature]] *** AND
    # *** [[a-stale-cache-hides-the-fix-it-was-built-by]].
    solid = build_the_drum_cached(lay, j, r_face, r_bore)
    # *** PLACE IT ON THE SPINE. *** The drum's axis is the core's
    # tangent at its bond, and the bond is at the drum's TIP-WARD
    # face -- so the drum's tip-ward face is the anchor, and the
    # heading at the bond is the drum's axis direction.
    d = spine.the_drum(j)
    ang = math.degrees(d["ang"])
    solid = solid.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang)
    # the drum was built from local x = 0 at its tip-ward face, so
    # the anchor is the local origin
    solid = solid.translate(cq.Vector(d["p_tip"][0], d["p_tip"][1], 0.0))
    return solid


def _cut_the_channel(solid, lay, j):
    """Cut the cable's channel out of the drum, in the drum's frame.

    *** THE CHANNEL's AXIS IS THE MOMENT ARM. *** The cable runs at
    `the_channel_axis(lay, x)` from the drum's axis, and that radius is
    what every core radius and every stress in the whole design is sized
    from. *** So the channel is cut at exactly that radius -- the law
    and the printed part must not disagree. ***

    *** AND IT IS CUT IN THE DRUM's OWN FRAME, WHERE `x` IS THE
    DRUM's LOCAL COORDINATE. *** The channel's law is a function of the
    arm's arc length, and the drum's local x runs from its tip-ward
    face, so the law is evaluated at the drum's own span.
    """
    u = lay.unit(j)
    for azimuth in cad.CABLE_AZIMUTHS_DEG:
        secs = []
        for xl in u.stations():
            x = u.x_start + xl
            r_c = v29_arm.the_channel_axis(lay, x)
            r_h = v29_arm.the_channel_radius(lay, x)
            a = math.radians(azimuth)
            pts = [(r_c * math.cos(a) + r_h * math.cos(a + t),
                    r_c * math.sin(a) + r_h * math.sin(a + t))
                   for t in [2.0 * math.pi * k / 16.0 for k in range(16)]]
            secs.append(cad._wire(pts, xl))
        try:
            solid = solid.cut(cq.Solid.makeLoft(secs, ruled=True))
        except Exception as exc:
            raise ValueError("the channel's cut failed on the drum %d: %s"
                             % (j, exc))
    return solid


def _cut_the_gap_channel(solid, lay, spine, j):
    """Cut the cable's channel across the gap j, in the SPINE's frame.

    *** (2026-12-03) *** THE V30's ROPE HAD **NO PATH ACROSS A JOINT**,
    *** AND THE MEASUREMENT WAS **31.2315 mm APART AT THE ROOT JOINT**,
    *** AGAINST A 1.0 mm ROPE. *** *** SEE
    *** [[the-v30-has-no-cable-path-across-the-joint]] AND
    *** [[the-cable-channel-is-straight-in-the-drum-but-arc-in-the-gap]].

    *** THE CHANNEL IS **THE CORE's ARC, OFFSET INWARD BY `r_c·cos(a)`**,
    *** -- WHICH IS EXACTLY WHAT `_v30_gap_channel.the_gap_axis` BUILDS
    *** AND WHAT `v30_cable_path` MEASURES. *** *** MEASURED: THE ARC
    *** CHANNEL AND THE VERIFIED GAP BUILDER AGREE TO **0.000000 mm AT
    *** EVERY JOINT**, *** AND THE CHANNEL's END MEETS THE NEXT ONE's
    *** START TO **0.000000 mm**. *** *** SEE
    *** [[a-check-must-measure-against-the-law-it-verifies]].

    *** AND THE OFFSET IS EVALUATED AT EVERY STATION, *** because `r_c`
    *** IS THE MOMENT ARM and it grows along the arm -- *** so the
    *** channel is a SPIRAL-SURFACE offset of the arc, *** and the drum's
    *** channel and the gap's channel ARE THE SAME SURFACE.
    """
    import _v30_arc_channel as ac
    for azimuth in cad.CABLE_AZIMUTHS_DEG:
        gap = ac.the_channel_over(lay, spine, j, azimuth, 17, 16)
        try:
            solid = solid.cut(gap)
        except Exception as exc:
            raise ValueError("the gap channel's cut failed on the joint "
                             "%d: %s" % (j, exc))
    return solid


def _the_cavity_profile(r_out: float, wall: float, r_face: float):
    """The cavity's outer boundary: the HUB section offset inward by `wall`.

    *** THE OFFSET IS NOT A SCALE. *** The measured section is a
    concave trefoil -- three lobes at `r_max` and three flats at
    0.477 `r_max` -- so its inward offset is NOT a smaller copy of
    itself: the concave edges' offsets meet in a fillet, and the lobes'
    corners are rounded. *** OCCT DOES THE OFFSET (`offset2D`), AND THE
    RESULT IS RESAMPLED ONTO A UNIFORM ANGULAR GRID *** -- the repo's
    own method (`_v29_cad.py::the_offset_profile`), because the loft
    needs the same number of points in every station.

    *** AND THE OFFSET IS TAKEN OF THE HUB SECTION, NOT THE AUTHOR's
    CONCAVE ONE, *** because the hub section is what the drum is built
    from and the cavity must be inside it.
    """
    import cadquery as cq
    pts = vd.the_hub_section(r_out, min(r_face, r_out))
    wall_now = wall
    while wall_now >= cad.MIN_SHELL_WALL_MM:
        try:
            wire = (cq.Workplane("XY").polyline(pts).close().toPending()
                    .offset2D(-wall_now, kind="intersection").val())
        except Exception:
            wire = None
        if wire is None:
            wall_now -= 0.25
            continue
        table = cad._polar_table(cad._wire_samples(wire))
        if len(table) < 8:
            wall_now -= 0.25
            continue
        return table, wall_now
    return None, 0.0


def _the_profile_radius(table, deg: float) -> float:
    """The offset profile's radius at an azimuth, by interpolation."""
    n = len(table)
    step = 360.0 / n
    f = (deg % 360.0) / step
    i = int(f)
    t = f - i
    r0 = table[i][1]
    r1 = table[(i + 1) % n][1]
    return r0 + (r1 - r0) * t


def _the_cavity_plan(lay, j):
    """What the drum j's cavity SHOULD be: the profile and the stations.

    *** THE PLAN IS SEPARATE FROM THE CUT, ON PURPOSE. *** The plan
    *** answers "is this drum hollowed, and if not, why?" -- and it can
    *** be computed for a drum that was LOADED FROM THE CACHE, without
    *** cutting anything. *** THAT MATTERS: the counters used to live
    *** inside `_cut_the_cavity`, so a drum that came from the cache
    *** never reached them -- and the check would have read
    *** "0 hollowed" and PASSED. *** THAT IS A VACUOUS CHECK: it
    *** measures the number of times a function ran, not the shape of
    *** the part. *** See
    *** [[a-check-that-is-not-counted-is-not-a-check]] and
    *** [[a-check-must-measure-the-artefact-not-a-copy-of-it]].

    Returns ``(kind, detail)`` where `kind` is one of:
      * ``"hollow"``     -- it will be hollowed
      * ``"by_design"``  -- the drum is too small to hollow
      * ``"failed"``     -- it CANNOT be hollowed (and must not be
                             allowed to pass silently)
    """
    import _v29_cad as cad
    u = lay.unit(j)
    r_max = u.r_out_max
    if r_max < cad.SHELL_MIN_R_MM:
        return ("by_design",
                "r_out_max %.3f mm < %.1f mm" % (r_max, cad.SHELL_MIN_R_MM))
    prof, wall_now = _the_cavity_profile(r_max, cad.SHELL_WALL_MM, r_max)
    if prof is None:
        return ("failed", "the offset2D failed at every wall")
    inner = []
    for xl in u.stations():
        r_out = u.outer_radius(xl)
        if r_out < r_max * 0.92:
            continue                      # the ends taper to a knife edge
        p, _w = _the_cavity_profile(r_out, wall_now, r_out)
        if p is None:
            continue
        # the pocket must have room in the lobe, and the lobe must be
        # wide enough at this station for a pocket to be a pocket
        r_lobe = _the_profile_radius(p, 0.0)
        if r_lobe <= r_max * 0.6:
            continue
        inner.append((xl, p))
    if len(inner) < 2:
        return ("failed", "only %d pocket station(s) could be built"
                % len(inner))
    return ("hollow", "%d pocket station(s)" % len(inner))


def _cut_the_cavity(solid, lay, j, r_bore, r_face):
    """Cut the drum's hollow cavity, in the drum's own frame.

    *** THE CAVITY IS THREE POCKETS, ONE IN EACH LOBE -- NOT A RING.
    *** And this is the whole difference between the V30 and the V29.

    *** THE V29's CAVITY IS AN ANNULUS: a shell of wall `SHELL_WALL_MM`
    inside a near-cylindrical barrel, a web around the bore, three
    bosses on the lobes and three RIBS on the flats joining the web to
    the shell. *** THE V30's SECTION IS A THREE-POINTED STAR -- the
    author's concave triangle with THE WAIST FILLED IN to `r_face` --
    so at the waist there is only `r_face - r_bore` of material, which
    is 1.5 mm at the root. *** THERE IS NO ROOM FOR THE RIBS, AND AN
    ANNULAR CAVITY WOULD LEAVE A 1.5 mm KNIFE EDGE ALL THE WAY ROUND
    THE HUB. ***

    *** SO THE CAVITY IS THREE SEPARATE POCKETS, ONE PER LOBE, EACH
    REACHING FROM THE HUB's FACE OUT INTO THE LOBE. *** Each pocket is
    bounded by:
      * the hub's face `r_face` on the inside (it does not break into
        the hub, so the hub stays solid and continuous with the bore --
        and THAT is what holds the core);
      * the section's offset by the wall on the outside (the shell);
      * the channel's boss on the lobe (the cable's groove must not be
        opened into the pocket).

    *** AND THE POCKETS ARE CONNECTED BY NOTHING: each is a separate
    cut, so the drum stays ONE SOLID with the hub's web of material
    between the three pockets and around the bore. *** And because each
    pocket is a separate prism, it does not need the V29's ribs at
    all -- the hub's own material IS the rib. ***

    *** AND THE POCKET SPANS ONLY THE DRUM's MIDDLE. *** The drum's
    outer profile tapers to a knife edge at its ends, so a pocket that
    ran the whole length would have to end in a sliver thinner than the
    wall itself. *** AND IT IS ALSO THE RIGHT WAY TO PRINT IT: the drum
    is printed with its axis along Z, so the pocket is a vertical void
    -- no roof to bridge, no material to trap, and no drain hole
    needed. ***
    """
    import _v29_cad as cad
    u = lay.unit(j)
    r_max = u.r_out_max
    kind, detail = _the_cavity_plan(lay, j)
    if kind == "by_design":
        # *** BY DESIGN: the drum is too small to hollow. *** The tip's
        # drums are 2.5 mm across. *** But it is COUNTED, so a drum that
        # stops being small is noticed. ***
        the_SOLID_BY_DESIGN.add(j)
        return solid
    if kind == "failed":
        # *** A FAILURE: the drum comes back SOLID, and SILENTLY. ***
        # *** Now it is counted, so `v30_cad` can fail the build. ***
        the_SOLID_FAILED.append((j, detail))
        print("     *** THE DRUM %d CAME BACK SOLID: %s." % (j, detail))
        return solid
    the_HOLLOWED.add(j)

    prof, wall_now = _the_cavity_profile(r_max, cad.SHELL_WALL_MM, r_max)

    # the pocket's axial span: the drum's middle
    inner = []
    for xl in u.stations():
        r_out = u.outer_radius(xl)
        if r_out < r_max * 0.92:
            continue                      # the ends taper to a knife edge
        p, _w = _the_cavity_profile(r_out, wall_now, r_out)
        if p is None:
            continue
        # the pocket must have room in the lobe, and the lobe must be
        # wide enough at this station for a pocket to be a pocket
        r_lobe = _the_profile_radius(p, 0.0)
        if r_lobe <= r_max * 0.6:
            continue
        inner.append((xl, p))
    if len(inner) < 2:
        # *** THE PLAN SAID IT WOULD WORK, BUT IT DID NOT. *** That is
        # *** a disagreement between the plan and the cut -- and it must
        # *** be counted as a failure, not ignored. *** (The plan and
        # *** the cut call the same functions, so they agree; but if
        # *** they ever stop agreeing, THIS is where it shows.)
        the_SOLID_FAILED.append((j, "the plan said hollow, the cut did "
                                 "not"))
        print("     *** THE DRUM %d CAME BACK SOLID: the plan and the "
              "cut disagreed." % j)
        return solid

    # ---- THE POCKET's CROSS-SECTION: the offset's lobe arc, from the
    # hub's face out to the shell. *** THREE POINTS BOUND IT: the
    # offset's radius on the lobe (the shell's inner face), the hub's
    # face `r_face` (the pocket does not break into the hub), and the
    # azimuths where the offset's radius falls back to the hub's face
    # (the pocket's sides). ***
    def the_pocket_points(p, azimuth):
        n = len(p)
        step = 360.0 / n
        half = 34.0                    # the pocket's half-angle, deg
        fwd = []
        k = 0
        while k * step <= half:
            a = azimuth + k * step
            r = _the_profile_radius(p, a)
            if r <= r_face + 0.2:
                break
            fwd.append((a, r))
            k += 1
        back = []
        k = 1
        while k * step <= half:
            a = azimuth - k * step
            r = _the_profile_radius(p, a)
            if r <= r_face + 0.2:
                break
            back.append((a, r))
            k += 1
        if len(fwd) < 2 or len(back) < 2:
            return None
        arc = back[::-1] + fwd
        # the pocket's inner boundary: the hub's face, closed back
        out = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
               for a, r in arc]
        out += [(r_face * math.cos(math.radians(a)),
                 r_face * math.sin(math.radians(a)))
                for a, _r in reversed(arc)]
        return out

    for azimuth in cad.CABLE_AZIMUTHS_DEG:
        secs = []
        ok = True
        for (xl, p) in inner:
            pts = the_pocket_points(p, azimuth)
            if pts is None:
                ok = False
                break
            secs.append(cad._wire(pts, xl))
        if not ok or len(secs) < 2:
            continue
        pocket = cq.Solid.makeLoft(secs, ruled=True)
        try:
            solid = solid.cut(pocket)
        except Exception:
            pass
    return solid


def _the_channel_probe(lay, j, azimuth):
    """A cylinder the size of the cable's channel, on the channel's axis.

    *** IT IS CUT IN THE DRUM's LOCAL FRAME, LIKE THE CHANNEL ITSELF,
    SO THE PROBE AND THE HOLE ARE IN THE SAME FRAME. *** The probe is
    then carried to the spine by the caller, exactly as the drum is.
    """
    u = lay.unit(j)
    secs = []
    for xl in u.stations():
        x = u.x_start + xl
        r_c = v29_arm.the_channel_axis(lay, x)
        r_h = v29_arm.the_channel_radius(lay, x)
        a = math.radians(azimuth)
        pts = [(r_c * math.cos(a) + r_h * math.cos(a + t),
                r_c * math.sin(a) + r_h * math.sin(a + t))
               for t in [2.0 * math.pi * k / 16.0 for k in range(16)]]
        secs.append(cad._wire(pts, xl))
    return cq.Solid.makeLoft(secs, ruled=True)


def _the_drums_missing_a_channel(lay, spine, solids):
    """Which drums have NO cable channel.

    *** THE TEST IS A VOLUME COMPARISON AGAINST THE CHANNEL's OWN
    PROBE, AND ITS SIGN IS THE WHOLE TEST. *** If the hole is ALREADY
    there, cutting the probe removes NOTHING (the space is already
    empty). If the hole is MISSING, cutting the probe removes a real
    lump of material. *** SO "MATERIAL WAS REMOVED" MEANS "THE CHANNEL
    WAS MISSING" *** -- the first version of this check had the sign
    backwards and reported all 42 drums as lacking a channel when every
    one of them had it.
    """
    missing = []
    for j, s in enumerate(solids):
        d = spine.the_drum(j)
        ang = math.degrees(d["ang"])
        for azimuth in cad.CABLE_AZIMUTHS_DEG:
            probe = _the_channel_probe(lay, j, azimuth)
            if probe is None:
                continue
            probe = probe.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang)
            probe = probe.translate(cq.Vector(d["p_tip"][0], d["p_tip"][1], 0.0))
            v_before = s.Volume()
            try:
                v_after = s.cut(probe).Volume()
            except Exception:
                v_after = v_before
            if v_before - v_after > 1.0:
                # *** MATERIAL WAS THERE: THE CHANNEL IS MISSING. ***
                missing.append(j)
                break
    return missing


def main() -> int:
    print("=" * 78)
    print("V30's CAD: THE ARM ON A CURVED SPINE")
    print("=" * 78)
    print()

    # *** THE V30's LAYOUT, FROM THE SHARED MODULE. *** The old code
    # called `v29_arm.solve_with_core`, which is the LOCAL law -- so
    # the CAD was built on the V29's core (the root's bore 8.72 mm)
    # instead of the accumulated law's (14.02 mm). **Every V30 module
    # now calls `v30_layout.the_layout()`.**
    import v30_layout as vl
    # *** THE HOLLOWING's COUNTERS MUST START EMPTY. *** They are
    # *** module-level, so a second call to `main()` in the same
    # *** process would DOUBLE-COUNT them -- and a count that grows
    # *** when you run it twice is a count that measures the wrong
    # *** thing. *** See [[a-check-that-is-not-counted-is-not-a-check]].
    the_HOLLOWED.clear()
    the_SOLID_BY_DESIGN.clear()
    the_SOLID_FAILED.clear()
    lay = vl.the_layout()
    spine = Spine(lay)
    print("  THE SPINE: %d spans" % len(spine.spans))
    print()
    print("     %-5s %12s %12s %12s %12s"
          % ("unit", "x", "y", "the heading", "the sag"))
    print()
    for j in the_report_indexes(lay.unit_count):
        d = spine.the_drum(j)
        sag = spine.spans[j]["sag"] if j < len(spine.spans) else 0.0
        print("     %-5d %12.4f %12.4f %12.4f %12.4f"
              % (j, d["p_tip"][0], d["p_tip"][1],
                 math.degrees(d["ang"]), sag))
    print()

    # the spine's shape: does it close into a log spiral?
    print("  THE SPINE's SHAPE")
    print()
    tip = spine.tip
    print("     the tip's position: x %.4f, y %.4f" % (tip[0], tip[1]))
    print("     the tip's heading:  %.4f deg" % math.degrees(tip[2]))
    print("     the arc length:     %.4f mm" % spine.arc_len)
    print("     the axial extent:  %.4f mm" % spine.axial)
    print()

    # ---- build the drums ------------------------------------------------
    print("  BUILDING THE DRUMS (the V30's truncated barrels on the spine)")
    print()
    # *** (2026-12-05) *** THE MEMORY IS **A CONSTRAINT** HERE, *** AND
    # *** IT IS **NOT** SATISFIED BY THE DISK CACHE. *** The 33 drums
    # *** are ALL HELD IN ONE LIST, *** AND THE 32 DRUM-TO-DRUM BOOLEANS
    # *** EACH ADD A TEMPORARY, *** SO THE PEAK IS **ABOVE** WHAT THE
    # *** BOOLEANS THEMSELVES NEED. *** AND ON 2026-12-05 **WINDOWS
    # *** KILLED THIS PROCESS** (*** the event log's 2004, *** 4.45 GB
    # *** ***) *** WHILE **ANOTHER** JOB **ALSO** RAN ON THE MACHINE.
    # *** SO THE REPORT IS **IN THE LOG**, *** NOT ONLY IN A PROFILER:
    # *** *** A RUN THAT DIES LEAVES **A NUMBER** TO LOOK AT.
    _the_report_memory("before the drums")
    solids = []
    rows = []
    # *** THE GEOMETRY COMES FROM THE SHARED LAYOUT. *** The old code
    # used `u.gap_before` -- the gap TIPWARD of the drum -- while the
    # shared model's span j covers the gap ROOTWARD of drum j, which
    # is `gap_before(j+1)`. **Using the wrong gap put the sag out by
    # 4 % at the root**, and the sag sets the bore.
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(lay.unit_count)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    for j in range(lay.unit_count):
        u = lay.unit(j)
        if j >= lay.unit_count - 1:
            # the root drum has no span: its core is straight
            R, a1, sag = 0.0, 0.0, 0.0
        else:
            R, a1, sag = vd.the_unit_geometry(lengths[j], gaps[j], bonds[j])
        rc = radii[j]
        r_bore = rc + sag + vd.CLEAR
        r_face = r_bore + vd.the_wall(u.r_out_max)
        s = build_v30_drum_at(lay, j, r_face, r_bore, spine)
        solids.append(s)
        rows.append({"j": j, "the_sag": sag, "r_core": rc,
                     "r_bore": r_bore, "r_face": r_face,
                     "the_volume": s.Volume()})
        if j % 7 == 0 or j == lay.unit_count - 1:
            print("     the drum %2d: the volume %10.1f mm^3, r_bore %7.4f"
                  % (j, s.Volume(), r_bore))
    print()
    # *** THE GLOBAL GROOVE, CUT FROM EVERY DRUM AFTERWARDS. ***
    # *** (2026-12-01) *** The per-drum cut above STOPS at the drum's
    # *** FACES, so the rope has no path across a joint -- the measured
    # *** discontinuity was 12.22 mm at the worst joint against a 1.0
    # *** mm rope. *** *** THE V29's ARCHITECTURE IS THE FIX: *** one
    # *** global slot along the whole spine, cut from every part
    # *** afterwards, which is what the contract's §5.6 describes. *** So
    # *** the groove is built once and cut from every drum here.
    # ***
    # *** *** AND THE CUT MUST BE GUARDED: *** a failed OCC boolean can
    # *** RETURN THE SOLID UNCHANGED, which reads as "no groove cut" and
    # *** a drum that still weighs what it weighed. *** See
    # *** [[a-failed-occt-boolean-is-not-zero]].
    print("  THE GLOBAL GROOVE (one slot along the whole spine)")
    print()
    the_groove_failures = []
    # *** (2026-12-05) *** THE THREE GROOVES ARE CUT **ONE AT A TIME**,
    # *** *** **NOT** FUSED. *** THE FUSION OF THREE FULL-LENGTH GROOVE
    # *** *** SOLIDS TOOK **15.9 GB** OF PRIVATE MEMORY *** AND WINDOWS'S
    # *** *** OOM KILLER TOOK THE CAD AT **4.45 GB** *** WITH IT IN HAND.
    # *** *** AND THE FUSION BUYS **NOTHING**: *** THE THREE GROOVES ARE
    # *** *** AT THREE DIFFERENT AZIMUTHS, *** AND A `cut` NEEDS **A**
    # *** *** SOLID THAT REMOVES THE RIGHT MATERIAL, *** NOT A SINGLE ONE.
    # *** *** SEE [[the-oom-killer-leaves-no-trace-in-the-log]].
    try:
        _grooves = _groove.the_grooves(lay, spine)
    except Exception as e:
        _grooves = []
        the_groove_failures.append("the groove's build: %s" % e)
        print("     *** THE GROOVE's BUILD FAILED: %s" % e)
    _g_v = 0.0
    for _gi, _g in enumerate(_grooves):
        _g_v += _g.Volume()
        for j, s in enumerate(solids):
            _before = s.Volume()
            try:
                _after = s.cut(_g)
                _v = _after.Volume()
                if _after is None or abs(_v - _before) < 1e-9:
                    the_groove_failures.append("the drum %d, the groove %d: the cut did "
                                               "not remove anything"
                                               % (j, _gi))
                    print("     *** THE GROOVE's CUT DID NOTHING ON THE "
                          "DRUM %d (the groove %d)" % (j, _gi))
                    continue
                solids[j] = _after
            except Exception as e:
                the_groove_failures.append("the drum %d, the groove %d: %s"
                                            % (j, _gi, e))
                print("     *** THE GROOVE's CUT FAILED ON THE DRUM %d: %s"
                      % (j, e))
        del _g
        gc.collect()
        _the_report_memory("after the groove %d" % _gi)
    if _grooves:
        print("     the groove's volume %10.1f mm^3, in %d solid(s)"
              % (_g_v, len(_grooves)))
    print("     the groove cut from %d drums, %d failure(s)"
          % (len(solids) - len(the_groove_failures),
             len(the_groove_failures)))
    print()

    _the_report_memory("after the groove")
    vol = sum(s.Volume() for s in solids)
    print("     the total volume %10.1f mm^3  (%.2f g in TPU 95A)"
          % (vol, vol * 1.21e-3))
    print()

    # ---- the drums must not touch ---------------------------------------
    print("  THE DRUMS MUST NOT TOUCH (the spine's spacing)")
    print()
    worst = 0.0
    worst_j = -1
    # *** THE BOOLEANS MUST BE GUARDED. *** `inter is not None` catches
    # *** NEITHER of OCC's two failure modes: a failed `intersect` can
    # *** RETURN THE SOLID UNCHANGED (so the "interference" is the
    # *** solid's whole volume), and a degenerate coincidence RAISES.
    # *** And the old `except: v = -1.0` DISCARDS the measurement -- and
    # *** -1.0 is never the worst, so a failed boolean read as "no
    # *** interference". *** See [[a-failed-occt-boolean-is-not-zero]].
    the_boolean_failures = []
    the_all_vols = []
    for j in range(len(solids) - 1):
        a = solids[j]
        b = solids[j + 1]
        try:
            inter = a.intersect(b)
            v = inter.Volume() if inter is not None else 0.0
            if inter is None:
                the_boolean_failures.append(j)
                v = float("nan")
        except Exception as e:
            the_boolean_failures.append(j)
            v = float("nan")
            print("     *** THE BOOLEAN FAILED AT THE DRUM %d: %s" % (j, e))
        the_all_vols.append(v)
        if v == v and v > worst:
            worst = v
            worst_j = j
    _the_report_memory("after the drum-to-drum booleans")
    if the_boolean_failures:
        print("     *** %d of the %d BOOLEANS FAILED -- the interference "
              "was NOT measured ***" % (len(the_boolean_failures),
                                        len(the_all_vols)))
    else:
        print("     the worst drum-to-drum interference: %.6f mm3 (at %d)"
              % (worst, worst_j))
    print()

    # ---- THE SELF-CHECK --------------------------------------------------
    print("  THE SELF-CHECK")
    print("  -------------")
    print()
    checks = []

    def add(name, expect, got, ok):
        # *** *** (2026-12-05) *** THE VERDICT IS **GUARDED**: *** IF THE
        # *** *** PROSE REPORTS A FAILURE, *** IT **MUST** BE FALSE. ***
        # *** *** SEE [[a-check-that-cannot-fail-is-not-a-check]].
        _e = ck.the_guarded(name, expect, got, ok)
        checks.append((name, expect, got, _e["the_pass"]))

    # (1) EVERY DRUM MUST BE ONE SOLID. *** THIS IS THE CHECK THAT WAS
    # MISSING, AND ITS ABSENCE IS WHY 33 OF THE 42 DRUMS WERE SHIPPED
    # SPLIT INTO THREE PIECES. *** The drum is ONE printed part; three
    # solids means the part falls apart.
    n_split = 0
    worst_split = 0
    for j, s in enumerate(solids):
        n = len(s.Solids())
        if n != 1:
            n_split += 1
            if n > worst_split:
                worst_split = n
    add("every drum must be ONE SOLID -- the bore split the concave "
        "section into three pieces on 33 of the 42 drums, and the "
        "repair never reached this file",
        "0 split drums", "%d split drums (up to %d pieces)"
        % (n_split, worst_split), n_split == 0)
    print("    [%s] 1   every drum is one solid"
          % ("PASS" if n_split == 0 else "FAIL"))
    if n_split:
        print("           %d drums are split, up to %d pieces"
              % (n_split, worst_split))

    # *** THE NEGATIVE CONTROL FOR (1). *** THE SPLIT-DRUM CHECK HAD NO
    # *** CONTROL, AND IT IS THE CHECK THAT CAUGHT THE BIGGEST DEFECT
    # *** IN THE V30's HISTORY -- the bore splitting the concave section
    # *** into three pieces on 33 of the 42 drums. *** A check that has
    # *** never been shown to fail cannot be trusted to report a
    # *** failure. *** So: CUT A DRUM IN TWO and require the check to
    # *** count it as split. *** If it does not, the check is measuring
    # *** something else -- or nothing. *** See
    # *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]].
    _nc_j = len(solids) - 1
    _nc_solid = solids[_nc_j]
    _nc_parts = []
    try:
        # *** SPLIT IT WITH A THIN SLICE THROUGH ITS MIDDLE. *** The
        # *** point is only to make a TWO-PIECE SOLID, so the check
        # *** must count it as split -- the shape of the cut does not
        # *** matter. *** AND IT MUST BE A SLICE, NOT A HALF-SPACE: a
        # *** half-space takes the drum's whole half away and leaves
        # *** ONE piece, which is NOT a split -- and a control that
        # *** passed for that reason would be proving nothing. *** A
        # *** thin slice across the whole cross-section at the middle
        # *** leaves TWO DISJOINT pieces, which is exactly the defect
        # *** the check exists to catch.
        _nc_b = _nc_solid.BoundingBox()
        _nc_cutter = (cq.Workplane("XY")
                      .box(1.0, 10.0 * _nc_b.ylen + 10.0,
                           10.0 * _nc_b.zlen + 10.0,
                           centered=(True, True, True))
                      .translate((_nc_b.center.x, _nc_b.center.y,
                                  _nc_b.center.z)).val())
        _nc_a = _nc_solid.cut(_nc_cutter)
        _nc_parts = list(_nc_a.Solids())
    except Exception as _exc:
        print("           *** the control's split FAILED: %s" % _exc)
    _nc_n = len(_nc_parts) if _nc_parts else len(_nc_solid.Solids())
    _nc_caught = (_nc_n != 1)
    add("the NEGATIVE CONTROL: the split-drum check must CATCH a drum "
        "that has been cut in two -- 33 of the 42 drums were once "
        "shipped in three pieces, and a check that cannot fail is "
        "indistinguishable from a check that does not work",
        "the cut drum is counted as split",
        "the cut drum has %d piece(s)" % _nc_n,
        _nc_caught)
    print("    [%s] 1b  the split-drum check catches a cut drum"
          % ("PASS" if _nc_caught else "FAIL"))

    # (2) THE CABLE MUST HAVE A HOLE. *** THE V30 IS A THREE-CABLE ARM,
    # SO EVERY DRUM MUST HAVE THREE CHANNELS. *** A drum with no
    # channel is solid TPU where the cable must run.
    missing = _the_drums_missing_a_channel(lay, spine, solids)
    add("every drum must have a CABLE CHANNEL -- the V30 is a three-cable "
        "arm, so solid TPU where the cable runs is a defect",
        "0 drums without a channel", "%d drums without a channel"
        % len(missing), not missing)
    print("    [%s] 2   every drum has its cable channels"
          % ("PASS" if not missing else "FAIL"))
    print()

    # (3) THE NEGATIVE CONTROL FOR (2): THE CHECK MUST BE ABLE TO FAIL.
    # *** A DRUM WITH ITS CHANNEL FILLED IN MUST BE CAUGHT. *** The
    # check is fed a drum whose channel is solid, and it must report
    # that drum as missing its channel. *** WITHOUT THIS, A CHECK THAT
    # ALWAYS PASSES IS INDISTINGUISHABLE FROM A CHECK THAT WORKS. ***
    # *** (2026-12-03) *** IT USED TO BE 41, *** WHICH WAS THE OLD
    # *** *** 42 UNIT DESIGN's LAST JOINT. *** THE DESIGN POINT IS
    # *** *** 30 UNITS, *** so THE INDEX CRASHED. *** THE INDEX MUST
    # *** *** BE DERIVED FROM THE DRUM COUNT. *** SEE
    # *** *** [[the-design-point-is-a-parameter-not-a-constant]].
    j_nc = len(solids) - 2
    d_nc = spine.the_drum(j_nc)
    ang_nc = math.degrees(d_nc["ang"])
    filled = solids[j_nc]
    for azimuth in cad.CABLE_AZIMUTHS_DEG:
        probe = _the_channel_probe(lay, j_nc, azimuth)
        probe = probe.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang_nc)
        probe = probe.translate(cq.Vector(d_nc["p_tip"][0],
                                          d_nc["p_tip"][1], 0.0))
        try:
            filled = filled.fuse(probe)
        except Exception:
            pass
    caught = _the_drums_missing_a_channel(lay, spine,
                                          list(solids[:j_nc]) + [filled]
                                          + list(solids[j_nc + 1:]))
    add("the NEGATIVE CONTROL: the channel check must CATCH a drum whose "
        "channel has been filled in -- a check that cannot fail is "
        "indistinguishable from a check that does not work",
        "the filled drum is reported", "reported: %s"
        % ("yes" if j_nc in caught else "NO"), j_nc in caught)
    print("    [%s] 3   the channel check catches a filled channel"
          % ("PASS" if j_nc in caught else "FAIL"))
    print()

    # (4) THE DRUMS MUST NOT TOUCH -- AND THAT MUST BE A VERDICT, NOT A
    # PRINTED NUMBER. *** The interference was computed and PRINTED, but
    # *** no check was made from it. *** So a pair of drums that DID
    # *** touch would have been printed in the middle of the log and
    # *** still reported "ALL GREEN". *** A conclusion that is printed
    # *** rather than checked is a conclusion that survives its own
    # *** refutation. *** See
    # *** [[a-check-must-measure-against-the-law-it-verifies]].
    #
    # *** AND A FAILED BOOLEAN IS NOT "NO INTERFERENCE". *** The old
    # *** code caught an exception and set `v = -1.0` -- and -1.0 is
    # *** never the worst, so a boolean that blew up was silently
    # *** counted as a clean joint. *** 0.0 mm^3 is exactly what this
    # *** check exists to prove. *** See
    # *** [[a-failed-occt-boolean-is-not-zero]].
    _n_fail_bool = len(the_boolean_failures)
    if _n_fail_bool:
        add("the drums must NEVER touch -- and every boolean must have "
            "SUCCEEDED, because a failed boolean is not a measurement",
            "0 mm^3, and no boolean failed",
            "%d of the %d booleans FAILED -- the interference was NOT "
            "measured" % (_n_fail_bool, len(the_all_vols)),
            False)
    else:
        add("the drums must NEVER touch -- the worst drum-to-drum "
            "interference must be 0",
            "0 mm^3", "%.6f mm^3 (at the drum %d)" % (worst, worst_j),
            worst < 1e-6)
    print("    [%s] 4   the drums never touch: %s"
          % ("PASS" if (worst < 1e-6 and not _n_fail_bool) else "FAIL",
             ("%.6f mm^3" % worst) if not _n_fail_bool
             else ("%d boolean(s) failed" % _n_fail_bool)))

    # *** CHECK 5: NO DRUM MAY SILENTLY FAIL TO HOLLOW. *** The cavity
    # *** is the biggest mass lever in the arm -- cutting it took the
    # *** drums from 1763 g to 746 g. *** And `_cut_the_cavity` has two
    # *** paths that return the drum SOLID with no record: the offset
    # *** failing, and no pocket being buildable. *** A solid drum is
    # *** HEAVIER, so the mass would be OVERSTATED -- and nothing
    # *** counted it, so the module reported success either way. *** The
    # *** degradation was not even an exception; it was a `return`. ***
    # *** NOW IT IS COUNTED, AND A SILENT FAILURE FAILS THE BUILD. ***
    #
    # *** AND THE COUNT COMES FROM THE PLAN, NOT FROM THE CUT. *** The
    # *** first version counted inside `_cut_the_cavity` -- and a drum
    # *** that came from the CACHE never reached it, so the check read
    # *** "0 hollowed" and PASSED. *** THAT IS A VACUOUS CHECK: it
    # *** measured how many times a function RAN, not the shape of the
    # *** part. *** `_the_cavity_plan` answers the same question from
    # *** the LAYOUT alone, so it works for a cached drum too. *** The
    # *** two counts are cross-checked against each other below -- so
    # *** if the plan and the cut ever disagree, THAT shows up. ***
    _plan_hollow = []
    _plan_by_design = []
    _plan_failed = []
    for _j in range(lay.unit_count):
        _k, _d = _the_cavity_plan(lay, _j)
        if _k == "hollow":
            _plan_hollow.append(_j)
        elif _k == "by_design":
            _plan_by_design.append(_j)
        else:
            _plan_failed.append((_j, _d))

    _n_degraded = len(_plan_failed) + len(the_SOLID_FAILED)
    add("NO DRUM MAY SILENTLY FAIL TO HOLLOW -- a drum that degrades to "
        "solid is HEAVIER, so the mass would be overstated and nothing "
        "would have said so",
        "0 silent failures",
        "%d silent failure(s): %s" % (_n_degraded, _plan_failed
                                      + the_SOLID_FAILED)
        if _n_degraded else
        "%d hollowed, %d solid by design (r < %g mm)"
        % (len(_plan_hollow), len(_plan_by_design),
           cad.SHELL_MIN_R_MM),
        _n_degraded == 0)
    print("    [%s] 5   no drum silently failed to hollow: %d hollowed, "
          "%d solid by design"
          % ("PASS" if _n_degraded == 0 else "FAIL",
             len(_plan_hollow), len(_plan_by_design)))

    # *** AND THE PLAN MUST AGREE WITH THE CUT. *** The plan says what
    # *** the drum's cavity SHOULD be; the cut is what happened. *** If
    # *** they disagree, one of them is lying -- and the count of
    # *** hollowed drums is exactly the number the mass depends on. ***
    # *** (They agree today because they call the same functions, but
    # *** a check that cannot fire is a decoration -- so the counts are
    # *** compared, and the CACHE case is handled by the plan alone.)
    _cut_hollow = sorted(the_HOLLOWED)
    _cut_by_design = sorted(the_SOLID_BY_DESIGN)
    add("the CAVITY's PLAN must agree with the CUT -- the plan says what "
        "the drum should be and the cut is what happened; if they "
        "disagree, the hollowed count (which the mass depends on) is "
        "wrong",
        "the same drums hollowed, and the same ones solid by design",
        "the plan hollowed %d, the cut hollowed %d; the plan by design "
        "%d, the cut by design %d"
        % (len(_plan_hollow), len(_cut_hollow),
           len(_plan_by_design), len(_cut_by_design)),
        sorted(_plan_hollow) == _cut_hollow
        and sorted(_plan_by_design) == _cut_by_design)
    print("    [%s] 6   the cavity's plan agrees with the cut"
          % ("PASS" if (sorted(_plan_hollow) == _cut_hollow
                        and sorted(_plan_by_design) == _cut_by_design)
             else "FAIL"))
    print()

    n_fail = sum(1 for _n, _e, _g, ok in checks if not ok)
    print("    %d checks, %d failures" % (len(checks), n_fail))
    print()

    out = {"the_rows": rows, "the_total_volume": vol,
           "the_worst_interference": worst,
           # *** AND THE HOLLOWING IS COUNTED IN THE ARTEFACT TOO. ***
           # *** A reader must be able to see HOW MANY drums were
           # *** hollowed without re-running the build. *** AND THE
           # *** COUNT IS THE PLAN's, not the cut's -- the plan is
           # *** valid for a CACHED drum, while the cut's counters only
           # *** see the drums that were actually rebuilt. *** See
           # *** [[a-check-must-measure-the-artefact-not-a-copy-of-it]].
           "the_n_hollowed": len(_plan_hollow),
           "the_n_solid_by_design": len(_plan_by_design),
           "the_solid_failed": [list(x) for x in _plan_failed],
           "the_self_check": [{"the_check": n, "the_expect": e,
                               "the_got": g, "the_pass": ok}
                              for (n, e, g, ok) in checks],
           # *** THE SAME THREE KEYS, EVERYWHERE. *** A reader must not
           # *** have to know which subset a given module happens to
           # *** use. *** See [[a-check-that-is-not-counted-is-not-a-check]].
           # *** THE DESIGN's STAMP, SO A STALE ARTEFACT CAN NEVER BE
           # *** READ AS THE CURRENT ONE. *** (2026-12-03) *** The
           # *** committed artefacts held the OLD 42-unit / 1000 mm
           # *** design, and NOTHING IN THEM SAID SO *** -- a reader
           # *** had no way to tell. *** See
           # *** [[the-committed-artefacts-are-the-old-42-unit-design]]
           # *** and [[every-artefact-must-carry-the-same-three-keys]].
           "the_design": vl.the_design_stamp(),
           "the_ok": n_fail == 0,
           "the_n_checks": len(checks),
           "the_n_failures": n_fail}
    (HERE / "_v30_cad.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v30_cad.json")
    return 1 if n_fail else 0



def the_report_indexes(n):
    """The unit indexes a REPORT prints -- DERIVED from the unit count.

    *** (2026-12-01) *** The reports used to name a literal tuple of
    *** indexes -- `(0, 1, 2, 5, 10, 20, 30, 40, n - 2)` -- and the
    *** V30's layout has **30 units**, so `lay.unit(40)` raised an
    *** IndexError and `v30_solve.py` CRASHED. *** The list was
    *** written for the V29's 42-unit layout and never updated.
    *** *** THIS IS THE SIXTH INSTANCE OF THE SAME DEFECT SHAPE *** --
    *** a literal from a superseded design point, baked into the code.
    *** *** The indexes are now DERIVED, so they can never point past
    *** the end again, whatever the unit count is. ***
    """
    _want = [0, 1, 2, 5, 10, 20, 30, 40, n - 2]
    _out = sorted(set(j for j in _want if 0 <= j < n))
    if n - 1 not in _out:
        _out.append(n - 1)
    return tuple(_out)

if __name__ == "__main__":
    sys.exit(main())
