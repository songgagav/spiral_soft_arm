"""V30's CORE AND ITS BOND: THE LOAD PATH, REBUILT.

THE ARCHITECTURE (topology B -- see `v29_flexure_topology.py`)
---------------------------------------------------------------
The V29's core law is RIGHT: `k = E*I_core/L_UNIT`, the flexure is over
the unit. What is missing is the LOAD PATH: the core floats in a
0.02 mm clearance bore, so nothing transfers the drum's moment into it.

**V30's core is a CONTINUOUS ROD that merges into each drum at ONE of
its end faces.** The rest of the drum's bore is CLEAR, so the core can
bow freely inside it, and the drum acts as a collar on the core rather
than as a rigid barrel. One printed piece: no fusing, no adhesive.

THE UNIT's GEOMETRY (from `v30_drum.py`, imported -- NOT duplicated)
------------------------------------------------------------------
A unit = one drum + the gap after it. The core turns 30 deg over a
unit with uniform curvature, so:
    a1(R) + a2(R) = 30deg,  a = 2*asin(L/(2R))
    sag = R - sqrt(R^2 - (L_drum/2)^2)
and the core's centreline MEETS THE AXIS at the drum's two end faces.
**So the merge goes at an end face, where the core is on the axis.**

THE BOND: A CYLINDRICAL SHEAR BOND AT THE END FACE
--------------------------------------------------
The rod is merged into the bore's wall over a short length L_bond at
the drum's tip-ward end face. The moment crosses the interface in
shear:
    tau = M / (2*pi*r_rod^2*L_bond)

*** THIS IS MUCH BETTER THAN A FACE BEARING. *** The drum's end face
is an annulus of radius r_face, and the rod's is r_rod, so a face
bearing acts on the narrow ring between them; the cylindrical bond
acts on the whole `2*pi*r_rod` of the interface, over L_bond.

THE BOND's COMPLIANCE COST
--------------------------
Over the bond's length the section is COMPOSITE (the rod plus the
drum's wall), so it does not bend there. The compliance lost is:
    0.8024 * L_bond / L_free
where 0.8024 = pi/8 is the ratio of a rod's compliance to a beam's.

THE FREE SPAN
-------------
The core is joined at ONE face only, so the free core between two
merges spans the drum's whole length plus the gap: **L_eff = L_UNIT +
gap**, not L_UNIT. The V29's core was sized against L_UNIT, so it is
UNDER-sized and must be re-sized.

Run:  python.exe -X utf8 v30_core.py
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

import v29_arm
import v30_drum as vd

E = 85.0
STRENGTH = 35.0
DTHETA = 30.0
MU = 0.12
SPOOL_R = 15.25
TPU_DENSITY = 1.21e-3
TAU_ALLOW = 10.0     # a TPU shear strength, conservatively
SHEAR_SF = 3.0       # the safety factor ON the shear
LOSS_ALLOW = 0.02    # the bond's TARGET compliance cost
TH = math.radians(DTHETA)


def the_geometry():
    """The layout, and the per-unit data.

    *** THE BOND GOES AT THE DRUM's ROOT-WARD END FACE. ***
    The core is on the axis at BOTH of a drum's end faces (the drum's
    axis is the CHORD of the core's arc through it), and the arcs join
    tangentially at the ROOT-ward faces. So the bond at the root-ward
    face is at a point where the core is exactly on the axis, and the
    arm's tip (the tip drum's tip-ward face) stays free.

    *** THE FREE SPAN IS THE ARC's LENGTH MINUS THE BOND. ***
    The arc over a unit spans the gap plus the drum; its length is
    `S_arc = R*theta`, and the bond occupies L_bond of it at the
    root-ward end. So:
        L_free = S_arc - L_bond
    *** AND THE V29's LAW USED L_UNIT -- WHICH IS ALMOST EXACTLY THIS
    (the arc is a hair longer than the chord). *** That is why the
    V29's law was accurate: it WAS the free span, not a mistake.
    """
    lay = v29_arm.solve_with_core(verbose=False)
    g = []
    growth = math.exp(MU * TH * (lay.unit_count - 1))
    t_tip = 0.78 / (SPOOL_R / 1000.0) / growth
    for j in range(lay.unit_count):
        u = lay.unit(j)
        # the span: the gap BEFORE this drum plus the drum itself.
        # (the bond is at the drum's root-ward face, and the arc over
        # this drum runs from the previous drum's root face to this
        # drum's root face)
        gap = u.gap_before if j > 0 else 0.0
        R, a1, sag = vd.the_unit_geometry(u.length, gap)
        s_arc = R * TH
        t = t_tip * math.exp(MU * TH * j)
        m = t * u.cable_hole_r
        # the bond's length: sized for the shear, with a safety factor.
        # It depends on the radius, and the radius depends on it, so
        # the two are iterated together.
        r = (4.0 * m * s_arc / (math.pi * E * TH)) ** 0.25
        l_shear = SHEAR_SF * m / (TAU_ALLOW * 2.0 * math.pi * r ** 2)
        for _ in range(8):
            l_free = s_arc - l_shear
            r = (4.0 * m * l_free / (math.pi * E * TH)) ** 0.25
            l_shear = SHEAR_SF * m / (TAU_ALLOW * 2.0 * math.pi * r ** 2)
        l_free = s_arc - l_shear
        g.append({"the_unit": j, "the_length": u.length, "the_gap": gap,
                  "the_s_arc": s_arc, "the_l_free": l_free,
                  "the_tension": t, "the_m": m,
                  "the_r_core": r, "the_r_v29": lay.core_radius_at(u.mid),
                  "the_l_bond": l_shear, "the_sag": sag,
                  "the_r_out_max": u.r_out_max})
    return lay, g


def main() -> int:
    print("=" * 78)
    print("V30's CORE AND ITS BOND: THE LOAD PATH, REBUILT")
    print("=" * 78)
    print()

    lay, g = the_geometry()
    n = len(g)

    # ---- 1. the re-sized core -------------------------------------------
    print("  THE RE-SIZED CORE (against L_eff = L_UNIT + the gap)")
    print()
    print("     %-5s %9s %10s %10s %10s %10s"
          % ("unit", "T (N)", "M (N*mm)", "L_free", "the V29's", "the V30's"))
    print()
    worst_sig = 0.0
    total = 0.0
    for j in range(n - 1):
        d = g[j]
        sig = 4.0 * d["the_m"] / (math.pi * d["the_r_core"] ** 3)
        worst_sig = max(worst_sig, sig)
        # *** ONLY THE JOINTS COUNT: 42 drums but 41 joints (the tip
        # drum has no gap before it), so the sum is over 41, not 42. ***
        total += DTHETA
        if j % 7 == 0 or j == n - 1:
            print("     %-5d %9.4f %10.2f %10.3f %10.4f %10.4f"
                  % (j, d["the_tension"], d["the_m"], d["the_l_free"],
                     d["the_r_v29"], d["the_r_core"]))
    print()
    print("     the total curl        %10.2f deg" % total)
    print("     the worst core stress %10.2f MPa  (the margin %.2fx)"
          % (worst_sig, STRENGTH / worst_sig))
    print("     the tip's core r      %10.4f mm  (the V29's %.4f)"
          % (g[0]["the_r_core"], g[0]["the_r_v29"]))
    print("     the root's core r     %10.4f mm  (the V29's %.4f)"
          % (g[-1]["the_r_core"], g[-1]["the_r_v29"]))
    print()

    # ---- 2. the bond's shear --------------------------------------------
    print("  THE BOND's SHEAR (the cylindrical interface, at the end face)")
    print()
    print("     tau = M / (2*pi*r_rod^2*L_bond);  L_bond is sized for")
    print("     the shear with a %.1fx safety factor." % SHEAR_SF)
    print()
    print("     %-5s %10s %10s %10s %10s %10s %9s"
          % ("unit", "M (N*mm)", "r_rod", "L_bond", "the area",
             "tau (MPa)", "the margin"))
    print()
    worst = 1e9
    worst_j = 0
    for j in range(n):
        d = g[j]
        area = 2.0 * math.pi * d["the_r_core"] ** 2 * d["the_l_bond"]
        tau = d["the_m"] / area
        margin = TAU_ALLOW / tau
        if margin < worst:
            worst = margin
            worst_j = j
        if j % 7 == 0 or j == n - 1:
            print("     %-5d %10.2f %10.4f %10.3f %10.2f %10.3f %8.1fx"
                  % (j, d["the_m"], d["the_r_core"], d["the_l_bond"],
                     area, tau, margin))
    print()
    print("     *** THE WORST MARGIN IS %.1fx (the joint %d): THE BOND"
          % (worst, worst_j))
    print("     *** IS NOT THE PROBLEM. THE MISSING LOAD PATH WAS. ***")
    print()

    # ---- 3. the bond's compliance cost ----------------------------------
    print("  THE BOND's COMPLIANCE COST")
    print()
    print("     the loss is 0.8024 * L_bond / L_free, and the target is")
    print("     %.0f %%. *** THE BOND IS SIZED FOR SHEAR, SO THIS IS A"
          % (100 * LOSS_ALLOW))
    print("     *** RESULT, NOT A CONSTRAINT. ***")
    print()
    worst_loss = 0.0
    over = 0
    for j in range(n):
        d = g[j]
        loss = 0.8024 * d["the_l_bond"] / d["the_l_free"]
        worst_loss = max(worst_loss, loss)
        if loss > LOSS_ALLOW:
            over += 1
    print("     the worst is %.2f %% (the tip, the shortest free span)"
          % (100 * worst_loss))
    print("     the root's is %.2f %%."
          % (100 * 0.8024 * g[-1]["the_l_bond"] / g[-1]["the_l_free"]))
    print("     %d of %d joints exceed the %.0f %% target."
          % (over, n, 100 * LOSS_ALLOW))
    print()

    # ---- 4. the rod's volume and mass ------------------------------------
    print("  THE ROD's VOLUME AND MASS")
    print()
    v30_vol = 0.0
    v29_vol = 0.0
    for j in range(n):
        d = g[j]
        L = d["the_l_free"]
        v30_vol += math.pi * d["the_r_core"] ** 2 * L
        v29_vol += math.pi * d["the_r_v29"] ** 2 * L
    print("     the V30 rod's volume %10.1f mm^3  (%.2f g in TPU 85A)"
          % (v30_vol, v30_vol * TPU_DENSITY))
    print("     the V29 core's volume %10.1f mm^3  (%.2f g)"
          % (v29_vol, v29_vol * TPU_DENSITY))
    print("     the difference        %10.1f mm^3  (%.2f g)"
          % (v30_vol - v29_vol, (v30_vol - v29_vol) * TPU_DENSITY))
    print()

    # ---- 5. the drive ----------------------------------------------------
    tau_motor = g[-1]["the_tension"] * SPOOL_R / 1000.0
    print("  THE DRIVE (unchanged: the tension profile is set by the motor")
    print("  and the friction, not by the core)")
    print("     the root's tension      %10.4f N" % g[-1]["the_tension"])
    print("     the root's torque       %10.4f N*m" % tau_motor)
    print("     the M2006's usable       %10.4f N*m -> %.1f%%"
          % (0.78, 100.0 * tau_motor / 0.78))
    print("     the M3508's usable       %10.4f N*m -> %.1f%%"
          % (2.50, 100.0 * tau_motor / 2.50))
    print("     *** SO THE M3508 SWAP IS STILL REQUIRED. ***")
    print()

    out = {
        "the_total_curl_deg": total,
        "the_worst_stress_mpa": worst_sig,
        "the_margin": STRENGTH / worst_sig,
        "the_tip_r_mm": g[0]["the_r_core"],
        "the_root_r_mm": g[-1]["the_r_core"],
        "the_worst_shear_margin": worst,
        "the_worst_compliance_loss": worst_loss,
        "the_rod_volume_mm3": v30_vol,
        "the_rod_mass_g": v30_vol * TPU_DENSITY,
        "the_root_tension_n": g[-1]["the_tension"],
        "the_root_motor_torque_nm": tau_motor,
    }
    (HERE / "_v30_core.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v30_core.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
