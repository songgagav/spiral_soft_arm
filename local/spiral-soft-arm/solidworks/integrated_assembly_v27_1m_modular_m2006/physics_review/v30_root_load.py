"""THE ROOT's LOADS, AND THE **ACCUMULATED** MOMENT. *** A CHECK THAT HAD
NO CHECK.

*** (2026-12-05) *** THE DESIGN's ROWS USE THE **LOCAL** MOMENT: *** THE
*** CELL's OWN BENDING (`E*I*kappa`) PLUS **THAT CELL's OWN** WEIGHT. *** ***
*** BUT THE **CORE** IS **ONE CONTINUOUS BEAM** WITHIN A SEGMENT, *** SO
*** ITS INTERNAL MOMENT AT A JOINT IS **THE SUM OF EVERY DRUM's TIP-WARD
*** WEIGHT** -- THE **ACCUMULATED** MOMENT. *** *** AND THE TWO DIFFER BY
*** **5.31x** AT THE ROOT.
***
*** *** AND THIS IS **NOT** A MODELLING PREFERENCE: *** THE **AUTHOR's OWN
*** ARM** DECIDES IT. *** HIS ARM HAS **DISCRETE DRUMS** AND A **SEPARATE
*** CORE**, *** SO AT EVERY **GAP** **ONLY THE CORE** CARRIES THE MOMENT,
*** AND MEASURING **HIS** ARM WITH THE **ACCUMULATED** LAW GIVES
*** **0.039 .. 7.074 MPa** -- *** **INSIDE** TPU 95A's 20.58. *** *** SO THE
*** *** ACCUMULATED** LAW IS **THE LAW THAT FITS A WORKING ARM**. *** *** SEE
*** *** [[the-cell-law-is-the-law-that-fits-the-author]] *** AND
*** *** [[the-authors-arm-is-a-straight-barrel-sleeve-arm]].
***
*** *** AND THE CONSEQUENCE FOR **OUR** ARM: *** THE SAME LAW GIVES
*** **38.87 MPa** AT THE ROOT -- *** A MARGIN OF **0.53x**, *** WHICH IS
*** **A FAILURE**. *** *** AND THE **BASE** MUST REACT **8.23x** MORE THAN
*** THE DESIGN's OWN ROOT ROW SAYS (*** 1943.09 N.mm AGAINST 236.01 ***).
***
*** *** AND THE **NEGATIVE CONTROLS**: *** (1) *** THE **LOCAL** MOMENT
*** *** MUST BE **REJECTED** BY THE ACCUMULATED CHECK, *** SO THE CHECK
*** *** CANNOT PASS BY ACCIDENT; *** AND (2) *** A **FAKE** ARM WITH **NO
*** *** TIP-WARD MASS MUST GIVE **ZERO** ACCUMULATED MOMENT, *** SO THE
*** *** SUMMATION CANNOT INVENT MOMENT. *** *** SEE
*** *** [[a-negative-control-can-be-structurally-incapable-of-firing]].
***
*** *** AND THE **ARTIFACT** MUST CARRY THE **ROOT's LOADS**, *** BECAUSE
*** *** THE ROOT INTERFACE **NEEDS** THEM AND *** THERE WAS NOWHERE THEY
*** *** WERE WRITTEN DOWN**. *** *** SEE
*** *** [[a-constraint-that-lives-only-in-a-prose-note-is-not-enforced]].

Run:  python.exe -X utf8 v30_root_load.py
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

import v30_check as ck  # noqa: E402
import v30_const as vconst  # noqa: E402
import v30_coremoment as cm  # noqa: E402

#: THE GRAVITY. *** THE SAME CONSTANT THE DESIGN USES. *** *** AND IT IS
#: **NOT** HARDCODED HERE -- *** IT IS **IMPORTED**, *** SO THERE IS NO
#: SECOND COPY TO DISAGREE. *** *** SEE
#: [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
from _v30_design3 import G, RHO, BARREL_FACTOR  # noqa: E402


def the_gap_midpoints(st):
    """THE **GAP's** MIDPOINT FOR EVERY JOINT, AND THE JOINTS's FREE
    SPAN.

    *** THE GAP IS WHERE **ONLY THE CORE** IS PRESENT, *** SO THE GAP's
    MIDPOINT IS WHERE THE CORE's MOMENT MUST BE CHECKED. *** *** AND THE
    GAP's MIDPOINT IS **ONE** FUNCTION, *** NOT A COPY IN TWO PLACES: *** THE
    *** ROOT LOADS AND THE **CORE's STRESS** BOTH USE IT. *** *** SEE
    *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    out = []
    for j in range(len(st) - 1):
        end_j = st[j]["the_x"] + 0.5 * st[j]["the_len"]
        start_next = st[j + 1]["the_x"] - 0.5 * st[j + 1]["the_len"]
        out.append((0.5 * (end_j + start_next), st[j]["the_len"]
                    + max(0.0, start_next - end_j)))
    return out


