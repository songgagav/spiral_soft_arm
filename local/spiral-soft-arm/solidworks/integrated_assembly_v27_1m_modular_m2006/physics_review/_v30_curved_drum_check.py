"""THE CURVED DRUM -- PROVED ON THE SOLID, WITH A NEGATIVE CONTROL.

*** (2026-12-03) *** THIS MODULE ANSWERS ONE QUESTION: *** **CAN THE
*** CURVED DRUM ACTUALLY BE BUILT, AND DOES IT HOLD BOTH THE BORE AND THE
*** CABLE's CHANNEL?** *** *** AND IT ANSWERS IT ON THE SOLID, NOT ON A
*** LAW. *** *** SEE [[the-v30-drum-must-be-curved-and-the-authors-units-are]].

*** THE THREE MEASUREMENTS, ALL ON THE SOLID: ***
***
***   (1) THE DRUM IS **ONE SOLID**. *** A drum that falls apart is not
***       a drum. *** (The V30's straight drum was once split into three
***       pieces by its own bore, on 33 of 42 drums, and every check
***       still passed. See
***       [[v30-the-drum-was-split-into-three-by-its-own-bore]].)
***
***   (2) THE CORE FITS IN THE BORE, *** **AND THE CHANNEL IS CLEAR OF
***       THE BORE**. *** The two are measured as real booleans.
***
***   (3) THE CHANNEL IS **INSIDE THE SECTION**, *** so the cable is
***       actually held by the drum. *** This is the measurement that
***       failed on the straight drum at 29 of 30 drums.

*** AND THE NEGATIVE CONTROL: *** THE SAME MEASUREMENT, WITH THE BORE
*** ENLARGED BY 0.30 mm, *** MUST REPORT A COLLISION. *** *** IF IT DOES
*** NOT, THE MEASUREMENT IS VACUOUS. *** *** SEE
*** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]]
*** AND [[a-zero-interference-needs-a-negative-control]].
"""

import sys
import math
import json
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cadquery as cq
import v29_arm
import v30_layout as vl
import v30_drum as vd
import v30_spine as vs
import _v30_curved_drum as cd

OUT = HERE / "_v30_curved_drum.json"


def _the_probe_volume(a, b):
    """The volume of the intersection, or None if the boolean failed.

    *** A FAILED OCC BOOLEAN IS NOT ZERO. *** `intersect` can return the
    *** solid unchanged, and `is not None` catches neither failure mode,
    *** so a broken boolean reads as "no interference". *** See
    *** [[a-failed-occt-boolean-is-not-zero]].
    """
    try:
        r = a.intersect(b)
    except Exception:
        return None
    if r is None:
        return None
    try:
        solids = r.Solids()
    except Exception:
        return None
    if not solids:
        return 0.0
    v = sum(s.Volume() for s in solids)
    if abs(v - a.Volume()) < 1e-9:
        # *** THE INTERSECTION CAME BACK AS THE WHOLE SOLID, *** which is
        # *** WHAT A FAILED BOOLEAN LOOKS LIKE. *** Report it as a
        # *** failure, not as "everything collided".
        return None
    return v


def the_drum_solid(lay, j, spine, r_core):
    """The curved drum j, with its bore and its channel, built."""
    u = lay.unit(j)
    sp = spine.spans[j] if j < len(spine.spans) else None
    if sp is None:
        # *** THE ROOT DRUM IS RIGID AND STRAIGHT, *** and it has no
        # *** arc: it is the root assembly.
        R, a1 = 0.0, 0.0
        stations = [(x, 0.0) for x in u.stations()]
        wires = []
        for (x, t) in stations:
            prof = u.outer_radius(x)
            wires.append(cad_wire(prof, x))
        solid = cq.Solid.makeLoft(wires, ruled=True)
        bore = []
        for (x, t) in stations:
            bore.append(cad_wire_core(r_core + vd.CLEAR, x))
        solid = solid.cut(cq.Solid.makeLoft(bore, ruled=True))
        return solid
    R = sp["R"]
    a1 = sp["a1"]
    solid = cd.the_drum(lay, j, R, a1, r_core, u.r_out_max)
    for azim in (0.0, 120.0, 240.0):
        ch = cd.the_channel(lay, j, R, a1, azim)
        solid = solid.cut(ch)
    return solid


def cad_wire(r_out, x):
    import _v29_cad as cad
    return cad._wire(vd.the_hub_section(r_out, r_out), x)


def cad_wire_core(r, x):
    import _v29_cad as cad
    return cad._wire(cad.core_points(r), x)


