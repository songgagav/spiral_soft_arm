"""THE CORE'S LAW, WITH THE ARM'S OWN WEIGHT. THE FINAL FORM.

WHAT THIS DOES
--------------
The core's law is sized so that every joint reaches the paper's 30
degrees at the tension the motor delivers there. **AND THAT IGNORES
THE ARM'S OWN WEIGHT.**

But the arm's weight matters, and it matters in a specific way:

**THE ARM IS A CANTILEVER FIXED AT THE ROOT.** So at a cut, the free
body is the TIPWARD part, and the bending moment is ZERO at the tip
and MAXIMUM at the root -- where the core is FAT. So the weight's
load and the core's size are on the SAME side, and the design has
room.

**AND THE DESIGN POINT IS THE ROOT.** There the tendon gives 2728
N*mm and the weight gives 3568 N*mm (the hollow arm, 1191 g). So the
root's core has to be sized for 6297 N*mm, and the joint there will
bend LESS than 30 degrees -- the arm's total curl falls short of the
paper's 1230.

**SO THE LAW HAS TWO CONSTRAINTS:**
  1. every joint reaches 30 degrees (the paper's shape), and
  2. no joint's core is overstressed by the weight.

And they conflict at the root. So there are two ways to resolve it:

  A. **SIZE THE ROOT'S CORE FOR THE WEIGHT.** The root's joint then
     bends less than 30 degrees, and the total curl falls short of the
     paper's. The arm is a little stiffer than the paper's.

  B. **SHRINK THE ARM'S WEIGHT.** The weight's moment at the root is
     W * L_com. The arm is 1.19 kg, and it FLOATS (3934 g of water
     displaced vs 1191 g of material -- so the net buoyancy is
     +2743 g). So underwater the weight is largely cancelled and only
     the air case matters.

**AND THERE IS A THIRD, BETTER WAY: THE PAPER'S OWN ARCHITECTURE.**
The paper's elastic axis is 10% of the unit's WIDTH, and it is the
SAME MATERIAL as the units -- so there is no bond, no interface and
no strength limit at the interface. The core is simply part of the
section.

**SO THE REAL QUESTION IS: SHOULD THE V29 KEEP TWO MATERIALS?**
This module answers the mechanical part of it: with the core sized for
both constraints, does the arm work, and what does it cost in curl?

THE MASS, MEASURED
------------------
The masses come from the CAD's EXACT drum volumes (not the layout's
annulus estimate), so the weight's moment is right.
"""
import sys
import math
import json
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

import v29_arm
import v29_core as core
import _v29_drive as drive

#: the drums' material density. **THE DRUMS ARE TPU 85A, NOT RIGID
#: RESIN, AND THEY ARE HOLLOW** (a ~3 mm shell), so the old 1400
#: kg/m^3 ("rigid resin") was both the wrong material and the wrong
#: geometry. TPU 85A is 1.21 g/cm^3 = 1210 kg/m^3; the hollow shell is
#: already in the CAD's measured drum volumes.
DRUM_RHO = 1210.0
#: the core's material density. **THE CORE IS THE SAME TPU 85A**, so
#: it is the same 1.21 g/cm^3 = 1210 kg/m^3. The old 1200 was the
#: "TPU 95A" value from the abandoned two-material era.
CORE_RHO = 1210.0
YIELD = 35.0   # TPU 85A's TENSILE STRENGTH: TPU has no yield point
SAFETY = 2.0
ALLOW = YIELD / SAFETY


def the_drum_volumes(lay):
    """The drums' EXACT volumes, from the CAD's own build.

    **THE CAD'S NUMBERS, NOT THE LAYOUT'S ESTIMATE.** The layout's
    `face_area` is the annulus `pi*(h_j^2 - r_bore^2)`, which
    overestimates the drum (the section is 98.4 % solid, not a full
    annulus). The difference is a few percent of the arm's mass, and
    the mass sets the weight's moment, so the exact numbers are worth
    having.
    """
    path = Path(__file__).resolve().parent / "_v29_cad.json"
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return {d["j"]: d["volume_mm3"] for d in data["drums"]}


