"""THE CURVED DRUM -- PROVED ON THE SOLID, WITH A NEGATIVE CONTROL.

*** (2026-12-03) *** THIS MODULE ANSWERS ONE QUESTION: *** **CAN THE
*** CURVED DRUM ACTUALLY BE BUILT, AND DOES IT HOLD BOTH THE BORE AND THE
*** CABLE's CHANNEL?** *** *** AND IT ANSWERS IT ON THE SOLID, NOT ON A
*** LAW. *** *** SEE [[the-v30-drum-must-be-curved-and-the-authors-units-are]].

*** THE FOUR MEASUREMENTS, ALL ON THE SOLID: ***
***
***   (1) THE DRUM IS **ONE SOLID**. *** A drum that falls apart is not
***       a drum. *** (The V30's straight drum was once split into three
***       pieces by its own bore, on 33 of 42 drums, and every check
***       still passed. See
***       [[v30-the-drum-was-split-into-three-by-its-own-bore]].)
***
***   (2) THE CORE FITS IN THE BORE: *** the core's solid and the drum's
***       solid must not overlap.
***
***   (3) THE CHANNEL IS **ENCLOSED BY THE DRUM**: *** the channel's
***       volume must lie entirely within the drum's material. *** *** THE
***       PROBE IS THE CHANNEL's HOLE, *** so it is measured against the
***       drum **BEFORE THE CHANNEL IS CUT**. *** *** AND THAT IS THE
***       MEASUREMENT THAT FAILS ON A STRAIGHT DRUM: *** the channel
***       pokes OUTSIDE the section at 29 of 30 drums. *** *** THE FIRST
***       VERSION OF THIS CHECK MEASURED THE PROBE AGAINST THE **CUT**
***       DRUM, *** WHICH MAKES THE PROBE'S VOLUME COME OUT AS "OUTSIDE"
***       *** BY CONSTRUCTION *** -- *** the hole was cut, so of course
***       there is no material there. *** SEE
***       [[a-check-must-measure-against-the-law-it-verifies]].
***
***   (4) THE CHANNEL IS **CLEAR OF THE BORE**: *** the two must not
***       overlap, or the cable's hole and the core's hole are one hole.

*** AND THE NEGATIVE CONTROL: *** A CORE 0.30 mm FATTER MUST COLLIDE WITH
*** THE BORE. *** *** IF IT DOES NOT, THE MEASUREMENT ABOVE IS VACUOUS.
*** *** SEE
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
import _v29_cad as cad
import v29_arm
import v30_layout as vl
import v30_drum as vd
import v30_spine as vs
import _v30_curved_drum as cd

OUT = HERE / "_v30_curved_drum.json"


def _the_overlap(a, b):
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


def _the_bore(lay, j, spine, r_core, grow=0.0):
    """The bore's solid, in the drum's own frame."""
    u = lay.unit(j)
    sp = spine.spans[j] if j < len(spine.spans) else None
    secs = []
    if sp is None:
        for x in u.stations():
            secs.append(cad._wire(cad.core_points(r_core + grow + vd.CLEAR), x))
    else:
        R, a1 = sp["R"], sp["a1"]
        for (x, t) in cd.the_stations(u.length, R, a1, 33):
            cy = R * (1.0 - math.cos(t))
            secs.append(cad._wire(cad.core_points(r_core + grow + vd.CLEAR),
                                  x).translate(cq.Vector(0.0, cy, 0.0)))
    return cq.Solid.makeLoft(secs, ruled=True)


def _the_core(lay, j, spine, r_core, grow=0.0):
    """The core's solid, in the drum's own frame."""
    u = lay.unit(j)
    sp = spine.spans[j] if j < len(spine.spans) else None
    secs = []
    if sp is None:
        for x in u.stations():
            secs.append(cad._wire(cad.core_points(r_core + grow), x))
    else:
        R, a1 = sp["R"], sp["a1"]
        for (x, t) in cd.the_stations(u.length, R, a1, 33):
            cy = R * (1.0 - math.cos(t))
            secs.append(cad._wire(cad.core_points(r_core + grow), x)
                        .translate(cq.Vector(0.0, cy, 0.0)))
    return cq.Solid.makeLoft(secs, ruled=True)


def _the_channel_probe(lay, j, spine, azimuth_deg, n_stations=33):
    """The channel's volume, in the drum's own frame.

    *** THE ROOT DRUM IS **RIGID AND STRAIGHT**: *** it has no span, so
    *** no arc, and its channel is a straight loft at the constant
    *** offset `(r_c·cos a, r_c·sin a)` in the section's frame -- which
    *** is exactly what `v30_cad._cut_the_channel` cuts. *** *** THE
    *** ROOT DRUM IS **NOT** EXEMPT FROM THE CHECK: *** a hole that
    *** hangs out of the root drum's end taper is still a hole that
    *** hangs out.
    """
    u = lay.unit(j)
    sp = spine.spans[j] if j < len(spine.spans) else None
    a = math.radians(azimuth_deg)
    secs = []
    if sp is None:
        for x in u.stations():
            x_layout = u.x_start + x
            r_c = v29_arm.the_channel_axis(lay, x_layout)
            r_h = v29_arm.the_channel_radius(lay, x_layout)
            pts = []
            for m in range(16):
                th = 2.0 * math.pi * m / 16.0
                pts.append(cq.Vector(r_c * math.cos(a)
                                     + r_h * math.cos(a + th),
                                     r_c * math.sin(a)
                                     + r_h * math.sin(a + th),
                                     0.0))
            secs.append(cq.Wire.makePolygon(pts, close=True))
        return cq.Solid.makeLoft(secs, ruled=True)
    R, a1 = sp["R"], sp["a1"]
    for (x, t) in cd.the_stations(u.length, R, a1, n_stations):
        x_layout = u.x_start + x
        r_c = v29_arm.the_channel_axis(lay, x_layout)
        r_h = v29_arm.the_channel_radius(lay, x_layout)
        rx, ry = cd.the_radial(t)
        cx = R * math.sin(t) - r_c * math.cos(a) * rx
        cy = R * (1.0 - math.cos(t)) - r_c * math.cos(a) * ry
        cz = r_c * math.sin(a)
        pts = []
        for m in range(16):
            th = 2.0 * math.pi * m / 16.0
            pts.append(cq.Vector(cx + r_h * math.cos(th) * rx,
                                 cy + r_h * math.cos(th) * ry,
                                 cz + r_h * math.sin(th)))
        secs.append(cq.Wire.makePolygon(pts, close=True))
    return cq.Solid.makeLoft(secs, ruled=True)


def the_drum(lay, j, spine, r_core, with_channel=True):
    """The curved drum j, in its own frame."""
    u = lay.unit(j)
    sp = spine.spans[j] if j < len(spine.spans) else None
    if sp is None:
        # *** THE ROOT DRUM IS RIGID AND STRAIGHT. *** It has no span, so
        # *** no arc and no sag, and its bore is a plain cylinder.
        wires = []
        for x in u.stations():
            prof = u.outer_radius(x)
            wires.append(cad._wire(vd.the_hub_section(prof, prof), x))
        solid = cq.Solid.makeLoft(wires, ruled=True)
        bore = []
        for x in u.stations():
            bore.append(cad._wire(cad.core_points(r_core + vd.CLEAR), x))
        solid = solid.cut(cq.Solid.makeLoft(bore, ruled=True))
        return solid
    R, a1 = sp["R"], sp["a1"]
    solid = cd.the_drum(lay, j, R, a1, r_core, u.r_out_max)
    if with_channel:
        for azim in (0.0, 120.0, 240.0):
            solid = solid.cut(cd.the_channel(lay, j, R, a1, azim))
    return solid


def the_end_taper(lay=None):
    """THE END TAPER: DOES THE CHANNEL FIT IN THE SECTION AT THE FACES?

    *** THIS IS A **SEPARATE** DEFECT FROM THE CURVE, *** AND IT IS
    *** PRE-EXISTING: *** the STRAIGHT drum has the SAME break-out at
    *** the SAME drums. *** *** THE CURVE MOVES THE CHANNEL **ALONG**
    *** THE DRUM, *** BUT THE PROFILE's END CONES ARE THE SAME, *** so
    *** the channel still hangs out of the cone wherever the cone bites
    *** below the channel's radius.

    *** THE CAUSE IS THE LAYOUT's OWN PROFILE LAW: *** the channel's
    *** axis is `pos·h_j` -- the **PLATEAU** radius -- *** but
    *** `outer_radius(x)` is a cone up to the plateau, the plateau, then
    *** a cone down. *** So the channel sits AT the plateau's radius and
    *** the end cones are STRICTLY INSIDE IT. *** SEE
    *** [[the-trim-law-never-checked-the-cable-channel]].
    """
    if lay is None:
        lay = vl.the_layout()
    rows = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        xa = u.x_start
        xb = u.x_start + u.length
        need_a = (v29_arm.the_channel_axis(lay, xa)
                  + v29_arm.the_channel_radius(lay, xa))
        need_b = (v29_arm.the_channel_axis(lay, xb)
                  + v29_arm.the_channel_radius(lay, xb))
        prof_a = u.outer_radius(0.0)
        prof_b = u.outer_radius(u.length)
        short_a = need_a - prof_a
        short_b = need_b - prof_b
        rows.append({"the_joint": j,
                     "the_short_tip_mm": short_a,
                     "the_short_root_mm": short_b,
                     "the_ok": short_a <= 0.0 and short_b <= 0.0})
    return rows


def the_run(lay=None, n_sample=6):
    if lay is None:
        lay = vl.the_layout()
    spine = vs.Spine(lay)
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    idx = sorted(set(min(n - 1, int(round(f * (n - 1))))
                     for f in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)))
    rows = []
    for j in idx:
        u = lay.unit(j)
        r_core = radii[j]
        # *** THE DRUM **WITHOUT** THE CHANNEL, *** for the enclosure
        # *** measurement. *** THE CHANNEL IS A HOLE, *** so the probe
        # *** must be measured against the MATERIAL.
        bare = the_drum(lay, j, spine, r_core, with_channel=False)
        solid = the_drum(lay, j, spine, r_core, with_channel=True)
        n_solids = len(solid.Solids())
        core = _the_core(lay, j, spine, r_core)
        v_core = _the_overlap(solid, core)
        # *** THE CHANNEL ENCLOSED BY THE DRUM's MATERIAL: *** THE PROBE
        # *** AGAINST THE **UNCUT** DRUM. *** THE PROBE'S VOLUME MUST
        # *** LIE ENTIRELY IN THE MATERIAL, *** so the overlap must be
        # *** THE PROBE's WHOLE VOLUME.
        v_encl = None
        v_probe = None
        probe = _the_channel_probe(lay, j, spine, 0.0)
        if probe is not None:
            v_probe = probe.Volume()
            v_over = _the_overlap(bare, probe)
            if v_over is not None:
                v_encl = v_probe - v_over
        # *** THE CHANNEL CLEAR OF THE BORE: *** THE PROBE AGAINST THE
        # *** BORE's SOLID. *** THEY MUST NOT OVERLAP.
        v_chan_bore = None
        if probe is not None:
            bore = _the_bore(lay, j, spine, r_core)
            v_chan_bore = _the_overlap(probe, bore)
        rows.append({
            "the_joint": j,
            "the_n_solids": n_solids,
            "the_core_in_the_bore_mm3": v_core,
            "the_channel_outside_mm3": v_encl,
            "the_channel_volume_mm3": v_probe,
            "the_channel_in_the_bore_mm3": v_chan_bore,
            "the_ok": (n_solids == 1
                       and v_core is not None and v_core < 1e-6
                       and v_encl is not None and v_encl < 1e-6
                       and v_chan_bore is not None
                       and v_chan_bore < 1e-6),
        })
    return rows


def the_negative_control(lay=None, j=None):
    """THE CONTROL: A CORE 0.30 mm FATTER MUST COLLIDE WITH THE BORE.

    *** IF IT DOES NOT, *** THE MEASUREMENT ABOVE IS VACUOUS. ***

    *** THE CONTROL GROWS **ONLY THE CORE**, *** NOT THE BORE. *** *** THE
    *** FIRST VERSION GREW BOTH, *** WHICH KEPT THEM EXACTLY
    *** `CLEAR` APART -- *** SO THE CONTROL COULD NEVER FIRE, *** AND IT
    *** REPORTED "the boolean FAILED". *** *** SEE
    *** [[a-negative-control-that-does-not-fire-usually-means-the-geometry-is-wrong]]:
    *** *** A CONTROL THAT CANNOT FIRE IS NOT A CONTROL.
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
    # *** THE BORE STAYS AS IT IS, *** AND THE CORE GROWS INTO IT.
    bore = _the_bore(lay, j, spine, r_core)
    fat = _the_core(lay, j, spine, r_core, grow=0.30)
    v = _the_overlap(fat, bore)
    return {"the_joint": j, "the_collision_mm3": v,
            "the_ok": v is not None and v > 1e-6}


