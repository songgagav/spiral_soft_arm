"""THE CORE'S LAW, WITH THE WEIGHT: THE CORRECT FIXED POINT.

THE FORMULATION IS WRONG IN THE FIRST ATTEMPT. HERE IS WHY.
----------------------------------------------------------
The old law was `r_j = (4 T_j a_j L_j / (pi E theta))^(1/4)` and then
a single SCALE was applied to fix the total curl. That worked because
the law is SELF-SIMILAR: scaling every radius by s scales every
moment by 1/s^4, so one scale fixes the total.

**THE WEIGHT BREAKS THE SELF-SIMILARITY.** The core's own mass and
the drums' masses depend on the radii, so the weight's moment is not
proportional to the radius. So the "scale" trick cannot be used.

**THE RIGHT FORMULATION: SPECIFY THE ANGLE, NOT THE TOTAL.**
    r_j = (4 M_j L_j / (pi E theta))^(1/4),   theta = 30 deg
with M_j = the tendon's moment + the weight's moment.

Then every joint bends EXACTLY 30 degrees, and since there are 41
joints, **the total curl is 41 x 30 = 1230 degrees BY CONSTRUCTION.**
The paper's number is not a constraint to be solved for -- it is the
ARITHMETIC of the design.

AND THE FIXED POINT IS JUST THE LAYOUT'S OWN:
    the core's radii -> the bores -> the drums' volumes -> the masses
    -> the weight's moments -> the core's radii -> ...

**AND THE MASS MODEL.** The layout's `face_area` is a full annulus,
but the real section is 98.4 % solid and non-convex, so the annulus
OVERESTIMATES the drum's volume by about 2x. So the masses come from
the CAD's EXACT measured volumes, corrected for the bore's change.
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
WATER_RHO = 1.0e-3      # g/mm^3
YIELD = 25.0             # TPU 95A's yield, MPa
THETA = math.radians(30.0)


def the_cad():
    """The CAD's measured drum volumes and bores."""
    p = Path(__file__).resolve().parent / "_v29_cad.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    return {d["j"]: d for d in data["drums"]}


def the_drum_volume(j, u, r_core, cad):
    """The drum j's volume, for the current core's radius.

    **THE CAD's MEASURED VOLUME, CORRECTED FOR THE BORE.** The bore
    is a cylinder of radius (r_core + 0.02) through the drum, so when
    the core's radius changes by dr, the drum's volume changes by
    -pi*(rb_new^2 - rb_old^2)*L.
    """
    d = cad[j]
    v0 = d["volume_mm3"]
    rb0 = d["r_bore"]
    rb1 = r_core + 0.02
    if rb1 <= rb0:
        return v0
    return v0 - math.pi * (rb1 ** 2 - rb0 ** 2) * u.length


def the_masses(lay, cad, rho_drum, rho_core):
    """(x, mass) for every drum and the core."""
    out = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        r = lay.core_radius_at(u.mid)
        v = the_drum_volume(j, u, r, cad)
        out.append((u.mid, v * rho_drum * 1e-9))
        out.append((u.mid, math.pi * r ** 2 * u.length * rho_core * 1e-9))
    return out


def the_weight_moment(lay, j, masses):
    """The TIPWARD weight's moment about unit j's centre, in N*mm."""
    xj = lay.unit(j).mid
    m = 0.0
    for x, mass in masses:
        if x > xj:
            continue
        m += mass * 9.81 * (xj - x)
    return m


def the_law_factory(lay, drive, e, cad, rho_drum, rho_core):
    """The core's law: sized for the TOTAL moment at every joint."""
    n = lay.unit_count
    tensions, _tt, _g = core.the_tension_profile(lay, drive.MU)

    def law(lengths, hole_rs=None):
        if hole_rs is None:
            hole_rs = [lay.unit(j).cable_hole_r for j in range(n)]
        out = []
        for j in range(n):
            u = lay.unit(j)
            r_now = lay.core_radius_at(u.mid)
            # the masses, at the CURRENT radii, with the drum's volume
            # corrected for the bore
            masses = []
            for k in range(n):
                uk = lay.unit(k)
                rk = lay.core_radius_at(uk.mid)
                v = the_drum_volume(k, uk, rk, cad)
                masses.append((uk.mid, v * rho_drum * 1e-9))
                masses.append((uk.mid,
                               math.pi * rk ** 2 * uk.length
                               * rho_core * 1e-9))
            m = tensions[j] * hole_rs[j] + the_weight_moment(lay, j, masses)
            out.append((4.0 * m * lengths[j] / (math.pi * e * THETA)) ** 0.25)
        return out

    return law


