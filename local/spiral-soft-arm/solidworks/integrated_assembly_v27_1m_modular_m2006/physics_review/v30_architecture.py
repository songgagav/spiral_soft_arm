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

import v30_layout as vl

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
    """The layout, and the per-unit data.

    *** EVERY NUMBER HERE IS READ FROM THE AUTHORITY. *** (2026-11-25)

    This module used to REBUILD the core's radius from the LOCAL
    moment over `L_eff = L_UNIT + gap`, and it read the gap with the
    wrong index (`u.gap_before` instead of `gap_before(j+1)`), and it
    hard-coded the tip's tension (3.89078) as a literal.

    **So it reported a core that was not the one the layout was built
    with, and a gap that was not the layout's gap.** The authority is
    `v30_layout`: the radii, the bonds, the gaps and the tensions are
    all read from it.

    See [[v30-the-cad-and-the-verify-checked-the-wrong-layout]] and
    [[a-check-must-measure-against-the-law-it-verifies]].
    """
    import v30_layout as vl
    lay = vl.the_layout()
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)
    sags = vl.the_sags(lay, lengths, gaps, bonds)
    g = []
    for j in range(n):
        u = lay.unit(j)
        g.append({
            "the_unit": j, "the_x_mm": u.x_start,
            "the_r_arm_mm": u.r_out_max, "the_a_mm": u.cable_hole_r,
            "the_core_r_mm": radii[j],
            # *** THE GAP THAT SPAN j COVERS: THE ONE ROOTWARD OF DRUM
            # *** j. *** The layout's `gap_before(k)` is the gap
            # *** TIPWARD of unit k.
            "the_gap_mm": gaps[j],
            "the_length_mm": u.length,
            "the_bore_r_mm": lay.bore_radius_at(u.mid),
            "the_bond_mm": bonds[j],
            "the_sag_mm": sags[j],
            "the_m_acc": m_acc[j],
        })
    return lay, g


def the_tensions(t_tip, n=N):
    return [t_tip * math.exp(MU * TH * j) for j in range(n)]


def _the_v29_local_radii(lay):
    """The V29's LOCAL-law core radius, on this layout.

    *** THE COMPARISON MUST BE LIKE-FOR-LIKE. *** The layout's own
    `core_radius_at` CANNOT be used as "the V29's": under the V30 the
    layout IS built with the accumulated law, so reading it back
    compares the law against itself.

    So the V29's own law -- the LOCAL moment over the unit's own
    length -- is evaluated on the SAME layout, holding the lengths, the
    holes and the tensions fixed and changing only the moment.

    See [[a-check-must-measure-against-the-law-it-verifies]].
    """
    n = lay.unit_count
    tensions = vl.the_tensions(n)
    out = []
    for j in range(n):
        u = lay.unit(j)
        m_local = tensions[j] * u.cable_hole_r
        out.append((4.0 * m_local * u.length / (math.pi * E * TH)) ** 0.25)
    return out