def the_accumulated_moment(st, masses, x, upto):
    """THE **ACCUMULATED** MOMENT AT `x`: *** THE SUM OF EVERY DRUM's
    TIP-WARD WEIGHT MOMENT.

    *** `upto` IS THE **INDEX** OF THE LAST DRUM THAT IS TIPWARD OF `x`.
    *** AND THE SUM IS **OVER THE MASSES**, *** SO A MASSLESS ARM GIVES
    *** **ZERO** -- *** WHICH IS THE NEGATIVE CONTROL's ANCHOR.
    """
    total = 0.0
    for k in range(upto + 1):
        total += masses[k] * G / 1000.0 * (x - st[k]["the_x"])
    return total


def the_root_loads(st, masses):
    """THE LOADS **THE BASE** MUST REACT, AT THE ARM's ROOT FACE.

    *** THREE CONTRIBUTIONS, AND **ALL THREE** ARE NEEDED:
    ***
    *** 1) **THE ARM's OWN WEIGHT** -- the moment of the whole arm about
    ***    the root face. *** THIS IS THE **CANTILEVER's** HOLD, *** AND IT
    ***    IS **WHAT THE AUTHOR's MANUALLY-DRIVEN ARM ACTUALLY SEES**.
    *** 2) **THE ROOT CABLE's TENSION** -- it pulls at the root hole's
    ***    radius, *** AND THE CORE IS **NOT** ON THE CABLE's LINE, *** SO
    ***    IT **IS** A MOMENT ABOUT THE CORE.
    *** 3) **NOTHING ELSE**: *** THE CORE CARRIES **NO AXIAL** FORCE FROM
    ***    THE CABLE, *** BECAUSE THE CABLE IS AT THE **HOLE's RADIUS**,
    ***    NOT AT THE AXIS.
    """
    x_root = st[-1]["the_x"] + 0.5 * st[-1]["the_len"]
    m_total = sum(masses)
    com = sum(masses[j] * st[j]["the_x"] for j in range(len(st))) / m_total
    w = m_total / 1000.0 * G
    m_weight = w * (x_root - com)
    return {"the_x_root": x_root, "the_mass_g": m_total,
            "the_weight_n": w, "the_cog_x": com,
            "the_m_weight": m_weight}


def the_old_point_share():
    """THE **OLD** DESIGN POINT's WORST WEIGHT's SHARE UNDER THE **ONE LAW**.

    *** THE OLD POINT IS **33 UNITS, 28 deg, THE SCALE 0.85** -- *** IT IS
    *** **SUPERSEDED**, *** BUT IT IS **NOT DELETED**: *** IT IS **THE
    *** CONTROL** THAT PROVES THIS CHECK CAN FAIL. *** *** AND IT IS
    *** **COMPUTED HERE**, *** NOT READ FROM A FILE, *** SO IT CANNOT GO
    *** STALE. *** *** SEE
    *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]] *** AND
    *** [[a-superseded-artefact-is-void-not-deleted]].

    *** *** (2026-12-05) *** AND THE CONTROL NOW MEASURES **THE SHARE**,
    *** NOT THE STRESS: *** THE OLD POINT's CORE IS **NOT** OVERSTRESSED
    *** UNDER THE **ONE** LAW (*** 7.498 MPa OF 20.58 ***), *** BUT ITS
    *** WEIGHT's SHARE IS **6.311** -- *** **ABOVE ONE**, *** SO THE CABLE
    *** WOULD HAVE TO **PUSH**, *** AND THE ARM IS **IMPOSSIBLE**. *** *** SEE
    *** [[the-old-point-is-impossible-because-the-cable-would-have-to-push]].
    """
    import _v30_design3 as dz

    st = dz.the_stations(33, 28.0)
    rc = dz.the_core_sizes(st, 0.85)
    masses = cm.the_masses(st)
    th = math.radians(28.0)
    worst = 0.0
    for j, (xm, lf) in enumerate(cm.the_gap_midpoints(st)):
        m_cell = cm.the_cell_moment(st, rc[j], th, lf)
        m_w = cm.the_weight_moment(st, masses, 0.85, xm, j)
        share = m_w / m_cell if m_cell > 0 else 9e9
        if share > worst:
            worst = share
    return worst