def solve_the_weight(lay, drive, e, rho_drum=DRUM_RHO, rho_core=CORE_RHO,
                     iters=25, tol=1e-8):
    """The coupled fixed point."""
    cad = the_cad()
    for _ in range(iters):
        law = the_law_factory(lay, drive, e, cad, rho_drum, rho_core)
        new = v29_arm.solve(verbose=False, core_law=law)
        moved = max(abs(new.core_radius_at(a.mid)
                         - lay.core_radius_at(b.mid))
                    for a, b in zip(new.units, lay.units))
        lay = new
        if moved < tol:
            break
    return lay


def the_rows(lay, drive, e, cad, rho_drum, rho_core, buoy=0.0):
    n = lay.unit_count
    tensions, _tt, _g = core.the_tension_profile(lay, drive.MU)
    masses = the_masses(lay, cad, rho_drum, rho_core)
    rows = []
    for j in range(n):
        u = lay.unit(j)
        r = lay.core_radius_at(u.mid)
        m_t = tensions[j] * u.cable_hole_r
        m_w = the_weight_moment(lay, j, masses) * (1.0 - buoy)
        m = m_t + m_w
        k = e * math.pi * r ** 4 / 4 / u.length
        rows.append({
            "the_unit": j, "the_x": u.mid, "the_length": u.length,
            "the_tendon_m": m_t, "the_weight_m": m_w, "the_total_m": m,
            "the_core_r": r,
            "the_angle": math.degrees(m / k),
            "the_stress": m / (math.pi * r ** 3 / 4.0),
            "the_section_r": u.r_out_max,
            "the_bore_fits": (r + 0.02) < u.r_out_max,
            "the_wall": u.r_out_max - r - 0.02,
        })
    return rows, masses


