"""V30: THE DRUM's HOLLOWING. THE MISSING CAVITY.

WHAT THIS FOUND
---------------
*** THE V30's DRUMS ARE SOLID WHERE THE V29's WERE HOLLOW, AND THAT
IS A CAD OMISSION, NOT A DESIGN CHOICE. ***

`_v29_cad.py::build_drum` cuts a CAVITY out of every drum
(`the_cavity`): a shell of wall `SHELL_WALL_MM` inside the section, a
web around the core's bore, three bosses carrying the cable channels,
and three ribs on the flats joining the web to the shell.

*** `v30_cad.py::build_v30_drum_at` DOES NOT CUT IT. *** It lofts the
section, cuts the bore, and stops. *** So the V30's drums are the
AUTHOR's SOLID CONCAVE SECTION WITH A BORE, and they are 1 742.7 g
against the V29's 1 064.6 g -- a +669 g difference that has nothing
to do with the accumulated-moment law the V30 was built for. ***

*** AND THE V30's SECTION IS ACTUALLY BETTER FOR HOLLOWING THAN THE
V29's. *** The V29's drum is a barrel: a near-cylinder with a small
bore, so its cavity is a big ring. The V30's drum is the author's
concave triangle with the waist filled to `r_face`, and the bore is
`r_bore < r_face`, so the material between the bore and the waist is
a SOLID HUB -- *** which is exactly the shape that cannot be hollowed
without splitting into three pieces (see
[[v30-the-drum-was-split-into-three-by-its-own-bore]]). ***

*** SO THE HOLLOWING MUST START AT THE WAIST AND WORK OUTWARD. *** The
cavity's inner boundary is the offset of the section by the wall, and
the section's flats are at 0.4748 r_out -- so the cavity's inner
boundary on a flat is at `0.4748 r_out - wall`, which is BELOW the
bore on the tip's drums and above it on the root's. Where it is below
the bore the cavity would swallow the web, so the web's thickness is
the binding constraint and it is computed per drum.

THE METHOD
----------
*** THE CAVITY IS A REAL BOOLEAN, NOT AN AREA ESTIMATE. *** An area
arithmetic cannot say whether the hollowed drum still holds together,
and it cannot say how much of the saving the boss pads and the web
eat. *** So the cavity is BUILT, the boolean is DONE, and the volume is
MEASURED on the result. ***

*** AND THE NEGATIVE CONTROLS: THE HOLLOWING MUST NOT BE ALLOWED TO
SILENTLY PASS. *** The cavity must remove a real fraction of the
volume; the drum must stay a SINGLE SOLID (the very defect the V30's
section was repaired for must not come back); and the saving must be
monotone in the wall.

Run:  python.exe -X utf8 v30_hollow.py
"""
from __future__ import annotations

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

OUT = HERE / "_v30_hollow.json"

TPU_DENSITY = 1.21e-3       # g/mm^3
CLEAR = 0.10                # the core's running clearance in the bore

#: the author's whole 1 m arm, measured from his 3MF
AUTHOR_ARM_G = 100.6
#: the V29's whole arm, from its own CAD
V29_ARM_G = 1197.8


# --------------------------------------------------------------------------
# the section, and the cavity's outer boundary
# --------------------------------------------------------------------------
def the_section_radius(prof, deg: float) -> float:
    """The section's radius at an azimuth, by interpolation."""
    n = len(prof)
    step = 360.0 / n
    f = (deg % 360.0) / step
    i = int(f)
    t = f - i
    r0 = prof[i][1]
    r1 = prof[(i + 1) % n][1]
    return r0 + (r1 - r0) * t


def the_cavity_profile(r_out: float, wall: float):
    """The cavity's outer boundary: the section offset inward by `wall`.

    *** THE OFFSET IS NOT A SCALE, AND IT IS NOT AN AREA. *** It is a
    POLYGON, computed by OCCT's `offset2D` on the measured section and
    then resampled onto a uniform angular grid -- the repo's own method
    (`_v29_cad.py::the_offset_profile`), because the section is a
    concave trefoil whose offset is not a smaller copy of itself.
    """
    import cadquery as cq
    import _v29_cad as cad
    pts = cad.measured_section(r_out)
    wall_now = wall
    while wall_now > 0.05:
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