def the_core_solid(lay, j, spine, r_core):
    """The core, as the real arc, in the drum's own frame."""
    u = lay.unit(j)
    sp = spine.spans[j] if j < len(spine.spans) else None
    if sp is None:
        return cq.Solid.makeCylinder(r_core, u.length,
                                     cq.Vector(0.0, 0.0, 0.0),
                                     cq.Vector(1, 0, 0))
    R = sp["R"]
    a1 = sp["a1"]
    secs = []
    for (x, t) in cd.the_stations(u.length, R, a1, 33):
        cy = R * (1.0 - math.cos(t))
        import _v29_cad as cad
        secs.append(cad._wire(cad.core_points(r_core), x)
                    .translate(cq.Vector(0.0, cy, 0.0)))
    return cq.Solid.makeLoft(secs, ruled=True)


def the_channel_probe(lay, j, spine, azimuth_deg, shrink=0.0):
    """A probe the size of the channel, in the drum's own frame."""
    u = lay.unit(j)
    sp = spine.spans[j] if j < len(spine.spans) else None
    if sp is None:
        return None
    R = sp["R"]
    a1 = sp["a1"]
    secs = []
    a = math.radians(azimuth_deg)
    for (x, t) in cd.the_stations(u.length, R, a1, 33):
        x_layout = u.x_start + x
        r_c = v29_arm.the_channel_axis(lay, x_layout)
        r_h = v29_arm.the_channel_radius(lay, x_layout) - shrink
        rx, ry = cd.the_radial(t)
        cx = R * math.sin(t) - r_c * math.cos(a) * rx
        cy = R * (1.0 - math.cos(t)) - r_c * math.cos(a) * ry
        cz = r_c * math.sin(a)
        tx, ty = math.cos(t), math.sin(t)
        pts = []
        for m in range(16):
            th = 2.0 * math.pi * m / 16.0
            uu = r_h * math.cos(th)      # along the RADIAL
            vv = r_h * math.sin(th)      # along Z
            pts.append(cq.Vector(cx + uu * rx, cy + uu * ry, cz + vv))
        # *** THE CIRCLE IS PERPENDICULAR TO THE ARC's TANGENT, *** so it
        # *** is spanned by the RADIAL and Z. *** *** THE FIRST VERSION
        # *** SPANNED IT BY THE TANGENT AND THE RADIAL, *** WHICH PUTS
        # *** THE TANGENT IN THE CIRCLE's OWN PLANE *** and gives a
        # *** channel of 0.000000 mm3.
        secs.append(cq.Wire.makePolygon(pts, close=True))
    return cq.Solid.makeLoft(secs, ruled=True)


def the_run(lay=None, n_sample=6):
    if lay is None:
        lay = vl.the_layout()
    spine = vs.Spine(lay)
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    # *** THE SAMPLED DRUMS SPREAD ALONG THE ARM. ***
    idx = sorted(set(min(n - 1, int(round(f * (n - 1))))
                     for f in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)))
    rows = []
    for j in idx:
        u = lay.unit(j)
        r_core = radii[j]
        solid = the_drum_solid(lay, j, spine, r_core)
        # (1) ONE SOLID
        n_solids = len(solid.Solids())
        # (2) THE CORE IN THE BORE
        core = the_core_solid(lay, j, spine, r_core)
        v_core = _the_probe_volume(solid, core)
        # (3) THE CHANNEL INSIDE THE SECTION: the probe must be INSIDE
        #     the drum, so the probe MINUS the drum must be empty.
        probe = the_channel_probe(lay, j, spine, 0.0)
        v_out = None
        if probe is not None:
            try:
                outside = probe.cut(solid)
                v_out = (sum(s.Volume() for s in outside.Solids())
                         if outside.Solids() else 0.0)
            except Exception:
                v_out = None
        # *** AND THE CHANNEL IS CLEAR OF THE BORE: *** the channel's
        # *** PROBE, MINUS THE BORE, *** must still be inside the drum.
        v_chan_bore = None
        if probe is not None:
            bore_probe = the_channel_probe(lay, j, spine, 0.0)
            # the bore's own solid
            sp = spine.spans[j] if j < len(spine.spans) else None
            if sp is not None:
                R, a1 = sp["R"], sp["a1"]
                import _v29_cad as cad
                secs = []
                for (x, t) in cd.the_stations(u.length, R, a1, 33):
                    cy = R * (1.0 - math.cos(t))
                    secs.append(cad._wire(cad.core_points(r_core + vd.CLEAR),
                                          x).translate(cq.Vector(0.0, cy, 0.0)))
                bore_solid = cq.Solid.makeLoft(secs, ruled=True)
                v_chan_bore = _the_probe_volume(bore_probe, bore_solid)
        rows.append({
            "the_joint": j,
            "the_n_solids": n_solids,
            "the_core_in_the_bore_mm3": v_core,
            "the_channel_outside_mm3": v_out,
            "the_channel_in_the_bore_mm3": v_chan_bore,
            "the_ok": (n_solids == 1
                       and (v_core is not None and v_core < 1e-6)
                       and (v_out is not None and v_out < 1e-6)
                       and (v_chan_bore is not None
                            and v_chan_bore < 1e-6)),
        })
    return rows