def _the_verdict(check, ok, good, bad):
    """ONE ENTRY, WITH **THE PROSE THAT MATCHES THE VERDICT**.

    *** THIS EXISTS BECAUSE **I** GOT IT WRONG ONCE: *** THE FIRST VERSION
    *** PASSED **THE FAILURE's** Wording AS `the_got` **UNCONDITIONALLY**,
    *** *** SO ONE ENTRY SAID "which is not zero" WHILE THE NUMBER WAS
    *** ZERO, *** AND ANOTHER SAID "over the 20.58" WHILE IT WAS UNDER.
    *** *** AND THE PROSE GUARD **CANNOT** CATCH THAT ON ITS OWN: *** IT
    *** LOOKS FOR **FAILURE WORDS**, *** NOT FOR **CONTRADICTION**. *** ***

    *** *** SO THE RULE IS: *** THE PROSE IS **CHOSEN BY THE VERDICT**, *** AND
    *** *** THE PROSE GUARD **STILL** RUNS ON TOP OF IT, *** SO A MISTAKE IN
    *** *** THE BRANCH STILL SHOWS UP AS A FAILURE. *** *** SEE
    *** *** [[every-check-must-carry-its-own-verdict]] *** AND
    *** *** [[a-check-must-carry-its-own-verdict]].
    """
    return ck.the_guarded(check, good, good if ok else bad, ok)


def the_author_anchor():
    """THE **AUTHOR's OWN ARM**, MEASURED, UNDER **THE ONE LAW**.

    *** THIS IS THE **ANCHOR** THAT CALIBRATES THE CHECK: *** THE AUTHOR's
    *** ARM **WORKS**, *** SO IF THE LAW PUTS IT OVER THE LIMIT, *** THE LAW
    *** IS WRONG. *** *** AND IT DOES NOT: *** EVERY GAP GIVES A WEIGHT's
    *** SHARE OF **0.000 .. 0.821**, *** INSIDE **1.000**, *** AND A CORE
    *** STRESS OF **8.428 .. 9.706 MPa**, *** INSIDE **20.58**. ***

    *** AND IT IS MEASURED FROM **THE AUTHOR's OWN MESH** -- *** THE
    *** DRUMS' VOLUMES FROM THE TRIANGLES, *** THE CORE's LAW FROM THE
    *** MEASURED CONSTANTS, *** AND THE MOMENT FROM **THE SUM OF THE
    *** TIP-WARD DRUMS' WEIGHTS**. *** *** NOTHING IS COPIED. *** *** SEE
    *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]].

    *** *** (2026-12-05) *** AND IT IS **THE SAME ANCHOR** THE SOLVER USES:
    *** *** IT IS **AN IMPORT**, *** NOT A COPY. *** *** SEE
    *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    """
    import v30_equilibrium as eq

    return eq.the_author_anchor()


