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

# *** NOT COPIES. *** `v30_const` is the one authority for these
# *** numbers (it is checked against the producers that own them), and
# *** this module ALIASES them -- so a drift in the authority shows up
# *** HERE as a changed number, instead of as two modules disagreeing.
# *** See [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
import v30_const as vconst

E = vconst.E
STRENGTH = vconst.STRENGTH
SAFETY = 2.0
DTHETA = vconst.DTHETA
MU = vconst.MU
SPOOL_R = vconst.SPOOL_R
N = 42
TH = math.radians(DTHETA)
TAU_ALLOW = vconst.TAU_ALLOW   # a TPU shear strength, conservatively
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
    # *** THE LAYOUT's OWN ANGLE. *** `the_tensions` used the module's
    # *** 30 deg, which is only right for the 42-unit design.
    tensions = vl.the_tensions(n, lay.dtheta_deg)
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
    tensions = vl.the_tensions(lay.unit_count, lay.dtheta_deg)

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

    # ---- THE SELF-CHECK --------------------------------------------------
    # *** THIS MODULE IS THE ONE THAT SETTLES THE ARCHITECTURE: topology
    # *** (B) over (A), the accumulated core law over the local one, the
    # *** core's radius READ from the layout rather than rebuilt. *** And
    # *** it had NO CHECKS. *** Its conclusions were printed, and the
    # *** reader was left to verify them. *** A conclusion that is
    # *** printed rather than checked survives its own refutation; see
    # *** [[v30-the-core-law-must-use-the-accumulated-moment]].
    the_notes = []

    def add(the_check, the_expect, the_got, the_verdict):
        """Record one check, and ACCUMULATE the overall verdict.

        *** THE ACCUMULATION MUST BE INSIDE THIS FUNCTION. *** Writing
        *** `ok = ok and add(name, good)` SHORT-CIRCUITS: once `ok` is
        *** False, `add` is never called again, so the tally under-counts
        *** EXACTLY WHEN SOMETHING FAILED -- a tally that shrinks when
        *** you break something cannot be trusted to report a failure.
        *** See [[a-tally-that-shrinks-when-you-break-something-is-a-broken-tally]].
        """
        nonlocal ok
        the_notes.append({"the_check": the_check,
                          "the_expect": the_expect,
                          "the_got": the_got,
                          "the_pass": bool(the_verdict)})
        ok = ok and bool(the_verdict)
        return the_verdict

    ok = True
    print("  THE SELF-CHECK")
    print()

    # (1) THE LAW MUST REPRODUCE THE TURN. This is the strongest check
    #     available here: the core's radius was SIZED so that the
    #     accumulated moment over the free span gives exactly 30 deg.
    #     So computing the angle back from the radius MUST give 30 deg at
    #     every joint. *** IF IT DOES NOT, THE CORE IS NOT THE SIZE THE
    #     LAW SAYS IT SHOULD BE. *** This is not a restatement of the
    #     law -- the radius came from the layout, and the angle is
    #     computed here from the layout's radius, the layout's moment
    #     and the free span's own length.
    _worst_ang = 0.0
    _worst_ang_j = -1
    for row in out_rows:
        e = abs(row["the_angle"] - DTHETA)
        if e > _worst_ang:
            _worst_ang = e
            _worst_ang_j = row["the_unit"]
    add("the core's radius must REPRODUCE the 30 deg turn at every joint -- "
        "the accumulated law, computed back from the radius the layout "
        "gives",
        "30 deg at every joint, the worst error < 0.001 deg",
        "the worst error %.6f deg (at the unit %d)"
        % (_worst_ang, _worst_ang_j),
        _worst_ang < 1e-3)
    print("     [%s] the law reproduces the turn: the worst error "
          "%.6f deg (at the unit %d)"
          % ("PASS" if _worst_ang < 1e-3 else "FAIL",
             _worst_ang, _worst_ang_j))

    # (2) THE TOTAL CURL MUST BE EXACTLY 1230 DEG.
    add("the total curl must be EXACTLY 1230 deg -- 41 joints at 30 deg",
        "1230.0000 deg", "%.4f deg" % total,
        abs(total - 1230.0) < 1e-6)
    print("     [%s] the total curl is exactly 1230 deg: %.4f"
          % ("PASS" if abs(total - 1230.0) < 1e-6 else "FAIL", total))

    # (3) THE CORE's STRESS MUST BE UNDER THE STRENGTH.
    add("the core's worst stress must be BELOW TPU 85A's 35 MPa, with a "
        "margin above 1",
        "< 35 MPa, the margin > 1",
        "%.2f MPa, the margin %.2fx" % (worst, STRENGTH / worst),
        (worst < STRENGTH and STRENGTH / worst > 1.0))
    print("     [%s] the core's worst stress is under the strength: "
          "%.2f MPa (%.2fx)"
          % ("PASS" if (worst < STRENGTH and STRENGTH / worst > 1.0)
             else "FAIL", worst, STRENGTH / worst))

    # (4) THE ACCUMULATED CORE MUST BE FATTER THAN THE V29's LOCAL ONE.
    #     This is the module's actual architectural finding: getting the
    #     law right costs material.
    _n_fatter = sum(1 for row in out_rows if row["r"] > row["r_v29"])
    add("the ACCUMULATED core must be FATTER than the V29's LOCAL core at "
        "every joint -- the cost of the correct law",
        "%d of %d joints fatter" % (len(out_rows), len(out_rows)),
        "%d of %d joints fatter" % (_n_fatter, len(out_rows)),
        _n_fatter == len(out_rows))
    print("     [%s] the accumulated core is fatter at every joint: "
          "%d of %d"
          % ("PASS" if _n_fatter == len(out_rows) else "FAIL",
             _n_fatter, len(out_rows)))

    # (5) TOPOLOGY (A) MUST REALLY BE IMPOSSIBLE. The module prints
    #     "IMPOSSIBLE" as a hard-coded string, which is a claim, not a
    #     measurement. *** A CLAIM PRINTED AS A CONSTANT IS NOT A
    #     CHECK. *** Here the stress is computed and compared against the
    #     strength, so the claim is earned.
    _sig_a_95 = TH * 190.0 / (2 * math.tan(TH / 2.0))
    _sig_a_85 = TH * 85.0 / (2 * math.tan(TH / 2.0))
    add("topology (A) must be IMPOSSIBLE -- its stress must exceed the "
        "strength in BOTH TPU grades, so topology (B) is not a "
        "preference but a necessity",
        "> 35 MPa in both 95A and 85A",
        "%.1f MPa in 95A, %.1f MPa in 85A" % (_sig_a_95, _sig_a_85),
        (_sig_a_95 > STRENGTH and _sig_a_85 > STRENGTH))
    print("     [%s] topology (A) is impossible in both grades: %.1f MPa "
          "(95A), %.1f MPa (85A)"
          % ("PASS" if (_sig_a_95 > STRENGTH and _sig_a_85 > STRENGTH)
             else "FAIL", _sig_a_95, _sig_a_85))

    # (6) THE NEGATIVE CONTROL: THE LAW CHECK MUST BE ABLE TO FAIL. If
    #     the core's radius were 2 % too big, the turn it produces would
    #     be less than 30 deg -- so at least one joint must miss. ***
    # *** Otherwise check (1) is vacuous. *** (The radius goes as
    # *** M^(1/4), so a 2 % radius change is a ~8 % moment change.)
    _n_miss = 0
    for row in out_rows:
        r = row["r"] * 1.02
        i_core = math.pi * r ** 4 / 4.0
        d = g[row["the_unit"]]
        R, a1, sag = vd.the_unit_geometry(d["the_length_mm"],
                                          d["the_gap_mm"], d["the_bond_mm"])
        k = E * i_core / (R * TH)
        if abs(math.degrees(d["the_m_acc"] / k) - DTHETA) > 1e-3:
            _n_miss += 1
    add("the NEGATIVE CONTROL: the law check must be able to FAIL -- "
        "fattening the core by 2 %% must make at least one joint miss "
        "30 deg",
        "at least one joint misses", "%d joints miss" % _n_miss,
        _n_miss >= 1)
    print("     [%s] the NEGATIVE CONTROL: fattening the core by 2 %% makes "
          "%d joint(s) miss 30 deg"
          % ("PASS" if _n_miss >= 1 else "FAIL", _n_miss))

    # *** THE TALLY IS THE LAST THING BEFORE THE ARTEFACT. *** Every
    # *** check must be added before the count is taken, or a check runs
    # *** and is never counted. *** See
    # *** [[a-check-that-is-not-counted-is-not-a-check]].
    n_fail = sum(1 for n_ in the_notes if not n_["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(the_notes), n_fail))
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
        "the_self_check": the_notes, "the_ok": n_fail == 0,
           "the_n_checks": len(the_notes),
           "the_n_failures": n_fail
    }
    (HERE / "_v30_architecture.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v30_architecture.json")
    print()
    print("  %s" % ("*** ALL GREEN. ***" if ok
                    else "*** SOMETHING FAILED -- SEE ABOVE. ***"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