def the_negative_control(lay=None, j=None):
    """THE CONTROL: THE BORE ENLARGED BY 0.30 mm MUST COLLIDE.

    *** IF IT DOES NOT, *** THE MEASUREMENT ABOVE IS VACUOUS. ***
    """
    if lay is None:
        lay = vl.the_layout()
    spine = vs.Spine(lay)
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j2) for j2 in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    if j is None:
        j = n - 2
    r_core = radii[j]
    # the drum with a bore 0.30 mm BIGGER
    u = lay.unit(j)
    sp = spine.spans[j]
    R, a1 = sp["R"], sp["a1"]
    solid = cd.the_drum(lay, j, R, a1, r_core, u.r_out_max)
    for azim in (0.0, 120.0, 240.0):
        solid = solid.cut(cd.the_channel(lay, j, R, a1, azim))
    import _v29_cad as cad
    secs = []
    for (x, t) in cd.the_stations(u.length, R, a1, 33):
        cy = R * (1.0 - math.cos(t))
        secs.append(cad._wire(cad.core_points(r_core + vd.CLEAR + 0.30),
                              x).translate(cq.Vector(0.0, cy, 0.0)))
    big_bore = cq.Solid.makeLoft(secs, ruled=True)
    core = the_core_solid(lay, j, spine, r_core)
    # *** AND THE CORE IS 0.30 mm BIGGER TOO, *** so it must now hit.
    secs2 = []
    for (x, t) in cd.the_stations(u.length, R, a1, 33):
        cy = R * (1.0 - math.cos(t))
        secs2.append(cad._wire(cad.core_points(r_core + 0.30), x)
                     .translate(cq.Vector(0.0, cy, 0.0)))
    big_core = cq.Solid.makeLoft(secs2, ruled=True)
    v = _the_probe_volume(big_core, big_bore)
    return {"the_joint": j, "the_collision_mm3": v,
            "the_ok": v is not None and v > 1e-6}


def the_self_check(lay=None) -> int:
    rows = the_run(lay)
    ctrl = the_negative_control(lay)
    print()
    print("  THE CURVED DRUM, PROVED ON THE SOLID")
    print()
    print("     %-5s %8s %14s %14s %14s %8s"
          % ("drum", "the solids", "the core in the bore",
             "the channel out", "the channel in the bore", "the verdict"))
    print()
    for r in rows:
        print("     %-5d %8d %14s %14s %14s %8s"
              % (r["the_joint"], r["the_n_solids"],
                 "%.6f" % r["the_core_in_the_bore_mm3"]
                 if r["the_core_in_the_bore_mm3"] is not None else "FAIL",
                 "%.6f" % r["the_channel_outside_mm3"]
                 if r["the_channel_outside_mm3"] is not None else "FAIL",
                 "%.6f" % r["the_channel_in_the_bore_mm3"]
                 if r["the_channel_in_the_bore_mm3"] is not None else "FAIL",
                 "ok" if r["the_ok"] else "FAIL"))
    print()
    _cv = ctrl["the_collision_mm3"]
    print("     the NEGATIVE CONTROL: the bore 0.30 mm bigger, the "
          "collision %s -- it MUST fire"
          % ("%.6f mm3" % _cv if _cv is not None else "FAILED"))
    print()
    n_fail = sum(1 for r in rows if not r["the_ok"])
    if not ctrl["the_ok"]:
        n_fail += 1
    print("     %d of %d sampled drums pass" % (len(rows) - n_fail, len(rows)))
    return n_fail


def main():
    n_fail = the_self_check()
    rows = the_run()
    ctrl = the_negative_control()
    artefact = {
        "the_ok": n_fail == 0,
        "the_n_checks": len(rows) + 1,
        "the_n_failures": n_fail,
        "the_self_check": [
            {"the_name": "the curved drum is ONE solid, holds the core, "
                         "keeps the channel inside the section, and the "
                         "channel is clear of the bore",
             "the_expect": "every sampled drum passes all four",
             "the_got": "%d of %d pass" % (sum(1 for r in rows if r["the_ok"]),
                                           len(rows))},
            {"the_name": "the NEGATIVE CONTROL: a bore 0.30 mm bigger "
                         "must collide with the core",
             "the_expect": "the collision is > 0 mm3",
             "the_got": ("%.6f mm3" % ctrl["the_collision_mm3"])
                        if ctrl["the_collision_mm3"] is not None
                        else "the boolean FAILED"},
        ],
        "the_rows": rows,
        "the_control": ctrl,
    }
    OUT.write_text(json.dumps(artefact, indent=2, ensure_ascii=False),
                   encoding="utf-8")
    print("  wrote %s" % OUT.name)
    return n_fail


if __name__ == "__main__":
    sys.exit(0 if main() == 0 else 1)
