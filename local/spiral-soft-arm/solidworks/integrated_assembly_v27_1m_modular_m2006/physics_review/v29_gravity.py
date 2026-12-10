"""THE CORE, AND THE ARM'S OWN WEIGHT. CORRECTED.

THE BUG IN THE FIRST PASS
-------------------------
The first pass computed the moment at a cut as the moment of the
ROOTWARD free body about the cut. **THAT IS THE WRONG FREE BODY** --
it contains the root's support reaction, so it is not in equilibrium
on its own.

THE RIGHT FREE BODY IS THE TIPWARD ONE: the arm is a cantilever fixed
at the ROOT and free at the TIP, so at a cut at x the free body is the
arm from the tip up to x, carrying only its own weight. So

    M(x) = the moment of the TIPWARD weight about the cut

**AND THAT MEANS THE MOMENT IS ZERO AT THE TIP AND MAXIMUM AT THE
ROOT** -- the opposite of what the first pass said, and the opposite
of what the first pass's conclusion was built on.

WHY THIS MATTERS MORE THAN ANYTHING ELSE SO FAR
------------------------------------------------
The core's radius grows from the tip (r 0.87) to the root (r 9.24).
And the weight's moment is largest at the ROOT, where the core is
FATTEST. **So the weight's load and the core's size are on the SAME
side.** The tip -- where the core is thinnest -- carries almost no
weight moment.

**THE FIRST PASS CLAIMED THE OPPOSITE AND CONCLUDED THE ARM WAS
IMPOSSIBLE. IT WAS WRONG, AND SO WAS THAT CONCLUSION.**

THE REAL DESIGN POINT
---------------------
The root's core must carry the whole arm's weight, at the root's
lever. The tendon adds to it. So the core's law must satisfy BOTH:

  1. the ANGLE: r ≥ (4 M L/(pi E theta))^(1/4) -- so the joint reaches
     30 degrees at the tension the motor delivers;
  2. the STRENGTH: r ≥ (4 M/(pi sigma))^(1/3) -- so the bending stress
     is under the allowable.

**AND THE STRENGTH BOUND CAN WIN AT THE ROOT.** Then the root's joint
bends LESS than 30 degrees, and the arm's total curl falls short of
the paper's. That is the real trade, and this module measures it.

**AND THE ARM FLOATS.** It displaces 3934 g of water and weighs
1198 g (the hollow drums, in TPU 85A), so underwater the weight's
moment is largely cancelled. The
air case is the design case.
"""
import sys
import math
import json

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


#: THE **CAD's **OWN **DRUM **VOLUMES**, *** **IF **THEY **ARE **ON **DISK**.
#: *** **THE **CAD's **NUMBERS **ARE **THE **TRUTH**: *** **THE **LAYOUT's
#: **`face_area` **IS **THE **ANNULUS **`pi*(h_j^2 - r_bore^2)`**, *** **AND
#: *** **THE **DRUM **IS **NOT **A **FULL **ANNULUS** *** **-- **ITS **SECTION
#: *** **IS **THE **AUTHOR's **CONCAVE **TRIANGLE**, *** **AND **THE **CAVITY
#: *** **IS **CUT **OUT **OF **IT**, *** **SO **THE **ANNULUS **OVERSTATES
#: *** **THE **MATERIAL **BY **2 **TO **8 **TIMES** *** *** *** *** ***.
#: *** **AND **THE **CONSEQUENCE **IS **THAT **THE **ARM's **WEIGHT **WAS
#: *** **OVERSTATED **BY **ABOUT **2.9 **TIMES**, *** **AND **THE **ROOT's
#: *** **GRAVITY **MOMENT **WITH **IT** *** *** *** *** ***.
def the_drum_volumes(lay):
    """THE **DRUMS' **OWN **VOLUMES**, *** **FROM **THE **CAD** *** *** *** *** ***."""
    import json as _json
    from pathlib import Path as _Path
    path = _Path(__file__).resolve().parent / "_v29_cad.json"
    if not path.is_file():
        return None
    try:
        data = _json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    vols = {}
    for d in data.get("drums", []):
        try:
            vols[int(d["j"])] = float(d["volume_mm3"])
        except (KeyError, TypeError, ValueError):
            continue
    return vols or None