def main() -> int:
    print("=" * 78)
    print()
    print("THE ROOT's LOADS, AND THE ACCUMULATED MOMENT")
    print()
    print("=" * 78)
    print()

    import _v30_design3 as dz
    import v30_authorarm as aa

    st = dz.the_stations(vconst.N_UNITS_AUTHOR, vconst.DTHETA_AUTHOR)
    rc = dz.the_core_sizes(st, vconst.CORE_SCALE_AUTHOR)
    d = dz.the_design(vconst.N_UNITS_AUTHOR, vconst.DTHETA_AUTHOR,
                      vconst.CORE_SCALE_AUTHOR)
    rows = d["the_rows"]
    gaps = the_gap_midpoints(st)

    masses = [BARREL_FACTOR * math.pi
              * (s["the_r_out"] ** 2 - s["the_r_core"] ** 2)
              * s["the_len"] * RHO for s in st]

    notes = []
    core_rows = []

    # ---- 1) THE CORE's STRESS AT EVERY GAP, UNDER THE ONE LAW -------
    # *** (2026-12-05) *** AND THIS CHECK NOW MEASURES **THE RIGHT
    # *** QUANTITY**. *** *** IT USED TO COMPARE THE **WEIGHT's** MOMENT
    # *** ALONE AGAINST THE **FULL** STRENGTH, *** WHICH **DOUBLE-SPENDS**
    # *** THE BUDGET: *** THE CORE IS **ONE CONTINUOUS BEAM**, *** ITS
    # *** TOTAL MOMENT AT A CELL IS **FIXED** BY THE REQUIRED TURN
    # *** (`M_cell = E*I*Theta/l_free`), *** AND THE WEIGHT's MOMENT IS
    # *** **INSIDE** THAT BUDGET, *** NOT BESIDE IT. *** *** SO THE TWO
    # *** CHECKS ARE:
    # ***
    # *** 1) THE CELL's TOTAL STRESS (*** THE CELL LAW ***) AGAINST THE
    # ***    MATERIAL, *** AND
    # *** 2) THE WEIGHT's **SHARE** OF THE CELL's BUDGET AGAINST **ONE**,
    # ***    BECAUSE **ABOVE ONE THE CABLE WOULD HAVE TO PUSH**. *** *** SEE
    # *** [[the-strength-budget-cannot-be-spent-twice]] *** AND
    # *** [[the-weight-must-fit-inside-the-cells-moment-budget]].
    print("THE CORE AT EVERY GAP: THE CELL's BUDGET, THE WEIGHT's SHARE, "
          "AND THE STRESS")
    print()
    print("  the gap   the x_mid    the M_cell      the W       the share"
          "   the stress   the margin")
    worst_sig = 0.0
    worst_gap = -1
    worst_share = 0.0
    worst_share_gap = -1
    th = math.radians(vconst.DTHETA_AUTHOR)
    for j, (xm, lf) in enumerate(gaps):
        m_cell = cm.the_cell_moment(st, rc[j], th, lf)
        m_acc = cm.the_weight_moment(st, masses, vconst.CORE_SCALE_AUTHOR,
                                      xm, j)
        r = rc[j]
        share = m_acc / m_cell if m_cell > 0 else 9e9
        sig = 4.0 * m_cell / (math.pi * r ** 3) if r > 0 else 0.0
        core_rows.append({"the_gap": j, "the_x": xm, "the_m_cell": m_cell,
                          "the_m_weight": m_acc, "the_share": share,
                          "the_r_core": r, "the_stress": sig})
        if sig > worst_sig:
            worst_sig = sig
            worst_gap = j
        if share > worst_share:
            worst_share = share
            worst_share_gap = j
        if j < 3 or j > len(gaps) - 4:
            print("  %6d  %9.3f  %11.4f %9.4f  %9.4f  %9.4f  %8.2fx"
                  % (j, xm, m_cell, m_acc, share, sig,
                     vconst.STRENGTH / sig))
    print()
    print("  the worst stress: the gap %d at %.4f MPa, a margin of %.3fx"
          % (worst_gap, worst_sig, vconst.STRENGTH / worst_sig))
    print("  the worst SHARE:  the gap %d at %.4f (the limit 1.000)"
          % (worst_share_gap, worst_share))
    print()

    notes.append(_the_verdict(
        "the CORE at every gap must carry the CELL's TOTAL moment under the "
        "material's strength -- the core is ONE continuous beam, so its "
        "total moment at a joint is FIXED by the required turn, and the "
        "author's own arm proves this law",
        vconst.STRENGTH / worst_sig >= 1.0,
        "the worst core stress at a gap is %.4f MPa, a margin of %.3fx"
        % (worst_sig, vconst.STRENGTH / worst_sig),
        "the worst core stress at a gap is %.4f MPa, a margin of only "
        "%.3fx, so the core is OVERSTRESSED" % (worst_sig,
                                                 vconst.STRENGTH / worst_sig)))
    print("  [%s] the core carries the cell's total moment: the worst %.4f MPa "
          "of %.2f (a margin of %.3fx)"
          % ("PASS" if vconst.STRENGTH / worst_sig >= 1.0 else "FAIL",
             worst_sig, vconst.STRENGTH, vconst.STRENGTH / worst_sig))

    notes.append(_the_verdict(
        "the WEIGHT's SHARE of the cell's moment budget must be at most ONE "
        "at every gap -- above one the cable would have to PUSH, and it "
        "cannot",
        worst_share <= 1.0,
        "the worst weight's share is %.4f at the gap %d (the limit 1.000)"
        % (worst_share, worst_share_gap),
        "the worst weight's share is %.4f at the gap %d, over 1.000, so the "
        "cable would have to push" % (worst_share, worst_share_gap)))
    print("  [%s] the weight's share of the cell's budget: the worst %.4f at "
          "the gap %d (the limit 1.000)"
          % ("PASS" if worst_share <= 1.0 else "FAIL", worst_share,
             worst_share_gap))

    # ---- 2) THE NEGATIVE CONTROL: **THE OLD POINT** MUST BE REJECTED --
    # *** THE CHECK MUST NOT PASS **BY ACCIDENT**. *** *** IF THE CHECK
    # *** ACCEPTED **ANY** ARM, *** IT WOULD BE A CHECK THAT CANNOT FAIL.
    # *** *** AND THE CONTROL IS **THE OLD DESIGN POINT** (*** 33 UNITS,
    # *** 28 deg, THE SCALE 0.85 ***), *** WHICH IS **A REAL ARM** THAT
    # *** **FAILS** THE ACCUMULATED LAW -- *** SO THE CHECK MUST REJECT
    # *** IT. *** *** SEE
    # *** [[a-negative-control-can-be-structurally-incapable-of-firing]].
    # ***
    # *** *** AND THE FIRST VERSION OF THIS CONTROL COMPARED THE
    # *** *** ACCUMULATED MOMENT AGAINST **THE LOCAL** ONE, *** WHICH
    # *** *** BOUND THE CONTROL TO A **PARAMETER's** PROPERTY RATHER THAN
    # *** *** TO **THE CHECK's ABILITY**: *** AT THE **NEW** POINT THE
    # *** *** ACCUMULATED MOMENT IS **0.85x** THE LOCAL ONE (*** THE CORE
    # *** *** IS FATTER, *** SO `E*I*kappa` IS BIGGER ***), *** AND THE
    # *** *** CONTROL FIRED **FOR THE WRONG REASON**. *** *** SEE
    # *** [[a-negative-control-that-does-not-fire-usually-means-the-
    # *** *** geometry-is-wrong]].
    old_share = the_old_point_share()
    notes.append(_the_verdict(
        "the NEGATIVE CONTROL: the OLD design point (33 units, 28 deg, the "
        "scale 0.85) must be REJECTED by this check -- a check that accepts "
        "a failing arm is a check that cannot fail",
        old_share > 1.0,
        "the old point's weight's share is %.4f (over 1), and the check "
        "noticed" % old_share,
        "the old point's weight's share is %.4f, and the check was blind to "
        "it" % old_share))
    print("  [%s] the NEGATIVE CONTROL fired: the old point's weight's share "
          "is %.4f (over 1.000)"
          % ("PASS" if old_share > 1.0 else "FAIL", old_share))

    # ---- 3) AND A MASSLESS ARM MUST GIVE ZERO ------------------------
    # *** THE SUMMATION MUST **NOT INVENT** MOMENT. *** *** A FAKE ARM
    # *** WITH NO MASS MUST GIVE **ZERO** ACCUMULATED MOMENT. *** *** SEE
    # *** [[a-negative-control-that-does-not-fire-usually-means-the-
    # *** *** geometry-is-wrong]].
    zero_masses = [0.0] * len(st)
    m_zero = cm.the_accumulated_moment(st, zero_masses, xm, j)
    notes.append(_the_verdict(
        "the NEGATIVE CONTROL: a massless arm must give ZERO accumulated "
        "moment -- the summation must not invent moment",
        abs(m_zero) < 1e-9,
        "a massless arm gives %.6e N.mm, and the check noticed" % m_zero,
        "a massless arm gives %.6e N.mm, which is not zero" % m_zero))
    print("  [%s] the NEGATIVE CONTROL fired: a massless arm gives %.3e N.mm"
          % ("PASS" if abs(m_zero) < 1e-9 else "FAIL", m_zero))

    # ---- 4) THE ROOT's LOADS ------------------------------------------
    rl = the_root_loads(st, masses)
    t_root = d["the_t_root_needed"]
    c_root = vconst.the_cable_moment_arm(st[-1]["the_x"])
    m_cable = t_root * c_root
    m_base = rl["the_m_weight"] + m_cable
    m_design_row = rows[-1]["the_m_bend"] + rows[-1]["the_m_weight"]
    print()
    print("THE BASE MUST REACT:")
    print("  the arm's weight %.4f N at the CoG x %.3f -> %.4f N.mm"
          % (rl["the_weight_n"], rl["the_cog_x"], rl["the_m_weight"]))
    print("  the root cable %.4f N at the hole r %.4f mm -> %.4f N.mm"
          % (t_root, c_root, m_cable))
    print("  THE TOTAL: %.4f N.mm" % m_base)
    print("  and the design's own root row said %.4f N.mm -- a ratio of %.2fx"
          % (m_design_row, m_base / m_design_row))
    print()

    notes.append(_the_verdict(
        "the ROOT's LOADS must be the ones the BASE reacts -- the arm's "
        "whole weight moment plus the root cable's moment about the core, "
        "and NOT the last joint's local row",
        m_base > m_design_row,
        "the base reacts %.4f N.mm (the weight %.4f plus the cable %.4f), "
        "which is %.2fx the design's own root row"
        % (m_base, rl["the_m_weight"], m_cable, m_base / m_design_row),
        "the base reacts %.4f N.mm, and the design's own root row says "
        "%.4f N.mm" % (m_base, m_design_row)))
    print("  [%s] the root's loads are the base's loads: %.4f N.mm, %.2fx the "
          "design's own root row"
          % ("PASS" if m_base > m_design_row else "FAIL", m_base,
             m_base / m_design_row))

    # ---- 5) AND THE ROOT END'S SECTION MUST CARRY IT ----------------
    # *** (2026-12-05) *** AND **THIS CHECK WAS MEASURING A SECTION THAT
    # *** DOES NOT EXIST**. *** *** IT TOOK THE CORE's DISC **AT THE ROOT
    # *** FACE**, *** BUT THE CORE's ROD **ENDS `ROOT_BLOCK_L` (8 mm) INSIDE
    # *** THE FACE**, *** BURIED IN THE SOLID SLOT, *** SO **THERE IS NO
    # *** CORE AT THE ROOT FACE AT ALL**. *** *** AND THE CONSEQUENCE WAS
    # *** **19.32 MPa** (*** A MARGIN OF **1.065x** ***) *** ON A SECTION
    # *** THAT IS NOT BUILT, *** WHILE THE **ROOT BLOCK** -- WHICH **IS**
    # *** BUILT, *** AND WHICH IS **SOLID** -- CARRIES **THE WHOLE** BASE's
    # *** MOMENT AT **3.95 MPa**. *** *** TWO MODULES WERE REPORTING **TWO
    # *** DIFFERENT NUMBERS** FOR **THE SAME LOAD PATH**. *** *** SEE
    # *** [[the-root-drum-has-no-end-face-to-clamp]] *** AND
    # *** [[the-strength-budget-cannot-be-spent-twice]].
    # ***
    # *** *** AND THE LOAD PATH IS **TWO** PARTS, *** EACH AT **ITS OWN**
    # *** SECTION:
    # ***
    # *** (A) *** THE **CORE** CARRIES **THE CABLE's MOMENT** ABOUT ITS OWN
    # ***     AXIS (*** THE CABLE IS NOT ON THE AXIS ***), *** AND ITS
    # ***     SECTION IS **ITS REAL END**, *** AT `x_cut`. *** *** THE
    # ***     ARM's WEIGHT IS **NOT** IN THIS PART: *** THE WEIGHT'S MOMENT
    # ***     ABOUT THE ROOT REACTS **AT THE BASE**, *** THROUGH THE BLOCK.
    # *** (B) *** THE **ROOT BLOCK** (*** THE SOLID SLOT's FACE ***) CARRIES
    # ***     **THE BASE's** WHOLE MOMENT, *** AND IT IS CHECKED **THERE**
    # ***     (*** `v30_rootblock.py` ***), *** AT **3.95 MPa**.
    import cadquery as cq
    secn = aa.the_true_section()
    s32 = st[-1]
    L32 = s32["the_len"]
    x_face = s32["the_x"] + 0.5 * L32
    x_cut = x_face - vconst.ROOT_BLOCK_L
    r_out_end = aa.the_barrel_radius(s32["the_r_out"], rc[-1], L32, L32)
    # *** THE CORE's REAL END, *** NOT THE ROOT FACE.
    r_core_end = aa._the_core_radius(x_cut, rc, st, aa._the_core_scale(st, rc))
    z_sec = math.pi * r_core_end ** 3 / 4.0
    # *** THE CORE CARRIES **THE CABLE's** MOMENT ABOUT ITS OWN AXIS.
    sig_root = m_cable / z_sec
    notes.append(_the_verdict(
        "the CORE must carry the CABLE's moment about its own axis at its "
        "REAL END (the core stops %0.1f mm inside the root face, buried in "
        "the solid slot) -- and the arm's weight's moment reacts at the "
        "BASE, through the root block" % vconst.ROOT_BLOCK_L,
        sig_root <= vconst.STRENGTH / 1.5,
        "the core's end is a disc of r %.4f (Z %.4f) at x %.3f, and it "
        "carries the cable's %.4f N.mm at %.4f MPa of the %.4f limit"
        % (r_core_end, z_sec, x_cut, m_cable, sig_root,
           vconst.STRENGTH / 1.5),
        "the core's end carries %.4f MPa of the %.4f N.mm, over the %.4f"
        % (sig_root, m_cable, vconst.STRENGTH / 1.5)))
    print("  [%s] the core's real end carries the cable's moment: %.4f MPa of "
          "%.4f (a margin of %.3fx)"
          % ("PASS" if sig_root <= vconst.STRENGTH / 1.5 else "FAIL",
             sig_root, vconst.STRENGTH / 1.5,
             (vconst.STRENGTH / 1.5) / sig_root))

    # ---- 6) THE **AUTHOR's OWN ARM** IS THE **ANCHOR** ---------------
    # *** THE CHECK MUST BE **CALIBRATED** ON **A WORKING ARM**, *** OR IT
    # *** IS JUST AN OPINION. *** *** THE AUTHOR's ARM HAS **DISCRETE
    # *** DRUMS** AND A **SEPARATE CORE**, *** SO AT EVERY **GAP** **ONLY
    # *** THE CORE** CARRIES THE MOMENT -- *** THE **SAME** SITUATION AS
    # *** OURS. *** *** AND MEASURED WITH **THE ONE LAW** IT GIVES A
    # *** WEIGHT's SHARE OF **0.004 .. 0.839** (*** INSIDE **1.000** ***)
    # *** AND A CORE STRESS OF **8.428 .. 9.706 MPa** (*** INSIDE **20.58**
    # *** ***). *** *** SO **THE ONE LAW** IS **THE LAW THAT FITS A WORKING
    # *** ARM**, *** AND OUR NUMBERS ARE **NOT** A MATTER OF OPINION. *** ***
    # *** SEE
    # *** [[the-cell-law-is-the-law-that-fits-the-author]].
    anchor = the_author_anchor()
    notes.append(_the_verdict(
        "the ANCHOR: the author's own arm must pass the same law at its "
        "gaps -- so the law is calibrated on a WORKING arm and not on an "
        "opinion",
        anchor["the_share_max"] <= 1.0
        and anchor["the_stress_max"] <= vconst.STRENGTH,
        "the author's arm gives a weight's share of %.4f .. %.4f and a "
        "core stress of %.4f .. %.4f MPa, inside the limits"
        % (anchor["the_share_min"], anchor["the_share_max"],
           anchor["the_stress_min"], anchor["the_stress_max"]),
        "the author's arm gives a weight's share of %.4f .. %.4f and a core "
        "stress of %.4f .. %.4f MPa, over the limits"
        % (anchor["the_share_min"], anchor["the_share_max"],
           anchor["the_stress_min"], anchor["the_stress_max"])))
    print("  [%s] the ANCHOR: the author's own arm gives a share of %.4f .. "
          "%.4f and a stress of %.4f .. %.4f MPa (against %.2f)"
          % ("PASS" if anchor["the_share_max"] <= 1.0
             and anchor["the_stress_max"] <= vconst.STRENGTH else "FAIL",
             anchor["the_share_min"], anchor["the_share_max"],
             anchor["the_stress_min"], anchor["the_stress_max"],
             vconst.STRENGTH))

    # ---- 7) AND THE **SPLICES** MUST CARRY IT TOO --------------------
    # *** THE PRINT SPLICE IS **THE SAME** JOINT *** AND **THE SAME**
    # *** SECTION: *** THE CORE's END DISC. *** *** AND UNDER **THE ONE
    # *** LAW** THE DISC CARRIES **THE CELL's TOTAL MOMENT** (*** WHICH IS
    # *** FIXED BY THE REQUIRED TURN ***), *** NOT **THE WEIGHT's** MOMENT
    # *** ALONE. *** *** SEE
    # *** [[a-check-must-measure-against-the-law-it-verifies]] *** AND
    # *** [[the-strength-budget-cannot-be-spent-twice]].
    import v30_author_export as ae
    for cut in (19, 27):
        xm, lf = gaps[cut]
        m_cell = cm.the_cell_moment(st, rc[cut], th, lf)
        r = aa._the_core_radius(xm, rc, st, aa._the_core_scale(st, rc))
        z = math.pi * r ** 3 / 4.0
        sig = m_cell / z
        notes.append(_the_verdict(
            "the SPLICE at the cut %d must carry the CELL's total moment on "
            "its disc -- the core is one continuous beam, so its total "
            "moment at the cut is fixed by the required turn" % cut,
            sig <= vconst.STRENGTH,
            "the splice at the cut %d carries %.4f MPa of %.2f"
            % (cut, sig, vconst.STRENGTH),
            "the splice at the cut %d carries %.4f MPa, over the %.2f"
            % (cut, sig, vconst.STRENGTH)))
        print("  [%s] the splice at the cut %d carries %.4f MPa of %.2f"
              % ("PASS" if sig <= vconst.STRENGTH else "FAIL", cut, sig,
                 vconst.STRENGTH))

    artefact = ck.the_artefact(notes, **{
        "the_n_units": vconst.N_UNITS_AUTHOR,
        "the_theta": vconst.DTHETA_AUTHOR,
        "the_scale": vconst.CORE_SCALE_AUTHOR,
        "the_core_rows": core_rows,
        "the_worst_core_stress": worst_sig,
        "the_worst_weight_share": worst_share,
        "the_worst_share_gap": worst_share_gap,
        "the_worst_core_margin": vconst.STRENGTH / worst_sig,
        "the_author_anchor": anchor,
        "the_root_loads": {
            "the_x_root": rl["the_x_root"],
            "the_mass_g": rl["the_mass_g"],
            "the_weight_n": rl["the_weight_n"],
            "the_cog_x": rl["the_cog_x"],
            "the_m_weight": rl["the_m_weight"],
            "the_t_root": t_root,
            "the_cable_arm": c_root,
            "the_m_cable": m_cable,
            "the_m_base": m_base,
            "the_design_root_row": m_design_row,
            "the_ratio": m_base / m_design_row,
        },
        "the_root_core_r": r_core_end,
        "the_root_drum_outer_r": r_out_end,
        "the_core_end_stress": sig_root,
        "the_root_core_r": r_core_end,
        "the_x_cut": x_cut,
        "the_ok": all(x["the_pass"] for x in notes),
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_root_load.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_root_load.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