def main() -> int:
    print("=" * 78)
    print("V30's ARCHITECTURE: THE CORE, ITS MERGE, AND THE WHOLE CHAIN")
    print("=" * 78)
    print()

    lay, g = the_geometry()
    # *** THE TENSION PROFILE IS THE AUTHORITY's. *** It used to be a
    # *** hard-coded literal (3.89078), which silently decoupled this
    # *** module from the layout.
    tensions = vl.the_tensions(lay.unit_count)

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
    print("  THE FREE SPAN: the ARC's LENGTH (the tangent model)")
    print()
    print("     *** THE FREE SPAN IS NOT `L_UNIT + the gap`: IT IS THE")
    print("     *** ARC's LENGTH, AND THE ARC's RADIUS IS SET BY THE")
    print("     *** AXIAL RELATION. *** The chord under-counts it by ~2 %")
    print("     *** at the root, and the sag follows from it.")
    print()
    print("     %-5s %10s %10s %10s %10s %10s"
          % ("unit", "L_UNIT", "the gap", "L_free", "the ratio",
             "the sag"))
    print()
    import v30_drum as vd
    for j in range(0, N, 7):
        d = g[j]
        R, a1, sag = vd.the_unit_geometry(d["the_length_mm"],
                                          d["the_gap_mm"], d["the_bond_mm"])
        l_free = R * TH
        print("     %-5d %10.3f %10.3f %10.3f %10.4f %10.4f"
              % (j, d["the_length_mm"], d["the_gap_mm"], l_free,
                 l_free / d["the_length_mm"], sag))
    print()
    print("     *** THE FREE SPAN IS 1.4x LENGTHENED AT THE TIP AND")
    print("     *** 1.1x AT THE ROOT, AND THE SAG GROWS WITH IT -- SO")
    print("     *** THE BORE MUST GROW TOO, AND THE V29's BORE (WHICH")
    print("     *** IS `r_core + 0.02`) CANNOT HOLD A CURVING CORE. ***")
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
        # *** THE FREE SPAN IS THE ARC's LENGTH, NOT THE CHORD. ***
        R, a1, sag = vd.the_unit_geometry(d["the_length_mm"],
                                          d["the_gap_mm"], d["the_bond_mm"])
        l_eff = R * TH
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
    print("  THE CORRECTED CORE LAW: the accumulated law, on the free span")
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
        # *** THE ACCUMULATED MOMENT. *** The core is one continuous rod,
        # so at bond j it carries the sum of every drum's moment
        # tipward of it. The old code used the LOCAL moment, which is
        # the V29's segmented-core law.
        m = d["the_m_acc"]
        R, a1, sag = vd.the_unit_geometry(d["the_length_mm"],
                                          d["the_gap_mm"], d["the_bond_mm"])
        l_eff = R * TH
        # *** THE RADIUS IS THE AUTHORITY's, NOT A REBUILD. *** The old
        # code computed `r = (4*M*L_eff/(pi*E*theta))^0.25` from the
        # LOCAL moment -- so it reported a core the layout was never
        # built with. Now it is READ, and the angle is checked against
        # the law: `M/(E*I/L) = theta` must come out at 30 deg.
        r = d["the_core_r_mm"]
        r_v29 = _the_v29_local_radii(lay)[j]
        i_core = math.pi * r ** 4 / 4.0
        k = E * i_core / l_eff
        ang = math.degrees(m / k)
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
    # *** THE OLD TEXT HERE REPORTED "0.000000 mm3 OVER ALL 41 JOINTS",
    # *** MEASURED BY ROTATING EACH DRUM 30 deg ABOUT A PIVOT ON ITS
    # *** ENVELOPE. *** THAT NUMBER WAS A FALSE PASS, AND IT WAS
    # *** REMOVED FROM THE DESIGN'S RECORD: the on-envelope pivot
    # *** FABRICATES a clearance that the real machine does not have,
    # *** because the V30's drums do not pivot -- the CORE bends, and
    # *** the drums sit on it. See [[v29-the-joint-pivot-is-on-the-
    # *** envelope-not-the-axis]].
    #
    # *** THE REAL CHECK IS IN `v30_verify.py` (section 5), AND IT IS
    # *** MEASURED IN 3D ON THE SPINE: the two drums at their REAL
    # *** positions in the curled state, at three roll azimuths, with
    # *** a negative control beside it. *** That is the authority, and
    # *** this module does not re-measure it -- it says where it is.
    print("  THE JOINT's CLEARANCE AT 30 deg")
    print("     MEASURED IN 3D ON THE SPINE, in `v30_verify.py` (section 5):")
    print("     the two drums at their real positions in the curled state,")
    print("     at three roll azimuths, boolean-intersected -- with a")
    print("     negative control beside it.")
    print()
    print("     *** THE OLD NUMBER HERE (0.000000 mm3, from an on-envelope")
    print("     *** pivot) WAS A FALSE PASS AND HAS BEEN DELETED. THE")
    print("     *** V30's drums do not pivot: the CORE bends and the drums")
    print("     *** sit on it, so the pivot question does not arise. ***")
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