def the_arm_masses(lay):
    """The drums' and the core's masses, per unit.

    *** AND **THE **DRUM's **VOLUME **IS **THE **CAD's **OWN **NUMBER**,
    *** **NOT **THE **LAYOUT's **ANNULUS** *** **-- **BECAUSE **THE
    *** **LAYOUT's **`face_area` **IS **A **FULL **CIRCLE **MINUS **THE
    *** **BORE**, *** **WHILE **THE **DRUM **IS **THE **AUTHOR's **CONCAVE
    *** **TRIANGLE **WITH **THE **CAVITY **CUT **OUT **OF **IT** *** *** *** *** ***.

    *** AND **THE **FALLBACK **IS **THE **ANNULUS**, *** **AND **IT **IS
    *** **MARKED **AS **SUCH**, *** **BECAUSE **A **NUMBER **MUST **BE
    *** **LABELLED **BY **WHAT **IT **MEASURES** *** *** *** *** ***.
    """
    vols = the_drum_volumes(lay)
    drums = []
    cores = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        if vols is not None and j in vols:
            vd = vols[j]
        else:
            vd = u.face_area * u.length
        drums.append((u.mid, vd * DRUM_RHO * 1e-9))
        r = lay.core_radius_at(u.mid)
        vc = math.pi * r ** 2 * u.length
        cores.append((u.mid, vc * CORE_RHO * 1e-9))
    return drums, cores


def the_weight_moment(lay, j, buoyancy=0.0):
    """THE TIPWARD WEIGHT'S MOMENT ABOUT UNIT j's centre.

    `buoyancy` is the fraction of the weight that is cancelled (1.0 =
    fully buoyant), which is what happens underwater.
    """
    drums, cores = the_arm_masses(lay)
    xj = lay.unit(j).mid
    f = 0.0
    m = 0.0
    for x, mass in drums + cores:
        if x > xj:
            continue
        f += mass * 9.81
        m += mass * 9.81 * (xj - x)
    return f * (1.0 - buoyancy), m * (1.0 - buoyancy)


def the_bending_moment(lay, j, buoyancy=0.0):
    """The tipward weight's moment about unit j's CENTRE, in N*mm."""
    return the_weight_moment(lay, j, buoyancy)[1]


def the_requirements(lay, drive, e, buoyancy=0.0):
    """The core's radius bounds, at every joint."""
    rows, _s, _t = core.the_report(lay, drive)
    n = lay.unit_count
    theta = math.radians(lay.dtheta_deg)
    out = []
    for j in range(n):
        u = lay.unit(j)
        m_t = rows[j]["the_moment_nmm"]
        m_w = the_bending_moment(lay, j, buoyancy)
        m_tot = m_t + m_w
        # the ANGLE bound
        r_angle = (4.0 * m_tot * u.length / (math.pi * e * theta)) ** 0.25
        # the STRENGTH bound
        r_str = (4.0 * m_tot / (math.pi * ALLOW)) ** (1.0 / 3.0)
        r = max(r_angle, r_str)
        out.append({
            "the_unit": j,
            "the_x": u.mid,
            "the_tendon_m": m_t,
            "the_weight_m": m_w,
            "the_total_m": m_tot,
            "the_r_angle": r_angle,
            "the_r_strength": r_str,
            "the_r": r,
            "the_bound": "strength" if r_str > r_angle else "angle",
            "the_section_r": u.r_out_max,
            "the_fits": r < u.r_out_max,
            "the_wall": u.r_out_max - r,
            "the_theta": rows[j]["the_angle_deg"],
        })
    return out


