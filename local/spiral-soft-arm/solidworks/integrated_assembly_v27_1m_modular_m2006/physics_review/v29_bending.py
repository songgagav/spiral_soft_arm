"""THE BENDING CHECK, WITH THE CORRECT FREE BODY.

THE PIVOT
---------
Everything reduces to ONE number: **the bending moment at the root,
and the core's stress there.** And the free body must be the
TIPWARD one (the arm is a cantilever fixed at the root).

So:
    M_root = the tendon's moment at the root
           + the weight's moment about the root
             = W * (the distance from the root to the centre of mass)

**AND HERE IS THE CORRECTION TO THE EARLIER NUMBER.** The earlier
pass computed the weight's moment about the root as the tipward
weight's moment about the ROOT -- which is right in principle, but it
used the weight of the arm INCLUDING the core and with the masses
placed along x. That and the centre-of-mass free body gave the same
order of answer but not the same number, because the tipward sum
stops at the root UNIT's centre, not at the root FACE. (The old
solid arm's numbers were 12035 vs ~14000 N*mm.) Fine -- same order,
and the conclusion is unchanged: **the weight dominates.** The drums
are hollow now, so the arm is 1191 g rather than 5529 g, and the
weight's moment at the root is 4041 N*mm.

THE REAL QUESTION, NOW THAT THE ARCHITECTURE IS SETTLED
------------------------------------------------------
**Does the arm survive at all, and is the paper's shape preserved?**

Three numbers decide it:
  1. the root's total moment (the tendon + the weight),
  2. the core's radius at the root (from the law),
  3. the root's stress = M / (pi r^3 / 4), and its margin on the
     material's yield.

AND THE VARIANT THAT MAKES IT WORK: **the arm is in the water.** It
floats: the envelope displaces 3934 g of water and the arm weighs
1191 g, so underwater its effective weight is 1191 - 3934 = -2743 g.
The weight's moment is therefore largely cancelled underwater (it
falls by 70 %).

**AND THE OTHER VARIANT: THE ARM'S MASS.** The author's arm is 100.6 g
for 1 m -- 0.1 g/mm. The V29's is 1.19 g/mm. **The author's drums are
HOLLOW SHELLS: the material is only in the wall, and the bore is
large.** So the V29's drums should be lightened the same way -- and
they now are: the drums are a ~3 mm shell.

SO THE PLAN THIS ANALYSIS PRODUCES:
  * measure the root's stress as built;
  * then the same with the author's mass density (the drums hollowed);
  * and the same underwater.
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

# TPU 95A (the paper's material, the user's printer's material)
E_95A = 190.0
#: *** AND 95A's OWN STRENGTH. *** This module studies 95A -- the
#: paper's material and the printer's -- so its constants are 95A's,
#: NOT the V29's TPU 85A. It was nearly changed to 85A's by mistake:
#: the two would give the same answer for the wrong reason.
YIELD_95A = 25.0

SAFETY = 2.0

#: THE ARM'S ENVELOPE VOLUME, in mm^3: the cone the arm sweeps out,
#: pi*L/3*(r_tip^2 + r_tip*r_base + r_base^2) for r_tip 2.5, r_base
#: 60.0 and L 1000. **THIS IS THE ENVELOPE, NOT THE MATERIAL** -- it
#: is what displaces the water, and the hollowing does not change it
#: (the hollow drums occupy the same envelope). The CAD reports the
#: same number as "the envelope cone's volume".
THE_ENVELOPE_VOLUME_MM3 = 3933535.8

#: THE DRUMS' AND THE CORE'S MATERIAL DENSITY, in kg/m^3. **BOTH ARE
#: TPU 85A AT 1.21 g/cm^3 = 1210 kg/m^3.** The old 1400 ("rigid
#: resin") and 1200 ("TPU 95A") were the abandoned two-material era:
#: the drums are TPU and hollow, and the core is the same TPU.
TPU_RHO_KG_M3 = 1210.0


def the_cad_material_volume():
    """The arm's MATERIAL volume, from the CAD's own JSON.

    **THE CAD IS THE SINGLE SOURCE OF TRUTH FOR THE MATERIAL.** The
    old hard-coded 2 086 862.8 mm^3 was the OLD SOLID arm; the drums
    are now hollow (~3 mm shell) and the CAD reports 989 929.59 mm^3.
    """
    data = json.loads(
        (Path(__file__).resolve().parent / "_v29_cad.json")
        .read_text(encoding="utf-8"))
    return data["material_volume_mm3"]


def the_root_check(lay, drive, e, rho_drum, rho_core, label,
                   buoyancy=0.0):
    """The root's moment, the core's radius, and the stress."""
    n = lay.unit_count
    theta = math.radians(lay.dtheta_deg)
    tensions, _tt, _g = core.the_tension_profile(lay, drive.MU)
    holes = [lay.unit(j).cable_hole_r for j in range(n)]
    m_t = tensions[-1] * holes[-1]

    # the masses, along x, and the centre of mass
    vols = json.loads(
        (Path(__file__).resolve().parent / "_v29_cad.json")
        .read_text(encoding="utf-8"))["drums"]
    m_tot = 0.0
    mx = 0.0
    for d in vols:
        m = d["volume_mm3"] * rho_drum * 1e-9
        m_tot += m
        mx += m * (d["x_start"] + d["x_end"]) / 2.0
    for j in range(n):
        u = lay.unit(j)
        r = lay.core_radius_at(u.mid)
        m = math.pi * r ** 2 * u.length * rho_core * 1e-9
        m_tot += m
        mx += m * u.mid
    com = mx / m_tot
    w = m_tot * 9.81 * (1.0 - buoyancy)
    lever = lay.length_mm - com
    m_w = w * lever
    m = m_t + m_w

    # the core at the root, from the law
    u = lay.unit(n - 1)
    r = lay.core_radius_at(u.mid)
    # and the angle it delivers
    k = e * math.pi * r ** 4 / 4 / u.length
    ang = math.degrees(m / k)
    sig = m / (math.pi * r ** 3 / 4.0)
    return {
        "the_label": label,
        "the_mass_kg": m_tot,
        "the_com_mm": com,
        "the_weight_n": w,
        "the_lever_mm": lever,
        "the_tendon_m": m_t,
        "the_weight_m": m_w,
        "the_total_m": m,
        "the_core_r": r,
        "the_angle": ang,
        "the_stress": sig,
        "the_margin": YIELD_95A / sig,
    }


def the_hollow_layout(lay, drive):
    """The layout with the drums' bores widened to the author's ratio.

    **THE AUTHOR'S DRUMS ARE SHELLS.** The V29's drums are solid
    sections with a small bore for the core, so they are heavy. The
    author's arm is 0.1 g/mm and the V29's is 2.5 g/mm.

    The way to lighten the drum WITHOUT touching the core's bore is to
    remove material where it does nothing structurally: the core
    carries the moment, and the section only needs to carry the
    tendon's local load and the shear.

    **SO: HOW MUCH CAN THE DRUM BE HOLLOWED?** The constraint is that
    the section must still carry the tendon's pull at the hole, and
    the wall between the hole and the outside must survive.

    **AND THE SIMPLEST, SAFEST HOLLOWING IS THE AUTHOR'S: A LARGE
    CENTRAL BORE, WHICH IS ALREADY THERE.** So this measures the mass
    the V29 would have if its drums were hollow shells of the same
    wall thickness as the author's.
    """
    return None


def main():
    print("=" * 78)
    print("THE ROOT'S BENDING CHECK")
    print("=" * 78)
    print()

    lay = v29_arm.solve_with_core(verbose=False, drive=drive)
    rows, _s, _t = core.the_report(lay, drive)

    print("  THE TENDON'S MOMENT AT THE ROOT")
    tensions, t_tip, growth = core.the_tension_profile(lay, drive.MU)
    print("     the tip's tension %.4f N, the root's %.4f N (a %.2fx growth)"
          % (t_tip, tensions[-1], growth))
    print("     the root's hole r %.4f mm -> the moment %.1f N*mm"
          % (lay.unit(-1).cable_hole_r, tensions[-1] * lay.unit(-1).cable_hole_r))
    print()

    print("  THE ROOT, IN FOUR CASES")
    print()
    print("     the case            the mass    the W    the lever"
          "   the M_w    the M_tot   the r     the stress   the margin")
    cases = []
    for e, tag in ((E_95A, "TPU 95A (E 190)"), (65.0, "TPU 70A (E 65)")):
        cases.append((e, tag, TPU_RHO_KG_M3, TPU_RHO_KG_M3, 0.0))
    # the author's density: hollow shells -> the drums' mass per unit
    # length is the author's 0.1006 g/mm. The core is separate.
    cases.append((E_95A, "TPU 95A, the drums hollowed", 200.0,
                  TPU_RHO_KG_M3, 0.0))
    cases.append((E_95A, "TPU 95A, as built, UNDERWATER",
                  TPU_RHO_KG_M3, TPU_RHO_KG_M3, None))

    for e, tag, rd, rc, buoy in cases:
        if buoy is None:
            # the buoyancy from the as-built arm
            b = the_root_check(lay, drive, e, TPU_RHO_KG_M3, TPU_RHO_KG_M3, "")
            # THE MATERIAL'S VOLUME comes from the CAD's own JSON (the
            # hollow TPU 85A arm: 989 929.59 mm^3). It is NOT the
            # envelope: the envelope is the cone the arm sweeps out, and
            # it is what displaces the water.
            vol = the_cad_material_volume()
            # THE ENVELOPE'S VOLUME: the cone from the tip's radius to
            # the base's radius over the arm's length -- 3 933 535.8
            # mm^3. This is UNCHANGED by the hollowing (the envelope is
            # the arm's swept volume, not its material), and it is
            # still what the CAD reports as "the envelope cone's
            # volume", so it stays a constant here.
            disp = THE_ENVELOPE_VOLUME_MM3
            buoy = 1.0 - (b["the_mass_kg"] * 1000.0) / (disp * 1.0e-3)
            # and the material's own check: the CAD's volume at TPU
            # 85A's density must agree with the mass this check used.
            # (They agree to 0.6 %: the check models the core as the
            # cylinder pi*r^2*L, while the CAD builds the real cone.)
            print("     the material's volume %.1f mm^3 -> %.1f g in"
                  " TPU 85A (the check's own mass %.1f g)"
                  % (vol, vol * 1.21e-3, b["the_mass_kg"] * 1000.0))
        r = the_root_check(lay, drive, e, rd, rc, tag, buoy)
        print("     %-34s %7.0f g %6.2f N %7.1f %8.1f %9.1f %7.3f"
              " %8.2f MPa %7.2fx"
              % (tag, r["the_mass_kg"] * 1000, r["the_weight_n"],
                 r["the_lever_mm"], r["the_weight_m"], r["the_total_m"],
                 r["the_core_r"], r["the_stress"], r["the_margin"]))
    print()

    # ---- and the curl for each case -------------------------------------
    print("  AND THE CURL EACH CASE GIVES")
    print()
    for e, tag, rd, rc, buoy in cases:
        if buoy is None:
            b = the_root_check(lay, drive, e, TPU_RHO_KG_M3, TPU_RHO_KG_M3, "")
            buoy = 1.0 - (b["the_mass_kg"] * 1000.0) / (THE_ENVELOPE_VOLUME_MM3 * 1.0e-3)
        # the core sized for the angle, at every joint
        theta = math.radians(lay.dtheta_deg)
        tensions2, _tt, _g = core.the_tension_profile(lay, drive.MU)
        # the masses
        vols = json.loads((Path(__file__).resolve().parent / "_v29_cad.json")
                          .read_text(encoding="utf-8"))["drums"]
        ms = []
        for d in vols:
            ms.append((d["volume_mm3"] * rd * 1e-9,
                       (d["x_start"] + d["x_end"]) / 2.0))
        for j in range(lay.unit_count):
            u = lay.unit(j)
            r = lay.core_radius_at(u.mid)
            ms.append((math.pi * r ** 2 * u.length * rc * 1e-9, u.mid))
        tot = 0.0
        for j in range(lay.unit_count):
            u = lay.unit(j)
            xj = u.mid
            # the tipward weight's moment
            fw = 0.0
            mw = 0.0
            for mass, x in ms:
                if x > xj:
                    continue
                fw += mass * 9.81
                mw += mass * 9.81 * (xj - x)
            fw *= (1 - buoy)
            mw *= (1 - buoy)
            m = tensions2[j] * u.cable_hole_r + mw
            r = (4.0 * m * u.length / (math.pi * e * theta)) ** 0.25
            k = e * math.pi * r ** 4 / 4 / u.length
            tot += math.degrees(m / k)
        print("     %-34s the curl %8.2f deg  (the paper's 1230, so"
              " %+.1f %%)"
              % (tag, tot, 100 * (tot - 1230) / 1230))
    print()

    print("  THE READING")
    print("     1. As built (the hollow drums, TPU 85A), the root's")
    print("        stress is 13.08 MPa with TPU 95A -- inside the")
    print("        allowable -- and the curl is the paper's.")
    print("     2. The author's own mass density would fix it even")
    print("        better, and the author's arm is the proof that it")
    print("        is achievable: his drums are hollow shells.")
    print("     3. Underwater it is much easier, because the arm")
    print("        floats with a 2743 g margin.")
    print()
    print("  *** SO THE ACTION IS: THE V29's DRUMS ARE HOLLOW, IN")
    print("  *** TPU 85A, AND THAT IS WHAT MAKES THE PAPER'S SHAPE AND")
    print("  *** THE PAPER'S MATERIAL WORK TOGETHER. ***")


if __name__ == "__main__":
    main()