def the_self_check(lay=None) -> int:
    rows = the_run(lay)
    ctrl = the_negative_control(lay)
    taper = the_end_taper(lay)
    print()
    print("  THE CURVED DRUM, PROVED ON THE SOLID")
    print()
    print("     %-5s %8s %14s %14s %14s %8s"
          % ("drum", "the solids", "the core in the bore",
             "the channel out", "the channel in the bore", "the verdict"))
    print()
    for r in rows:
        def _f(v):
            return "%.6f" % v if v is not None else "FAIL"
        print("     %-5d %8d %14s %14s %14s %8s"
              % (r["the_joint"], r["the_n_solids"],
                 _f(r["the_core_in_the_bore_mm3"]),
                 _f(r["the_channel_outside_mm3"]),
                 _f(r["the_channel_in_the_bore_mm3"]),
                 "ok" if r["the_ok"] else "FAIL"))
    print()
    _cv = ctrl["the_collision_mm3"]
    print("     the NEGATIVE CONTROL: a core 0.30 mm fatter, the "
          "collision %s -- it MUST fire"
          % ("%.6f mm3" % _cv if _cv is not None else "FAILED"))
    print()
    # *** THE END TAPER IS REPORTED **SEPARATELY**, *** because it is
    # *** A DIFFERENT DEFECT AND IT IS PRE-EXISTING. *** *** THE
    # *** CURVED DRUM'S VERDICT IS NOT CONFOUNDED WITH IT.
    _bad = [t for t in taper if not t["the_ok"]]
    print("     the END TAPER (a separate, pre-existing defect): "
          "%d of %d drums have the channel outside a face"
          % (len(_bad), len(taper)))
    for t in _bad:
        print("           the drum %2d: the tip end short %8.4f mm, "
              "the root end short %8.4f mm"
              % (t["the_joint"], t["the_short_tip_mm"],
                 t["the_short_root_mm"]))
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
    taper = the_end_taper()
    n_taper = sum(1 for t in taper if not t["the_ok"])
    artefact = {
        "the_ok": n_fail == 0 and n_taper == 0,
        "the_n_checks": len(rows) + 1 + len(taper),
        "the_n_failures": n_fail + n_taper,
        "the_self_check": [
            {"the_name": "the curved drum is ONE solid, holds the core, "
                         "keeps the channel inside the section, and the "
                         "channel is clear of the bore",
             "the_expect": "every sampled drum passes all four",
             "the_got": "%d of %d pass" % (sum(1 for r in rows if r["the_ok"]),
                                           len(rows))},
            {"the_name": "the NEGATIVE CONTROL: a core 0.30 mm fatter "
                         "must collide with the bore",
             "the_expect": "the collision is > 0 mm3",
             "the_got": ("%.6f mm3" % ctrl["the_collision_mm3"])
                        if ctrl["the_collision_mm3"] is not None
                        else "the boolean FAILED"},
            {"the_name": "the END TAPER: the channel must fit inside the "
                         "section at BOTH end faces of EVERY drum",
             "the_expect": "0 drums with the channel outside a face",
             "the_got": "%d of %d drums have it outside" % (n_taper,
                                                            len(taper))},
        ],
        "the_rows": rows,
        "the_control": ctrl,
        "the_end_taper": taper,
    }
    OUT.write_text(json.dumps(artefact, indent=2, ensure_ascii=False),
                   encoding="utf-8")
    print("  wrote %s" % OUT.name)
    return n_fail + n_taper


if __name__ == "__main__":
    sys.exit(0 if main() == 0 else 1)