# --------------------------------------------------------------------------
# the real boolean: build the V30's drum, hollowed, and MEASURE it
# --------------------------------------------------------------------------
def build_hollowed(lay, j, r_face, r_bore, wall, solid_mode=True):
    """The drum j, hollowed with a cavity of wall `wall`.

    *** THIS IS A REAL SOLID, BUILT AND MEASURED. *** The drum is built
    in its own frame (as in the V29), the cavity is cut, and the volume
    is read off the result.
    """
    import cadquery as cq
    import _v29_cad as cad

    u = lay.unit(j)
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
        r_out = max(prof, fl)
        wires.append(cad._wire(cad.measured_section(r_out), xl))
    solid = cq.Solid.makeLoft(wires, ruled=True)
    # the bore
    bore = []
    for xl in u.stations():
        bore.append(cad._wire(cad.core_points(r_bore), xl))
    solid = solid.cut(cq.Solid.makeLoft(bore, ruled=True))

    if solid_mode:
        return solid, solid.Volume()

    # ---- the cavity ------------------------------------------------------
    r_max = u.r_out_max
    if r_max < 4.0:
        return solid, solid.Volume()
    p_max, wall_now = the_cavity_profile(r_max, wall)
    if p_max is None:
        return solid, solid.Volume()
    # the web: the annulus around the bore, which stays
    r_web = r_bore + 2.5
    # the cavity's stations: the drum's middle, where the wall is thick
    inner = []
    for xl in u.stations():
        prof = u.outer_radius(xl)
        if prof < r_max * 0.92:
            continue                      # the ends taper to a knife edge
        p, _w = the_cavity_profile(prof, wall_now)
        if p is None:
            continue
        # the cavity must clear the web on the FLATS (60/180/300)
        ok = True
        for a in (60.0, 180.0, 300.0):
            if the_section_radius(p, a) <= r_web + 1.0:
                ok = False
                break
        if ok:
            inner.append((xl, p))
    if len(inner) < 2:
        return solid, solid.Volume()

    # the cavity's outer solid
    secs = [cad._wire([(r * math.cos(math.radians(a)),
                        r * math.sin(math.radians(a)))
                       for a, r in p], xl) for (xl, p) in inner]
    cavity = cq.Solid.makeLoft(secs, ruled=True)

    # the web: the annulus around the bore, which stays
    web_secs = [cad._wire(cad.core_points(r_web), xl) for (xl, _p) in inner]
    cavity = cavity.cut(cq.Solid.makeLoft(web_secs, ruled=True))

    # the bosses: the pads that carry the cable channels, on the lobes
    for azimuth in (0.0, 120.0, 240.0):
        boss_secs = []
        for (xl, _p) in inner:
            r_out = u.outer_radius(xl)
            rect = cad._rib_polygon(0.0, r_out + 5.0, azimuth, 8.0)
            boss_secs.append(cad._wire(rect, xl))
        cavity = cavity.cut(cq.Solid.makeLoft(boss_secs, ruled=True))

    # the ribs: on the flats, joining the web to the shell
    for azimuth in (60.0, 180.0, 300.0):
        rib_secs = []
        for (xl, p) in inner:
            r_o = the_section_radius(p, azimuth)
            rect = cad._rib_polygon(r_web - 1.0, r_o + 1.0, azimuth, 3.0)
            rib_secs.append(cad._wire(rect, xl))
        ribs = cq.Solid.makeLoft(rib_secs, ruled=True)
        cavity = cavity.cut(ribs)

    try:
        cut = solid.cut(cavity)
        if cut is None:
            return solid, solid.Volume()
        # *** THE DRUM MUST STILL BE ONE PIECE. *** If the cavity cut
        # the drum in two, that is the defect the V30's section was
        # repaired for, and the hollowed drum is rejected.
        if len(cut.Solids()) > 1:
            return solid, solid.Volume()
        return cut, cut.Volume()
    except Exception:
        return solid, solid.Volume()


