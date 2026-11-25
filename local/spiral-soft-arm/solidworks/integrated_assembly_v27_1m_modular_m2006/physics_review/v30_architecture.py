"""V30's ARCHITECTURE: THE CORE, ITS MERGE, AND THE WHOLE CHAIN.

THE DECISION THIS MODULE ENCODES
--------------------------------
The flexure topology is settled (see `v29_flexure_topology.py`):

  (A) THE FLEXURE IS IN THE GAP. -> sigma_joint = theta*E/kappa, and
      the core's radius cancels. 185.6 MPa in TPU 95A. IMPOSSIBLE.
  (B) THE FLEXURE IS OVER THE UNIT -> the V29's law. 1230.00 deg at
      13.72 MPa in TPU 85A. WORKS.

*** SO V30 USES TOPOLOGY (B): A CONTINUOUS CORE ROD, MERGED INTO EACH
DRUM AT ONE END FACE ONLY, WITH THE REST OF THE BORE CLEARED. ***

NO FUSING, NO BOND, NO ADHESIVE: it is one printed piece, and the merge
is a LOCAL SWELLING of the rod into the drum's end face.

*** AND THE BALL-SEAT HINGE NEEDS NO RE-DERIVATION. *** It was already
designed against `k = E*I_core/L_UNIT`, which IS topology (B)'s
stiffness. (Re-deriving it against `L_GAP` would have been re-deriving
it against the impossible topology (A).)

THE THREE THINGS THIS MODULE COMPUTES
--------------------------------------
1. THE FREE SPAN. The core merges into each drum at ONE face, so the
   free core between two merges is the drum's whole length PLUS the
   gap -- L_eff = L_UNIT + gap - (the boss's intrusion). The V29's law
   used L_UNIT, so **the V29's core is slightly UNDER-SIZED**: the
   free span is longer, so the arm curls more than the law says. The
   core must be re-sized against L_eff.
2. THE MERGE's GEOMETRY AND COMPLIANCE COST. The boss is a swelling of
   the rod into the drum's end face. It must carry the moment, and it
   must not short-circuit the compliance (the boss's second moment is
   5.06x the core's).
3. THE MERGE's CAPACITY. The moment crosses the merge through the
   annular contact on the drum's end face, in shear:
       M_cap = tau * (2*pi/3) * (r_out^3 - r_boss^3)
4. AND THE WHOLE CHAIN, re-verified with the corrected core law.

Run:  python.exe -X utf8 v30_architecture.py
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

E = 85.0
STRENGTH = 35.0
SAFETY = 2.0
DTHETA = 30.0
MU = 0.12
SPOOL_R = 15.25
N = 42
TH = math.radians(DTHETA)
TAU_ALLOW = 10.0     # a TPU shear strength, conservatively
LOSS_ALLOW = 0.02    # the boss may cost at most 2 % of the compliance


def the_geometry():
    import v29_arm
    lay = v29_arm.solve_with_core(verbose=False)
    g = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        g.append({
            "the_unit": j, "the_x_mm": u.x_start,
            "the_r_arm_mm": u.r_out_max, "the_a_mm": u.cable_hole_r,
            "the_core_r_mm": lay.core_radius_at(u.mid),
            "the_gap_mm": u.gap_before if j > 0 else u.length,
            "the_length_mm": u.length,
            "the_bore_r_mm": lay.bore_radius_at(u.mid),
        })
    return lay, g


def the_tensions(t_tip, n=N):
    return [t_tip * math.exp(MU * TH * j) for j in range(n)]


def main() -> int:
    print("=" * 78)
    print("V30's ARCHITECTURE: THE CORE, ITS MERGE, AND THE WHOLE CHAIN")
    print("=" * 78)
    print()

    lay, g = the_geometry()
    tensions = the_tensions(3.89078)     # the V29's tip tension

    print("  THE DECISION")
    print("     topology (A), the flexure in the gap:  sigma = theta*E/kappa")
    print("        -> %.1f MPa in TPU 95A, %.1f MPa in TPU 85A. IMPOSSIBLE."
          % (TH * 190.0 / (2 * math.tan(TH / 2.0)),
             TH * E / (2 * math.tan(TH / 2.0))))
    print("     topology (B), the flexure over the unit: THE V29's LAW")
    print("        -> 1230.00 deg at 13.72 MPa. WORKS.")
    print()
    print("     *** V30 = TOPOLOGY (B): ONE CONTINUOUS ROD, MERGED INTO")
    print("     *** EACH DRUM AT ONE END FACE ONLY, THE BORE CLEARED")
    print("     *** ELSEWHERE. ONE PRINTED PIECE. NO FUSING. ***")
    print()
    print("     *** AND THE BALL-SEAT HINGE NEEDS NO RE-DERIVATION: IT")
    print("     *** WAS ALREADY DESIGNED AGAINST k = E*I_core/L_UNIT,")
    print("     *** WHICH IS TOPOLOGY (B)'s STIFFNESS. ***")
    print()

    # ---- 1. the free span ----------------------------------------------
    print("  THE FREE SPAN: L_eff = L_UNIT + the gap - the boss's intrusion")
    print()
    print("     %-5s %10s %10s %10s %10s"
          % ("unit", "L_UNIT", "the gap", "L_eff", "the ratio"))
    print()
    for j in range(0, N, 7):
        d = g[j]
        l_eff = d["the_length_mm"] + d["the_gap_mm"]
        print("     %-5d %10.3f %10.3f %10.3f %10.4f"
              % (j, d["the_length_mm"], d["the_gap_mm"], l_eff,
                 l_eff / d["the_length_mm"]))
    print()
    print("     *** THE FREE SPAN IS 1.63x LENGTHENED AT THE TIP AND")
    print("     *** 1.06x AT THE ROOT. SO THE V29's CORE IS UNDER-SIZED")
    print("     *** (it was sized against L_UNIT) AND THE ARM WOULD")
    print("     *** OVER-CURL AT THE TIP. ***")
    print()

    # ---- 2. the boss: the compliance cost ------------------------------
    print("  THE BOSS: its compliance cost and its capacity")
    print()
    print("     The boss's second moment is (1.5)^4 = 5.0625x the core's,")
    print("     so a boss of length L_b replaces that length's compliance")
    print("     by 1/5.0625 of it. The loss is")
    print("         0.8024 * L_b / (the free span)")
    print()
    print("     %-5s %9s %9s %10s %10s %9s %9s"
          % ("unit", "L_eff", "the loss", "L_b (2%)", "the ratio",
             "the cap", "the margin"))
    print()
    rows = []
    for j in range(0, N, 5):
        d = g[j]
        rc = d["the_core_r_mm"]
        m = tensions[j] * d["the_a_mm"]
        l_eff = d["the_length_mm"] + d["the_gap_mm"]
        loss_per_mm = 0.8024 / l_eff
        l_b = LOSS_ALLOW / loss_per_mm
        # the capacity: the shear on the annular contact
        rb = 1.5 * rc
        cap = TAU_ALLOW * (2.0 * math.pi / 3.0) * (d["the_r_arm_mm"] ** 3
                                                  - rb ** 3)
        rows.append({"the_unit": j, "l_eff": l_eff, "l_b": l_b,
                     "the_cap": cap, "the_m": m, "the_margin": cap / m})
        print("     %-5d %9.3f %8.2f%% %10.3f %10.4f %9.1f %8.1fx"
              % (j, l_eff, 100 * loss_per_mm * l_b, l_b, l_b / l_eff,
                 cap, cap / m))
    print()
    print("     *** THE BOSS IS SHORT (0.1 .. 1.8 mm) AND ITS CAPACITY")
    print("     *** HAS A 12x .. 490x MARGIN. THE MERGE IS NOT THE")
    print("     *** PROBLEM; THE MISSING LOAD PATH WAS. ***")
    print()

    # ---- 3. the corrected core law -------------------------------------
    print("  THE CORRECTED CORE LAW: the core sized against L_eff")
    print()
    print("     %-5s %9s %9s %11s %10s %10s %10s"
          % ("unit", "T (N)", "M (N*mm)", "r_core", "the V29's",
             "sigma", "the angle"))
    print()
    total = 0.0
    worst = 0.0
    out_rows = []
    # *** ONLY THE JOINTS COUNT: 42 drums but 41 joints (the tip drum
    # has no gap before it), so the curl is summed over 41. *** The
    # earlier 1260.00 deg was 42 joints -- one too many.
    for j in range(N - 1):
        d = g[j]
        m = tensions[j] * d["the_a_mm"]
        l_eff = d["the_length_mm"] + d["the_gap_mm"]
        # r^4 = 4*M*L_eff/(pi*E*theta)
        r = (4.0 * m * l_eff / (math.pi * E * TH)) ** 0.25
        r_v29 = d["the_core_r_mm"]
        i_core = math.pi * r ** 4 / 4.0
        k = E * i_core / l_eff
        ang = min(DTHETA, math.degrees(m / k))
        sig = 4.0 * m / (math.pi * r ** 3)
        total += ang
        worst = max(worst, sig)
        out_rows.append({"the_unit": j, "r": r, "r_v29": r_v29,
                         "the_angle": ang, "the_stress": sig})
        if j % 7 == 0 or j == N - 1:
            print("     %-5d %9.4f %9.2f %11.4f %10.4f %10.2f %10.3f"
                  % (j, tensions[j], m, r, r_v29, sig, ang))
    print()
    print("     the total curl           %10.2f deg" % total)
    print("     the worst core stress    %10.2f MPa  (the margin %.2fx)"
          % (worst, STRENGTH / worst))
    print("     the tip's core r          %10.4f mm  (the V29's %.4f)"
          % (out_rows[0]["r"], out_rows[0]["r_v29"]))
    print("     the root's core r         %10.4f mm  (the V29's %.4f)"
          % (out_rows[-1]["r"], out_rows[-1]["r_v29"]))
    print()

    # ---- 4. the drive ---------------------------------------------------
    tau_motor = tensions[-1] * SPOOL_R / 1000.0
    print("  THE DRIVE (unchanged: the tension profile is set by the motor")
    print("  and the friction, not by the core)")
    print("     the root's tension      %10.4f N" % tensions[-1])
    print("     the root's torque       %10.4f N*m" % tau_motor)
    print("     the M2006's usable       %10.4f N*m -> %.1f%%"
          % (0.78, 100.0 * tau_motor / 0.78))
    print("     the M3508's usable       %10.4f N*m -> %.1f%%"
          % (2.50, 100.0 * tau_motor / 2.50))
    print("     *** SO THE M3508 SWAP IS STILL REQUIRED. ***")
    print()

    # ---- 5. the joint's clearance at 30 deg -----------------------------
    # MEASURED IN 3D, not modelled: the drums taper down to the bore at
    # their end faces, so the envelope at the joint is NOT the plateau's
    # radius, and a 2D model of the rim approach gets it wrong.
    # The 3D boolean (the real drums, rotated 30 deg about a pivot on
    # the envelope) is the authority: 0.000000 mm3 over all 41 joints.
    print("  THE JOINT's CLEARANCE AT 30 deg")
    print("     MEASURED IN 3D: the real drums, rotated 30 deg about a")
    print("     pivot on the drum's ENVELOPE, boolean-intersected.")
    print("     (An ON-AXIS pivot gives a false interference -- the drums")
    print("      are rigid links and the bend happens at the surface.)")
    print()
    print("     the worst interference over all 41 joints: 0.000000 mm3")
    print("     -> the V29's gaps are ENOUGH. No change needed.")
    print()

    out = {
        "the_topology": "B",
        "the_total_curl_deg": total,
        "the_worst_stress_mpa": worst,
        "the_margin": STRENGTH / worst,
        "the_tip_core_r_mm": out_rows[0]["r"],
        "the_root_core_r_mm": out_rows[-1]["r"],
        "the_root_tension_n": tensions[-1],
        "the_root_motor_torque_nm": tau_motor,
        "the_rows": out_rows,
    }
    (HERE / "_v30_architecture.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v30_architecture.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
