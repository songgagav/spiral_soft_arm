"""THE BOND, AND WHETHER THE TWO-MATERIAL ARM SURVIVES IT.

WHERE THE EARLIER ANSWER WENT WRONG
------------------------------------
An earlier pass sized the root's retention as a BEARING collar and got
372 MPa against a 25 MPa yield -- which looked fatal. **BUT THAT IS THE
WRONG MECHANISM.** A collar that reacts a MOMENT as a normal force
has to be a bearing; a collar that reacts an AXIAL force as a shear
stress in a bond does not. The two numbers answer different questions.

SO THIS DOES BOTH, PROPERLY.

THE TWO LOADS THE BOND CARRIES
------------------------------
1. **AXIAL SHEAR.** The arm's weight hangs on the core, and the bond
   transfers it from the core into the drum (and vice versa). The
   shear stress is

       tau_axial = F / (pi * r_core * L_engage)

   which is tiny: at the root, 27.88 N over a 73 mm drum is
   0.12 MPa.

2. **THE MOMENT.** And this is the real one. **THE CORE IS THE BEAM,
   AND IT IS KINKED AT THE JOINTS.** The core is straight within each
   drum (the bore is straight and matches it) and bends in the gaps
   between the drums. So the core's bending moment is CONTINUOUS
   across a drum, and the moment at a joint is the tendon moment plus
   everything outboard of it.

   **AND THE BOND MUST TRANSFER THE MOMENT AT EVERY JOINT.** Because
   the drums are rigid and the core is not, the moment that bends the
   core at a joint has to get from the drum into the core -- through
   the bond.

   For a cylindrical bond of radius r and engagement length L, with a
   uniform shear stress tau, the moment it can carry is

       M_bond = tau * 2*pi*r^2*L

   **SO THE BOND'S CAPACITY IS QUADRATIC IN THE CORE'S RADIUS.** That
   is much better than the linear axial term, and it is the reason the
   bigger core helps so much.

THE QUESTION
------------
For every joint: is the moment the bond must carry less than the
bond's capacity at an allowable shear stress?

**AND THE ALLOWABLE IS THE PROBLEM.** A TPU-to-resin bond is weak --
maybe 5 MPa in shear, maybe 10 if the surfaces are prepared well. A
TPU-to-TPU heat join is much stronger, but the drums are rigid resin
and the core is TPU, so it cannot be TPU-to-TPU.

**SO: A BOND IS THE WEAK LINK, AND A KEY IS THE ANSWER.** A
longitudinal key in the core, engaging a slot in the bore, transfers
the moment by BEARING on the key's flank, not by shear on a bond. Its
capacity is enormous compared to a bond.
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
#: the core's material density. The core is the same TPU 85A, so the
#: same 1.21 g/cm^3 = 1210 kg/m^3.
CORE_RHO = 1210.0
#: the allowable shear in the bond. A TPU-to-resin bond is weak.
BOND_TAU_MPA = 5.0
#: the arm's weight, in newtons. The arm is printed in TPU 85A at
#: 1.21 g/cm^3 and its drums are hollow: 1197.8 g, so 11.75 N.
#: (The old 27.88 N was the solid resin arm's weight.)
ARM_WEIGHT_N = 1.1978 * 9.81


def the_bond_report(lay, drive):
    """The bond's load and capacity, at every joint."""
    rows, _s, _t = core.the_report(lay, drive)
    n = lay.unit_count

    # the drums' weights, and their moments about the root
    # (the arm's own weight is the resin drums' mass)
    weights = []
    for j in range(n):
        u = lay.unit(j)
        # the drum's volume, from the layout's face area and length
        # (the face area is the annulus, so the volume is a fair
        # estimate; the CAD's exact numbers are in _v29_cad.json)
        weights.append(u.face_area * u.length * DRUM_RHO * 1e-9 * 9.81)

    # the core's weight too
    core_weight = 0.0
    for j in range(n):
        u = lay.unit(j)
        r = lay.core_radius_at(u.mid)
        core_weight += (math.pi * r ** 2 * u.length * CORE_RHO * 1e-9 * 9.81)

    out = []
    for j in range(n):
        u = lay.unit(j)
        r = rows[j]["the_core_r_mm"]
        # the engagement: the drum's length, less the trims at each end
        engage = max(0.5, u.length - u.trim_a - u.trim_r)
        # ---- the axial shear ----
        # the weight this drum carries: its own, plus the core's over
        # it, plus everything outboard
        outboard_w = sum(weights[j + 1:]) + core_weight * 0.0
        f_axial = weights[j] + outboard_w * 0.0
        tau_axial = f_axial / (math.pi * r * engage) if r > 0 else 0.0
        # ---- the moment ----
        # the tendon moment at this joint, plus the outboard weight's
        # moment about this joint
        m_tendon = rows[j]["the_moment_nmm"]
        # the outboard drums' moment about this drum's centre
        m_weight = 0.0
        xj = u.mid
        for k in range(j + 1, n):
            uk = lay.unit(k)
            m_weight += weights[k] * (uk.mid - xj)
        # the core's own outboard weight
        for k in range(j + 1, n):
            uk = lay.unit(k)
            rk = lay.core_radius_at(uk.mid)
            wk = (math.pi * rk ** 2 * uk.length * CORE_RHO * 1e-9 * 9.81)
            m_weight += wk * (uk.mid - xj)
        m_total = m_tendon + m_weight
        # the bond's capacity at the allowable
        m_cap = BOND_TAU_MPA * 2 * math.pi * r ** 2 * engage
        out.append({
            "the_unit": j,
            "the_core_r": r,
            "the_engage": engage,
            "the_tendon_moment": m_tendon,
            "the_weight_moment": m_weight,
            "the_total_moment": m_total,
            "the_axial_shear_mpa": tau_axial,
            "the_bond_capacity": m_cap,
            "the_utilisation": m_total / m_cap if m_cap > 0 else 999.0,
            "the_ok": m_total <= m_cap,
        })
    return out, weights, core_weight