def main():
    print("=" * 78)
    print("THE CORE'S LAW, WITH THE WEIGHT: SPECIFY THE ANGLE")
    print("=" * 78)
    print()

    lay = v29_arm.solve_with_core(verbose=False, drive=drive)
    cad = the_cad()
    print("  THE LAW, WITHOUT THE WEIGHT (for the comparison)")
    rows0, _m = the_rows(lay, drive, 190.0, cad, DRUM_RHO, CORE_RHO)
    print("     the total curl %.4f deg over %d joints"
          % (sum(r["the_angle"] for r in rows0[:-1]), len(rows0) - 1))
    print("     the root's angle %.4f deg (the paper's 30)"
          % rows0[-1]["the_angle"])
    print("     the root's stress %.2f MPa" % rows0[-1]["the_stress"])
    print("     the tip's core r %.4f, the root's r %.4f"
          % (rows0[0]["the_core_r"], rows0[-1]["the_core_r"]))
    print()

    print("  *** THE FIXED POINT: EVERY JOINT AT EXACTLY 30 deg ***")
    print()
    lay2 = solve_the_weight(lay, drive, 190.0)
    rows, masses = the_rows(lay2, drive, 190.0, cad, DRUM_RHO, CORE_RHO)
    tot = sum(r["the_angle"] for r in rows[:-1])
    print("     the unit   the x      the tendon M   the weight M"
          "   the total M   the core r   the angle   the stress"
          "   the wall")
    for r in rows:
        if r["the_unit"] % 7 != 0 and r["the_unit"] != len(rows) - 1:
            continue
        print("     %5d   %7.2f   %10.1f   %10.1f   %9.1f   %9.4f"
              "   %7.3f   %7.2f   %7.3f"
              % (r["the_unit"], r["the_x"], r["the_tendon_m"],
                 r["the_weight_m"], r["the_total_m"], r["the_core_r"],
                 r["the_angle"], r["the_stress"], r["the_wall"]))
    print()
    print("     the total curl: %.4f deg  (41 joints x 30 deg = 1230)"
          % tot)
    print("     the span: %.4f mm" % lay2.length_mm)
    worst = max(r["the_stress"] for r in rows)
    print("     the worst stress %.2f MPa, a %.2fx margin on %.0f MPa"
          % (worst, YIELD / worst, YIELD))
    print("     the tip's core r %.4f (a %.3f mm bore), the wall %.4f"
          % (rows[0]["the_core_r"], 2 * (rows[0]["the_core_r"] + 0.02),
             rows[0]["the_wall"]))
    print("     the root's core r %.4f, the section r %.4f, the wall %.4f"
          % (rows[-1]["the_core_r"], rows[-1]["the_section_r"],
             rows[-1]["the_wall"]))
    print("     every core fits: %s" % all(r["the_bore_fits"] for r in rows))
    print()

    # ---- the sweep over the drum's density -----------------------------
    print("  THE SWEEP OVER THE DRUMS' MASS")
    print()
    print("     the drum's rho   the mass   the curl     the root's r"
          "   the worst stress   the margin")
    sweep = {}
    # the sweep starts at the as-built density (TPU 85A, 1210 kg/m^3)
    # and goes down to a very light drum.
    for rho in (1210.0, 900.0, 600.0, 400.0, 300.0, 200.0):
        l3 = solve_the_weight(lay, drive, 190.0, rho, CORE_RHO)
        r3, m3 = the_rows(l3, drive, 190.0, cad, rho, CORE_RHO)
        t3 = sum(r["the_angle"] for r in r3[:-1])
        w3 = max(r["the_stress"] for r in r3)
        mass = sum(m for _x, m in m3)
        print("     %9.0f kg/m3  %7.0f g  %8.3f deg  %9.4f  %12.2f MPa"
              "   %7.2fx"
              % (rho, mass * 1000, t3, r3[-1]["the_core_r"], w3,
                 YIELD / w3))
        sweep[rho] = {"the_mass_g": mass * 1000, "the_curl": t3,
                      "the_root_r": r3[-1]["the_core_r"],
                      "the_worst_stress": w3, "the_margin": YIELD / w3}
    print()

    # ---- underwater ------------------------------------------------------
    print("  AND UNDERWATER")
    vol = sum(the_drum_volume(j, lay2.unit(j),
                               lay2.core_radius_at(lay2.unit(j).mid), cad)
              for j in range(lay2.unit_count))
    vc = sum(math.pi * lay2.core_radius_at(u.mid) ** 2 * u.length
             for u in lay2.units)
    mass = sum(m for _x, m in masses)
    buoy = 1.0 - (mass * 1000.0) / ((vol + vc) * WATER_RHO)
    print("     the arm's volume %.0f mm^3 -> it displaces %.0f g"
          % (vol + vc, (vol + vc) * WATER_RHO))
    print("     the arm's mass %.0f g -> the buoyancy cancels %.1f %%"
          % (mass * 1000, 100 * buoy))
    rw, _mw = the_rows(lay2, drive, 190.0, cad, DRUM_RHO, CORE_RHO, buoy)
    tw = sum(r["the_angle"] for r in rw[:-1])
    ww = max(r["the_stress"] for r in rw)
    print("     the curl %.3f deg, the worst stress %.2f MPa, a %.2fx margin"
          % (tw, ww, YIELD / ww))
    print()

    data = {
        "the_rows": rows,
        "the_total_curl": tot,
        "the_worst_stress": worst,
        "the_margin": YIELD / worst,
        "the_span": lay2.length_mm,
        "the_mass_g": mass * 1000,
        "the_underwater": {"the_curl": tw, "the_stress": ww,
                           "the_buoyancy": buoy},
        "the_sweep": {str(k): v for k, v in sweep.items()},
    }
    open("_v29_weight_solve.json", "w", encoding="utf-8").write(
        json.dumps(data, indent=2, default=float))
    print("written: _v29_weight_solve.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