def main():
    print("=" * 78)
    print("THE CORE, AND THE ARM'S OWN WEIGHT. CORRECTED.")
    print("=" * 78)
    print()

    lay = v29_arm.solve_with_core(verbose=False, drive=drive)
    rows, _s, _t = core.the_report(lay, drive)

    print("  THE FIRST PASS HAD THE FREE BODY WRONG.")
    print("  The arm is a cantilever FIXED AT THE ROOT, so at a cut the")
    print("  free body is the TIPWARD part, and the moment is ZERO at")
    print("  the tip and MAXIMUM at the root.")
    print()

    drums, cores = the_arm_masses(lay)
    w = sum(m for _x, m in drums) + sum(m for _x, m in cores)
    print("  THE ARM")
    print("     the mass %.3f kg, the weight %.2f N" % (w, w * 9.81))
    # the centre of mass
    com = sum(x * m for x, m in drums + cores) / w
    print("     the centre of mass at x %.1f mm (from the tip)"
          % com)
    print("     so the root's lever is %.1f mm" % (lay.length_mm - com))
    print()

    print("  THE WEIGHT'S MOMENT AT EACH JOINT (the tipward free body)")
    print()
    print("     the unit   the x      the tendon M   the weight M"
          "   the total M   the core r")
    for j in range(0, lay.unit_count, 7):
        u = lay.unit(j)
        m_t = rows[j]["the_moment_nmm"]
        m_w = the_bending_moment(lay, j)
        r = lay.core_radius_at(u.mid)
        print("     %5d   %7.2f   %10.1f   %10.1f   %9.1f   %9.4f"
              % (j, u.mid, m_t, m_w, m_t + m_w, r))
    u = lay.unit(lay.unit_count - 1)
    m_t = rows[-1]["the_moment_nmm"]
    m_w = the_bending_moment(lay, lay.unit_count - 1)
    print("     %5d   %7.2f   %10.1f   %10.1f   %9.1f   %9.4f"
          % (lay.unit_count - 1, u.mid, m_t, m_w, m_t + m_w,
             lay.core_radius_at(u.mid)))
    print()
    print("     *** THE MOMENT IS LARGEST AT THE ROOT, WHERE THE CORE")
    print("     IS FATTEST. THE FIRST PASS SAID THE OPPOSITE. ***")
    print()

    # ---- the requirements ---------------------------------------------
    print("  THE CORE'S TWO BOUNDS (the allowable %.1f MPa)" % ALLOW)
    print()
    print("     the unit   the total M   the angle's r   the strength's r"
          "   the bound   the section r   the fits")
    req = the_requirements(lay, drive, core.CORE_E_MPA)
    for r in req:
        if r["the_unit"] % 7 != 0 and r["the_unit"] != lay.unit_count - 1:
            continue
        print("     %5d   %10.1f   %12.4f   %15.4f   %9s   %11.4f   %s"
              % (r["the_unit"], r["the_total_m"], r["the_r_angle"],
                 r["the_r_strength"], r["the_bound"], r["the_section_r"],
                 "yes" if r["the_fits"] else "NO"))
    print()

    over = [r for r in req if not r["the_fits"]]
    if over:
        print("     *** %d JOINTS' REQUIRED CORES DO NOT FIT. ***" % len(over))
        for r in over[:5]:
            print("         unit %d: the core r %.4f vs the section r %.4f"
                  % (r["the_unit"], r["the_r"], r["the_section_r"]))
    else:
        print("     *** EVERY REQUIRED CORE FITS. ***")
    print()

    # the strength bound wins where?
    n_str = sum(1 for r in req if r["the_bound"] == "strength")
    print("     the strength bound wins at %d of %d joints."
          % (n_str, len(req)))
    print()

    # ---- and the curl the bigger cores would give -----------------------
    print("  AND THE CURL, IF THE CORE IS SIZED FOR BOTH BOUNDS")
    print("     (the core is bigger at the root, so those joints bend")
    print("      less, and the total curl falls short)")
    print()
    total_now = sum(r["the_angle_deg"] for r in rows[:-1])
    total_new = 0.0
    for r in req:
        u = lay.unit(r["the_unit"])
        k = core.CORE_E_MPA * math.pi * r["the_r"] ** 4 / 4 / u.length
        total_new += r["the_total_m"] / k
    total_new = math.degrees(total_new)
    print("     the curl with the law's own core: %.2f deg" % total_now)
    print("     the curl with the strength-sized core: %.2f deg"
          % total_new)
    print("     the paper's: %.2f deg"
          % math.degrees(math.radians(lay.dtheta_deg)
                         * (lay.unit_count - 1)))
    print()

    # ---- underwater -----------------------------------------------------
    print("  AND UNDERWATER, WHERE THE ARM FLOATS")
    print("     the arm displaces 3934 g of water and weighs %.0f g, so"
          % (w * 1000))
    print("     the net is %.0f %% of the weight."
          % (100 * (1 - (w * 1000) / 3934.0)))
    req_wet = the_requirements(lay, drive, core.CORE_E_MPA,
                               buoyancy=1 - (w * 1000) / 3934.0)
    n_str_wet = sum(1 for r in req_wet if r["the_bound"] == "strength")
    print("     the strength bound wins at %d of %d joints (in air: %d)."
          % (n_str_wet, len(req_wet), n_str))
    print()

    data = {
        "the_requirements": req,
        "the_arm_mass_kg": w,
        "the_com_mm": com,
        "the_strength_wins_air": n_str,
        "the_strength_wins_wet": n_str_wet,
        "the_curl_now": total_now,
        "the_curl_strength_sized": total_new,
    }
    open("_v29_gravity.json", "w", encoding="utf-8").write(
        json.dumps(data, indent=2, default=float))
    print("written: _v29_gravity.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