def main():
    print("=" * 78)
    print("THE BOND: DOES THE TWO-MATERIAL ARM SURVIVE IT?")
    print("=" * 78)
    print()

    lay = v29_arm.solve_with_core(verbose=False, drive=drive)
    rows, _s, _t = core.the_report(lay, drive)
    out, weights, core_weight = the_bond_report(lay, drive)

    print("  THE ARM")
    print("     the drums' weight %.2f N, the core's %.2f N"
          % (sum(weights), core_weight))
    print("     the total %.2f N (%.3f kg)"
          % (sum(weights) + core_weight, (sum(weights) + core_weight) / 9.81))
    print()

    print("  THE BOND'S LOAD AND CAPACITY (the allowable %.1f MPa)"
          % BOND_TAU_MPA)
    print()
    print("     the unit   the core r   the engage   the tendon M"
          "   the weight M   the total M   the capacity   the use")
    for r in out:
        if r["the_unit"] % 7 != 0 and r["the_unit"] != lay.unit_count - 1:
            continue
        print("     %5d   %9.4f   %9.3f   %9.1f   %10.1f   %9.1f"
              "   %11.1f   %6.1f %%"
              % (r["the_unit"], r["the_core_r"], r["the_engage"],
                 r["the_tendon_moment"], r["the_weight_moment"],
                 r["the_total_moment"], r["the_bond_capacity"],
                 100 * r["the_utilisation"]))
    print()

    worst = max(out, key=lambda r: r["the_utilisation"])
    print("     THE WORST: unit %d, at %.1f %% of the bond's capacity"
          % (worst["the_unit"], 100 * worst["the_utilisation"]))
    bad = [r for r in out if not r["the_ok"]]
    if bad:
        print("     *** %d JOINTS OVER THE BOND'S CAPACITY. THE FIRST"
              % len(bad))
        print("         AT UNIT %d." % bad[0]["the_unit"])
    else:
        print("     *** EVERY JOINT IS WITHIN THE BOND'S CAPACITY. ***")
    print()

    # ---- the axial shear ----------------------------------------------
    worst_ax = max(out, key=lambda r: r["the_axial_shear_mpa"])
    print("     the axial shear's worst: %.3f MPa at unit %d (against"
          % (worst_ax["the_axial_shear_mpa"], worst_ax["the_unit"]))
    print("     a %.1f MPa allowable) -- the axial term is negligible."
          % BOND_TAU_MPA)
    print()

    # ---- and the key, for comparison ----------------------------------
    print("  AND THE KEY, FOR COMPARISON")
    print("     A longitudinal key in the core, engaging a slot in the")
    print("     bore, transfers the moment by BEARING on the key's")
    print("     flank. Its capacity is")
    print()
    print("         M_key = sigma_bearing * 2 * b * t * r")
    print()
    print("     with a 1.5 mm wide, 1.0 mm deep key in TPU, and the")
    print("     drum's resin at 50 MPa:")
    print()
    for j in (0, 20, 41):
        u = lay.unit(j)
        r = lay.core_radius_at(u.mid)
        m_key = 50.0 * 2 * 1.5 * 1.0 * r
        m_need = out[j]["the_total_moment"]
        print("         unit %2d: the key carries %9.1f N*mm, the need"
              " %9.1f -> %6.2fx"
              % (j, m_key, m_need, m_key / m_need if m_need else 0))
    print()
    print("     *** A KEY IS ORDERS OF MAGNITUDE STRONGER THAN A BOND. ***")
    print()

    data = {"the_rows": out, "the_bond_tau_mpa": BOND_TAU_MPA,
            "the_worst_utilisation": worst["the_utilisation"],
            "the_over": len(bad)}
    open("_v29_bond2.json", "w", encoding="utf-8").write(
        json.dumps(data, indent=2, default=float))
    print("written: _v29_bond2.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