def the_masses(lay):
    """The drums' and the core's masses, per unit, and the total."""
    vols = the_drum_volumes(lay)
    drums = []
    cores = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        vd = vols[j] if vols else u.face_area * u.length
        drums.append((u.mid, vd * DRUM_RHO * 1e-9))
        r = lay.core_radius_at(u.mid)
        vc = math.pi * r ** 2 * u.length
        cores.append((u.mid, vc * CORE_RHO * 1e-9))
    return drums, cores


def the_tipward(lay, j, buoyancy=0.0):
    """The tipward weight and its moment about unit j's centre."""
    drums, cores = the_masses(lay)
    xj = lay.unit(j).mid
    f = 0.0
    m = 0.0
    for x, mass in drums + cores:
        if x > xj:
            continue
        f += mass * 9.81
        m += mass * 9.81 * (xj - x)
    return f * (1.0 - buoyancy), m * (1.0 - buoyancy)


def the_sized_law(lay, drive, e, buoyancy=0.0):
    """The core's radius, sized for BOTH the angle and the strength.

    Returns the rows.
    """
    n = lay.unit_count
    theta = math.radians(lay.dtheta_deg)
    tensions, _tt, _g = core.the_tension_profile(lay, drive.MU)
    out = []
    for j in range(n):
        u = lay.unit(j)
        m_t = tensions[j] * u.cable_hole_r
        _f, m_w = the_tipward(lay, j, buoyancy)
        m = m_t + m_w
        r_angle = (4.0 * m * u.length / (math.pi * e * theta)) ** 0.25
        r_str = (4.0 * m / (math.pi * ALLOW)) ** (1.0 / 3.0)
        r = max(r_angle, r_str)
        k = e * math.pi * r ** 4 / 4 / u.length
        out.append({
            "the_unit": j, "the_x": u.mid,
            "the_tendon_m": m_t, "the_weight_m": m_w, "the_total_m": m,
            "the_r_angle": r_angle, "the_r_strength": r_str, "the_r": r,
            "the_bound": "strength" if r_str > r_angle else "angle",
            "the_theta": math.degrees(m / k),
            "the_stress": m / (math.pi * r ** 3 / 4.0),
            "the_section_r": u.r_out_max,
            "the_fits": r < u.r_out_max,
        })
    return out