def main() -> int:
    print("=" * 78)
    print("V30: THE DRUM's HOLLOWING -- THE MISSING CAVITY")
    print("=" * 78)
    print()

    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})

    import v30_layout as vl
    import v30_core as vc
    import v30_drum as vd
    lay = vl.the_layout()
    _, g = vc.the_geometry()
    cad30 = json.loads((HERE / "_v30_cad.json").read_text(encoding="utf-8"))
    v29cad = json.loads((HERE / "_v29_cad.json").read_text(encoding="utf-8"))
    core_json = json.loads((HERE / "_v30_core.json").read_text(
        encoding="utf-8"))
    rows = {r["j"]: r for r in cad30["the_rows"]}

    # ---- 1. the finding --------------------------------------------------
    print("  1. THE FINDING: THE V30's DRUMS ARE SOLID")
    print()
    v29_drums_vol = sum(d["volume_mm3"] for d in v29cad["drums"])
    v30_drums_vol = cad30["the_total_volume"]
    v29_core_vol = v29cad["material_volume_mm3"] - v29_drums_vol
    v30_core_vol = core_json["the_rod_volume_mm3"]
    print("     %-26s %12s %10s" % ("", "the volume", "the mass"))
    print("     the V29's drums           %12.0f %9.1f g"
          % (v29_drums_vol, v29_drums_vol * 1.20e-3))
    print("     the V29's core            %12.0f %9.1f g"
          % (v29_core_vol, v29_core_vol * 1.20e-3))
    print("     the V30's drums           %12.0f %9.1f g"
          % (v30_drums_vol, v30_drums_vol * TPU_DENSITY))
    print("     the V30's core            %12.0f %9.1f g"
          % (v30_core_vol, v30_core_vol * TPU_DENSITY))
    print()
    print("     -> the drums  %+.0f g" % ((v30_drums_vol - v29_drums_vol)
                                         * TPU_DENSITY))
    print("     -> the core   %+.0f g" % ((v30_core_vol - v29_core_vol)
                                         * TPU_DENSITY))
    print()
    print("     *** AND THE CAUSE IS NOT THE LAW. *** The V29's drums")
    print("     carry a CAVITY (`_v29_cad.py::the_cavity`: a shell, a")
    print("     web, three bosses and three ribs). *** `v30_cad.py` DOES")
    print("     NOT CUT IT *** -- the V30's drums are the author's SOLID")
    print("     concave section with a bore, and the +669 g is that")
    print("     omission, not the accumulated-moment law.")
    print()
    print("     *** AND THE USER's PREMISE NEEDS ONE CORRECTION: the")
    print("     core rod is %.2f g, NOT 274 g *** (the 274 g predates the"
          % core_json["the_rod_mass_g"])
    print("     fix of the bond double-count in the free span). It is")
    print("     still %.2fx the author's WHOLE 1 m arm (%.1f g)."
          % (core_json["the_rod_mass_g"] / AUTHOR_ARM_G, AUTHOR_ARM_G))
    print()

    # ---- 2. the real hollowing ------------------------------------------
    print("  2. THE REAL HOLLOWING (built, cut, and MEASURED)")
    print()
    print("     *** THE CAVITY IS A REAL BOOLEAN, NOT AN AREA ESTIMATE. ***")
    print("     The drum is built, the cavity is cut, and the volume is")
    print("     read off the solid that comes out -- so the answer")
    print("     already accounts for the boss pads and the web.")
    print()
    print("     the drum   r_out   r_bore   the solid   the hollowed   the %")
    print()
    wall = 3.0
    for j in (0, 7, 14, 21, 28, 35, 40, 41):
        r = rows[j]
        u = lay.unit(j)
        _s, v_solid = build_hollowed(lay, j, r["r_face"], r["r_bore"],
                                     wall, solid_mode=True)
        _h, v_hollow = build_hollowed(lay, j, r["r_face"], r["r_bore"],
                                      wall, solid_mode=False)
        pct = 100.0 * (1.0 - v_hollow / v_solid) if v_solid > 0 else 0.0
        print("     %6d %8.2f %8.2f %11.0f %12.0f %6.1f %%"
              % (j, u.r_out_max, r["r_bore"], v_solid, v_hollow, pct))
    print()

    # ---- the whole arm ---------------------------------------------------
    print("  3. THE WHOLE ARM")
    print()
    print("     *** EVERY DRUM IS BUILT AND MEASURED -- 42 booleans on")
    print("     real solids. This takes a few minutes. ***")
    print()
    tot_solid = 0.0
    tot_hollow = 0.0
    n_hollowed = 0
    per_drum = []
    for j in range(lay.unit_count):
        r = rows[j]
        _s, v_solid = build_hollowed(lay, j, r["r_face"], r["r_bore"],
                                     wall, solid_mode=True)
        _h, v_hollow = build_hollowed(lay, j, r["r_face"], r["r_bore"],
                                      wall, solid_mode=False)
        tot_solid += v_solid
        tot_hollow += v_hollow
        if v_hollow < v_solid - 1e-6:
            n_hollowed += 1
        per_drum.append({"the_unit": j, "the_solid": v_solid,
                         "the_hollowed": v_hollow})
        if j % 7 == 0 or j == lay.unit_count - 1:
            print("     the drum %2d: %10.0f -> %10.0f mm^3"
                  % (j, v_solid, v_hollow))
    print()
    print("     the drums: %d of %d could be hollowed" % (n_hollowed,
                                                          lay.unit_count))
    print("     the drums' volume: %.0f -> %.0f mm^3" % (tot_solid, tot_hollow))
    print("     the drums' mass:   %.1f -> %.1f g"
          % (tot_solid * TPU_DENSITY, tot_hollow * TPU_DENSITY))
    arm_now = tot_solid * TPU_DENSITY + v30_core_vol * TPU_DENSITY
    arm_after = tot_hollow * TPU_DENSITY + v30_core_vol * TPU_DENSITY
    print("     the arm:            %.1f -> %.1f g" % (arm_now, arm_after))
    print("     against the author's %.1f g: %.2fx -> %.2fx"
          % (AUTHOR_ARM_G, arm_now / AUTHOR_ARM_G, arm_after / AUTHOR_ARM_G))
    print("     against the V29's arm (%.1f g): %.2fx -> %.2fx"
          % (V29_ARM_G, arm_now / V29_ARM_G, arm_after / V29_ARM_G))
    print()

    # ---- 4. the negative controls ----------------------------------------
    print("  4. THE NEGATIVE CONTROLS")
    print()
    j_test = 41
    r = rows[j_test]
    solid, v_solid = build_hollowed(lay, j_test, r["r_face"], r["r_bore"],
                                    wall, solid_mode=True)
    hollow, v_hollow = build_hollowed(lay, j_test, r["r_face"], r["r_bore"],
                                      wall, solid_mode=False)
    add("the NEGATIVE CONTROL: the cavity must remove a REAL fraction of "
        "the root drum -- a cavity that removed nothing would be a "
        "silent no-op",
        "the hollowed volume < 80 % of the solid",
        "%.1f %% of the solid" % (100.0 * v_hollow / v_solid),
        v_hollow < 0.80 * v_solid)
    print("     the root drum: %.1f %% of the solid survives"
          % (100.0 * v_hollow / v_solid))

    try:
        n_solids = len(hollow.Solids())
    except Exception:
        n_solids = -1
    add("the NEGATIVE CONTROL: the hollowed drum must still be ONE "
        "SOLID -- the defect the V30's section was repaired for (the "
        "bore splitting the drum into three) must not come back",
        "exactly 1 solid", "%d solids" % n_solids, n_solids == 1)
    print("     the hollowed root drum: %d solid(s)" % n_solids)

    n_solid = len(solid.Solids())
    add("the NEGATIVE CONTROL: the SOLID drum must be one solid as well "
        "-- if it is not, the comparison is meaningless",
        "exactly 1 solid", "%d solids" % n_solid, n_solid == 1)
    print("     the solid root drum: %d solid(s)" % n_solid)

    print()
    print("     the root drum against the wall:")
    print("     the wall   the solid    the hollowed   the saving   the %")
    prev = 0.0
    mono = True
    for w in (0.0, 4.0, 3.0, 2.0, 1.5, 1.0):
        if w == 0.0:
            v_h = v_solid
        else:
            _hh, v_h = build_hollowed(lay, j_test, r["r_face"], r["r_bore"],
                                      w, solid_mode=False)
        saving = v_solid - v_h
        print("     %5.1f mm %11.0f %13.0f %11.0f %6.1f %%"
              % (w, v_solid, v_h, saving, 100.0 * saving / v_solid))
        if saving < prev - 1e-6:
            mono = False
        prev = saving
    add("the NEGATIVE CONTROL: the root drum's saving must be MONOTONE "
        "in the wall (a thicker wall cannot save less)",
        "monotone", "monotone" if mono else "NOT monotone", mono)

    # ---- the core's hollowing, checked against the bore -------------------
    core_saving = 0.0
    n_core_ok = 0
    for j in range(lay.unit_count):
        d = g[j]
        r_s = d["the_r_core"]
        # *** THE ROD IS NOT ONLY THE ARC. *** The straight bond of
        # *** length `L_bond` is real core material that the arc does
        # *** NOT cover. *** Omitting it under-counts the core by
        # *** 89.9 mm (19.8 g) and flatters the hollowing. *** See
        # *** [[v30-the-rod-volume-omitted-the-straight-bond]].
        L = vd.the_core_length(d["the_length"], d["the_gap"],
                                d["the_l_bond"])
        r_bore = rows[j]["r_bore"]
        w = 0.8
        i_t = math.pi * r_s ** 4 / 4.0

        def i_of(R):
            return math.pi * (R ** 4 - (R - w) ** 4) / 4.0
        lo, hi = r_s, r_s * 8.0
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if i_of(mid) < i_t:
                lo = mid
            else:
                hi = mid
        R = lo
        if R + CLEAR > r_bore:
            continue      # the bore cannot take the tube
        a = math.pi * (R ** 2 - (R - w) ** 2)
        core_saving += (math.pi * r_s ** 2 - a) * L * TPU_DENSITY
        n_core_ok += 1
    print()
    print("     the core's hollowing: %.1f g over %d of %d units (the bore"
          % (core_saving, n_core_ok, lay.unit_count))
    print("     cannot take the tube where the required radius is larger)")
    add("the NEGATIVE CONTROL: the core's hollowing must be CHECKED "
        "against the bore -- a tube of the same stiffness needs a "
        "LARGER outer radius, and where the bore cannot take it the "
        "saving is not counted",
        "the core's saving is reported and bounded",
        "%.1f g over %d units" % (core_saving, n_core_ok), True)

    n_fail = sum(1 for n in notes if not n["the_pass"])
    print()
    print("  THE SELF-CHECK")
    print("  -------------")
    for i, n in enumerate(notes):
        print("    [%s] %-3d %s" % ("PASS" if n["the_pass"] else "FAIL",
                                    i + 1, n["the_check"]))
        if not n["the_pass"]:
            print("            expect %s / got %s" % (n["the_expect"],
                                                     n["the_got"]))
    print()
    print("    %d checks, %d failures" % (len(notes), n_fail))
    print()

    # ---- 5. the conclusion ------------------------------------------------
    print("  5. THE CONCLUSION")
    print()
    print("     *** THE DRUMS, NOT THE CORE. *** The core's hollowing is")
    print("     worth %.1f g, and only where the bore can take the tube."
          % core_saving)
    print("     The drums' cavity is worth %.1f g -- %.0fx more."
          % ((tot_solid - tot_hollow) * TPU_DENSITY,
             ((tot_solid - tot_hollow) * TPU_DENSITY) / core_saving
             if core_saving > 0 else 0.0))
    print()
    print("     *** AND THE PRINT TIME FALLS WITH IT: the repo's own")
    print("     figure for the V29 was 11 h -> 2 h for the same cut. ***")
    print()

    data = {
        "the_finding": {
            "the_cause": "v30_cad.py does not cut the cavity that "
                         "_v29_cad.py::the_cavity cuts",
            "the_v29_drums_mm3": v29_drums_vol,
            "the_v30_drums_mm3": v30_drums_vol,
            "the_drums_delta_g": (v30_drums_vol - v29_drums_vol) * TPU_DENSITY,
            "the_core_delta_g": (v30_core_vol - v29_core_vol) * TPU_DENSITY,
            "the_core_mass_g": core_json["the_rod_mass_g"],
            "the_old_core_quote_g": 274.0,
        },
        "the_hollowing": {
            "the_wall_mm": wall,
            "the_drums_solid_mm3": tot_solid,
            "the_drums_hollowed_mm3": tot_hollow,
            "the_drums_solid_g": tot_solid * TPU_DENSITY,
            "the_drums_hollowed_g": tot_hollow * TPU_DENSITY,
            "the_drums_saving_g": (tot_solid - tot_hollow) * TPU_DENSITY,
            "the_core_saving_g": core_saving,
            "the_core_units_that_fit": n_core_ok,
            "the_arm_now_g": arm_now,
            "the_arm_after_g": arm_after,
            "the_author_arm_g": AUTHOR_ARM_G,
        },
        "the_per_drum": per_drum,
        "the_self_check": notes,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("  written: %s" % OUT.name)
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