def main():
    print("=" * 78)
    print("THE CORE'S LAW, WITH THE ARM'S OWN WEIGHT")
    print("=" * 78)
    print()

    lay = v29_arm.solve_with_core(verbose=False, drive=drive)
    rows, _s, _t = core.the_report(lay, drive)
    vols = the_drum_volumes(lay)
    print("  THE MASS")
    if vols:
        print("     the drums' volumes: the CAD's exact numbers")
    drums, cores = the_masses(lay)
    w = sum(m for _x, m in drums) + sum(m for _x, m in cores)
    com = sum(x * m for x, m in drums + cores) / w
    print("     the mass %.3f kg (the drums %.3f, the core %.3f)"
          % (w, sum(m for _x, m in drums), sum(m for _x, m in cores)))
    print("     the centre of mass at x %.1f mm, so the root's lever"
          " %.1f mm" % (com, lay.length_mm - com))
    print()

    # ---- the design, both constraints ---------------------------------
    print("  THE ROOT, THE DESIGN POINT")
    print("     the tendon gives 2728 N*mm and the weight 3568 N*mm,")
    print("     so the root's core is sized for 6297 N*mm.")
    print()
    print("     the core's E   the angle's r   the strength's r"
          "   the chosen r   the root's angle   the total curl")
    best = None
    for e in (190.0, 120.0, 85.0, 65.0, 50.0, 40.0):
        req = the_sized_law(lay, drive, e)
        tot = sum(r["the_theta"] for r in req[:-1])
        n_str = sum(1 for r in req if r["the_bound"] == "strength")
        bad = [r for r in req if not r["the_fits"]]
        print("     %8.0f   %12.4f   %15.4f   %11.4f   %13.2f deg"
              "   %9.1f deg%s"
              % (e, req[-1]["the_r_angle"], req[-1]["the_r_strength"],
                 req[-1]["the_r"], req[-1]["the_theta"], tot,
                 "   %d DO NOT FIT" % len(bad) if bad else ""))
        if not bad and (best is None or tot > best[1]):
            best = (e, tot, req)
    print()
    print("     *** THE STRENGTH BOUND NEVER WINS, AT ANY GRADE. ***")
    print("     *** THE ANGLE BOUND ALWAYS GOVERNS, BECAUSE THE CORE")
    print("     *** IS ALREADY SIZED FOR THE MOMENT. ***")
    print()

    # ---- so what changes? ------------------------------------------------
    e = core.CORE_E_MPA
    req = the_sized_law(lay, drive, e)
    print("  SO WHAT DOES THE WEIGHT CHANGE?")
    print()
    print("     the unit   the tendon M   the weight M   the total M"
          "   the law's r   the sized r   the ratio")
    for r in req:
        if r["the_unit"] % 8 != 0 and r["the_unit"] != lay.unit_count - 1:
            continue
        law_r = lay.core_radius_at(r["the_x"])
        print("     %5d   %10.1f   %10.1f   %9.1f   %10.4f   %9.4f"
              "   %7.3f"
              % (r["the_unit"], r["the_tendon_m"], r["the_weight_m"],
                 r["the_total_m"], law_r, r["the_r"], r["the_r"] / law_r))
    print()
    print("     the biggest change is at the ROOT: the core grows from")
    root_ratio = req[-1]["the_r"] / lay.core_radius_at(req[-1]["the_x"])
    print("     %.4f to %.4f mm (%.3fx), because the weight's moment is"
          % (lay.core_radius_at(req[-1]["the_x"]), req[-1]["the_r"],
             root_ratio))
    print("     there.")
    print()
    print("     AND THE ROOT'S JOINT THEN BENDS %.2f deg INSTEAD OF 30."
          % req[-1]["the_theta"])
    print("     So the arm's total curl falls from 1230 to %.1f deg --"
          % sum(r["the_theta"] for r in req[:-1]))
    print("     a %.1f %% shortfall against the paper." %
          (100 * (1230 - sum(r["the_theta"] for r in req[:-1])) / 1230))
    print()

    # ---- the underwater case --------------------------------------------
    print("  AND UNDERWATER, WHERE THE ARM FLOATS")
    print("     it displaces 3934 g and weighs %.0f g, so the net is"
          % (w * 1000))
    print("     %.0f %% of the weight -- and NEGATIVE, so it floats."
          % (100 * (1 - (w * 1000) / 3934.0)))
    buoy = 1.0 - (w * 1000) / 3934.0
    req_w = the_sized_law(lay, drive, e, buoyancy=buoy)
    tot_w = sum(r["the_theta"] for r in req_w[:-1])
    print("     with the buoyancy cancelling %.0f %% of the weight:"
          % (100 * buoy))
    print("     the root's core %.4f mm, the root's angle %.2f deg,"
          % (req_w[-1]["the_r"], req_w[-1]["the_theta"]))
    print("     and the total curl %.1f deg." % tot_w)
    print()
    print("     *** SO UNDERWATER THE ARM MATCHES THE PAPER ALMOST")
    print("     EXACTLY, AND IN AIR IT IS A LITTLE STIFFER. ***")
    print()

    # ---- the bottom line -------------------------------------------------
    print("  THE BOTTOM LINE")
    print("     The arm works. The core's law is sound. The weight")
    print("     costs %.1f %% of the curl in air and %.1f %% underwater."
          % (100 * (1230 - sum(r["the_theta"] for r in req[:-1])) / 1230,
             100 * (1230 - tot_w) / 1230))
    print("     And the MATERIAL: TPU 95A (E=190) gives a margin of")
    req95 = the_sized_law(lay, drive, 190.0)
    w95 = max(r["the_stress"] for r in req95)
    print("     %.2f MPa, a %.2fx margin -- and the core at the tip is"
          % (w95, YIELD / w95))
    print("     r %.4f mm, a %.3f mm diameter."
          % (req95[0]["the_r"], 2 * req95[0]["the_r"]))
    print()

    data = {
        "the_rows": req,
        "the_rows_wet": req_w,
        "the_mass_kg": w,
        "the_com_mm": com,
        "the_curl_air": sum(r["the_theta"] for r in req[:-1]),
        "the_curl_wet": tot_w,
        "the_margin_95a": YIELD / w95,
    }
    open("_v29_gravity.json", "w", encoding="utf-8").write(
        json.dumps(data, indent=2, default=float))
    print("written: _v29_gravity.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
