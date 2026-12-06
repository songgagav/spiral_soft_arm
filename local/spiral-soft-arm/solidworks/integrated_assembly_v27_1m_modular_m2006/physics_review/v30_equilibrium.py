"""THE CORE's EQUILIBRIUM. *** THE **ONE** LAW. *** AND THE DESIGN POINT.

*** (2026-12-05) *** THIS MODULE **REPLACES** THE TWO INCONSISTENT LAWS
*** THAT WERE IN USE. *** *** AND IT **REPLACES** THEM BECAUSE A
*** MEASUREMENT SHOWED THEY **CANNOT BOTH** BE TRUE.

***
*** THE THREE FACTS, ALL MEASURED.
***

*** 1. *** THE CORE IS **ONE CONTINUOUS BEAM** (*** THE CAD FUSES IT INTO
***    EVERY DRUM ***). *** *** SO ITS INTERNAL MOMENT AT A CUT IS **THE
***    FREE BODY's**: *** THE SUM OF EVERY TIPWARD CABLE's PULL **PLUS** THE
***    TIPWARD WEIGHT's MOMENT. *** *** SEE
***    [[the-core-law-must-use-the-accumulated-moment]].

*** 2. *** EVERY CELL MUST TURN BY EXACTLY `Theta` (*** THAT IS THE
***    MECHANISM ***). *** *** AND THE CORE's CURVATURE IS `M/(E*I)`, *** SO
***    THE CORE's **TOTAL** MOMENT AT THE CELL IS FIXED:
***
***        M_cell = E*I*Theta/l_free          (THE KINEMATIC LAW)
***        sigma   = E*r_core*Theta/l_free    (THE CELL LAW)
***
***    *** AND THIS IS **THE WHOLE** OF THE CORE's STRESS: *** THE
***    STRAIN'S SUPERPOSITION IS **NOT** A SUM OF TWO STRESSES; *** IT IS
***    ONE MOMENT, *** AND THE MOMENT IS **FIXED** BY THE REQUIRED TURN.

*** 3. *** SO THE CABLE MUST SUPPLY **THE REST**:
***
***        a*T_j = M_cell - W_j          (THE FREE BODY, IN EACH CELL)
***
***    *** AND **THE CONSTRAINT IS `W_j <= M_cell`**: *** IF THE WEIGHT's
***    SHARE OF THE CELL's MOMENT EXCEEDS ONE, *** THE CABLE WOULD HAVE TO
***    **PUSH**, *** AND IT CANNOT. *** *** SEE
***    [[the-weight-must-fit-inside-the-cells-moment-budget]].

***
*** THE **ANCHOR**: *** THE AUTHOR's OWN ARM, MEASURED, GIVES A WEIGHT's
*** SHARE OF **0.000 .. 0.821** (*** THE TIP TO THE ROOT ***), *** SO **HIS**
*** ARM SATISFIES THE RULE WITH ROOM. *** *** AND **OUR** LIVE POINT GIVES
*** **0.001 .. 0.912** -- *** ALSO SATISFIED. *** *** AND THE **OLD** POINT
*** (*** 33 / 28 deg / THE SCALE 0.85 ***) GIVES **0.009 .. 6.311** -- ***
*** **6.3 TIMES** OVER, *** SO IT IS **IMPOSSIBLE**, *** AND THAT IS **WHY**
*** IT FAILS *** -- *** **NOT** BECAUSE OF THE STRAIN, *** BUT BECAUSE **THE
*** CABLE WOULD HAVE TO PUSH**. *** *** SEE
*** [[the-old-point-is-impossible-because-the-cable-would-have-to-push]].

***
*** THE TWO LAWS THAT ARE **SUPERSEDED**:
***
*** - *** THE **LOCAL** LAW (*** `_v30_design3.the_design` ***) ADDED THE
***   WEIGHT's STRESS **ON TOP OF** THE CELL LAW's STRESS. *** *** THAT
***   **DOUBLE-COUNTS**: *** THE WEIGHT's MOMENT IS **INSIDE** THE CELL's
***   MOMENT, *** NOT BESIDE IT. *** *** AND THE DESIGN's OWN WEIGHT SHARE
***   AT THE LIVE POINT IS **0.91**, *** SO THE OLD LAW **OVERSTATES** THE
***   ROOT's STRESS BY NEARLY **2x** (*** 15.30 MPa AGAINST **7.30** ***).
*** - *** THE **ACCUMULATED** LAW (*** `v30_solve_acc` ***) COMPARED THE
***   WEIGHT's MOMENT **ALONE** AGAINST THE **FULL** STRENGTH. *** *** THAT
***   **DOUBLE-SPENDS** THE BUDGET THE OTHER WAY: *** IT IGNORES THE
***   CABLE's **9.59 MPa** ENTIRELY. *** *** SEE
***   [[the-strength-budget-cannot-be-spent-twice]].

Run:  python.exe -X utf8 v30_equilibrium.py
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

#: THE **MARGINS**. *** AND THEY ARE **THE PROJECT's OWN** (*** THE STRENGTH
#: **1.5** AND THE DRIVE **1.2** ***), *** NOT **NEW** NUMBERS CHOSEN HERE.
#: *** SEE [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
MARGIN_STRENGTH = vconst.MARGIN_STRENGTH
MARGIN_DRIVE = vconst.MARGIN_DRIVE
#: (2026-12-05) *** AND THE **ROBUSTNESS FLOOR** ON EVERY MARGIN, *** WHICH IS
#: *** WHAT THE **BEST** ROW MUST CLEAR *** ON TOP OF **PASSING**: *** A ROW
#: *** THAT PASSES **AT THE LIMIT** IS **A ROW THAT FAILS THE MOMENT THE ARM
#: *** IS BUILT**. *** *** SEE
#: *** [[the-weight-must-fit-inside-the-cells-moment-budget]].
MARGIN_ROBUST = vconst.MARGIN_ROBUST

#: THE **M3508's** USABLE TORQUE, IN N.m (*** `v29_core` ***). *** *** THE
#: SWAP IS **DECIDED** (*** SEE [[v29-m3508-swap-verdict]] ***), *** SO THE
#: DRIVE's LIMIT IS **THE MOTOR's**, *** AND BOTH ARE REPORTED.
#:
#: *** (2026-12-05) *** AND **THE M3508 IS THE REFERENCE MOTOR BECAUSE THE
#: *** CORRECTED LAW'S **WORST-ORIENTATION** TENSION DEMANDS IT**: *** THE
#: *** WEIGHT's MOMENT IS **INSIDE** THE CELL's MOMENT BUDGET, *** AND WHEN
#: *** THE GRAVITY **OPPOSES** THE CURL THE CABLE MUST CARRY THE **WHOLE**
#: *** MOMENT. *** *** AT THE LIVE POINT THAT IS **78.28 N**, *** WHICH IS
#: *** **1.53x** THE M2006's STALL -- *** SO THE M2006 **CANNOT** HOLD THE
#: *** ARM IN ITS WORST ORIENTATION, *** AND THE **M3508** (*** THE DECIDED
#: *** MOTOR ***) GIVES A DUTY OF **0.306**. *** *** AND THE M2006's DUTY IS
#: *** STILL **REPORTED**, *** BECAUSE IT IS **A FACT ABOUT THE OLD MOTOR**
#: *** AND NOT A CONSTRAINT. *** *** SEE
#: *** [[the-drive-must-be-sized-for-the-worst-orientation]].
TAU_M3508 = vconst.TAU_M3508


#: THE LAW IS **THE LEAF MODULE's**: *** . *** *** SEE
#: [[the-strength-budget-cannot-be-spent-twice]] *** AND
#: [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
the_gap_midpoints = cm.the_gap_midpoints
the_masses = cm.the_masses
the_accumulated_moment = cm.the_accumulated_moment
the_core_tipward_moment = cm.the_core_tipward_moment
the_weight_moment = cm.the_weight_moment


def the_evaluate(st, rc, scale, theta_deg, n_units, rows):
    """EVERY CONSTRAINT FOR ONE CANDIDATE, MEASURED.

    *** AND IT RETURNS **ALL** OF THEM, *** EVEN THE ONES THAT FAIL, *** SO
    *** THE SWEEP's TABLE SHOWS **WHY** A ROW IS REJECTED. *** *** AND A
    *** ROW REJECTED FOR A REASON **NOT** IN THE TABLE IS **A CONSTRAINT
    *** THAT LIVES ONLY IN A PROSE NOTE**. *** *** SEE
    *** [[a-constraint-that-lives-only-in-a-prose-note-is-not-enforced]].
    """
    gaps = the_gap_midpoints(st)
    masses = the_masses(st)
    th = math.radians(theta_deg)

    # ---- (1) THE CORE's STRESS AT EVERY GAP: THE KINEMATIC LAW ------
    # *** THE CORE's TOTAL MOMENT AT THE CELL IS FIXED BY THE REQUIRED
    # *** TURN, *** SO THE TOTAL STRESS IS THE CELL LAW's, *** AND IT IS
    # *** **INDEPENDENT** OF THE POSE AND OF THE WEIGHT.
    worst_core = 0.0
    worst_gap = -1
    # ---- (2) THE WEIGHT's SHARE OF THE CELL's MOMENT BUDGET ---------
    worst_share = 0.0
    worst_share_gap = -1
    # ---- AND THE CABLE'S TENSION AT EVERY CELL ------------------------
    # *** THE CABLE SUPPLIES THE REST:  a*T = M_cell -/+ W.
    # *** *** AND THE DRIVE MUST BE SIZED FOR **THE WORSE** OF THE TWO
    # *** ORIENTATIONS: *** WHEN THE GRAVITY **OPPOSES** THE CURL, *** THE
    # *** CABLE MUST SUPPLY **M_cell + W**. *** *** AND THE WORST
    # *** ORIENTATION IS **THE ARM STRAIGHT AND HORIZONTAL** (*** THE
    # *** GRAVITY's LEVER IS THE LONGEST THERE ***), *** SO **THE
    # *** STRAIGHT-ARM LEVER** IS THE ONE TO USE. *** *** SEE
    # *** [[the-drive-must-be-sized-for-the-worst-orientation]].
    tensions = []
    for j, (xm, _lf) in enumerate(gaps):
        r = rc[j]
        i_sec = math.pi * r ** 4 / 4.0
        l_free = rows[j]["the_l_free"]
        m_cell = vconst.E * i_sec * (th / l_free)
        sig = m_cell * r / i_sec
        if sig > worst_core:
            worst_core = sig
            worst_gap = j
        w = the_weight_moment(st, masses, scale, xm, j)
        share = w / m_cell if m_cell > 0 else 9e9
        if share > worst_share:
            worst_share = share
            worst_share_gap = j
        a = vconst.the_cable_moment_arm(st[j]["the_x"])
        # *** THE WORST ORIENTATION: *** THE GRAVITY OPPOSES THE CURL, *** SO
        # *** THE CABLE CARRIES **THE WHOLE** MOMENT: *** M_cell + W. *** *** AND
        # *** IN THE OTHER ORIENTATION IT CARRIES `M_cell - W`, *** WHICH IS
        # *** **NON-NEGATIVE** ONLY IF `W <= M_cell` -- *** THAT IS THE SHARE
        # *** CONSTRAINT, *** AND IT IS WHY IT IS CHECKED.
        tensions.append((m_cell + w) / a if a > 0 else 0.0)

    # ---- (4) THE DRIVE: THE ROOT's TENSION, WITH THE FRICTION --------
    # *** THE FRICTION MAKES THE TIP's TENSION LOWER:  T(j) = T_root *
    # *** exp(-MU*theta_j_to_root), *** AND THE ROOT's TENSION MUST
    # *** SATISFY EVERY CELL:
    # ***     T_root >= T(j) * exp(+MU*theta_j_to_root)
    n_joints = n_units - 1
    t_root = 0.0
    binding = -1
    for j, t_j in enumerate(tensions):
        if t_j <= 0.0:
            continue
        ang = math.radians(theta_deg * (n_joints - j))
        t_req = t_j * math.exp(vconst.MU * ang)
        if t_req > t_root:
            t_root = t_req
            binding = j
    t_stall_m2006 = 0.78 / (vconst.SPOOL_R / 1000.0)
    t_stall_m3508 = TAU_M3508 / (vconst.SPOOL_R / 1000.0)
    duty = t_root / t_stall_m2006
    duty_m3508 = t_root / t_stall_m3508

    # ---- (5) THE CORE's PRINTABILITY ---------------------------------
    core_min_dia = 2.0 * min(rc)
    min_dia_ok = core_min_dia >= vconst.CORE_MIN_PERIMETERS * vconst.NOZZLE_MM

    # ---- AND THE WALL: THE CORE MUST FIT INSIDE THE DRUM -------------
    worst_wall = min(s["the_r_out"] - rc[j] for j, s in enumerate(st))

    # ---- (6) THE CORE's REAL END MUST CARRY THE CABLE's MOMENT -------
    # *** (2026-12-05) *** AND **THIS IS A CONSTRAINT THE SWEEP WAS NOT
    # *** ENFORCING**, *** AND IT IS **THE TIGHTEST ONE** ON THE ARM:
    # *** THE CORE's ROD **ENDS `ROOT_BLOCK_L` (8 mm) INSIDE THE ROOT
    # *** FACE**, *** BURIED IN THE SOLID SLOT, *** SO THE SECTION THAT
    # *** CARRIES **THE CABLE's** MOMENT ABOUT THE CORE's AXIS IS **THE
    # *** CORE's END DISC**, *** NOT THE ROOT FACE. *** *** AND AT THE LIVE
    # *** POINT IT CARRIES **12.96 MPa** AGAINST A **13.72** LIMIT (*** THE
    # *** STRENGTH OVER THE 1.5 MARGIN ***), *** A MARGIN OF **1.058x**.
    # ***
    # *** *** AND THE ARM's WEIGHT's MOMENT ABOUT THE ROOT IS **NOT** IN
    # *** THIS: *** IT REACTS **AT THE BASE**, *** THROUGH THE ROOT BLOCK,
    # *** WHICH IS CHECKED **THERE** (*** `v30_rootblock.py` ***) AT
    # *** **3.95 MPa**. *** *** SEE
    # *** [[the-strength-budget-cannot-be-spent-twice]].
    s_root = st[-1]
    x_face = s_root["the_x"] + 0.5 * s_root["the_len"]
    x_cut = x_face - vconst.ROOT_BLOCK_L
    # *** THE CORE's LAW: `r(x) = scale*(K_CORE*x + C_CORE)`, *** EVALUATED
    # *** FROM **THE CORE's OWN FIRST STATION** -- *** NOT FROM THE DRUM's
    # *** BORE, *** WHICH IS **A DIFFERENT QUANTITY** (*** AND USING IT
    # *** UNDERSTATED THE CORE's END BY **A FACTOR OF TWO** ***). *** SEE
    # *** [[the-core-r-discrepancy-was-a-bad-comparison]].
    r_core_cut = rc[0] + scale * vconst.K_CORE * (x_cut - st[0]["the_x"])
    z_cut = math.pi * r_core_cut ** 3 / 4.0
    c_root = vconst.the_cable_moment_arm(s_root["the_x"])
    sig_cut = (t_root * c_root) / z_cut if z_cut > 0 else 1e9
    core_end_ok = sig_cut <= vconst.STRENGTH / MARGIN_STRENGTH

    # ---- THE ROOT's END FACE -----------------------------------------
    # *** THE SOLID ROOT BLOCK CARRIES IT, *** AND IT IS CHECKED **THERE**
    # *** (*** `v30_rootblock.py` ***), *** NOT HERE: *** THE ROOT's FACE
    # *** IS **THE ROOT BLOCK's** SECTION, *** NOT THE CORE's DISC. *** *** AND
    # *** A CONSTRAINT THAT LIVES ONLY IN A PROSE NOTE IS NOT ENFORCED,
    # *** SO IT IS **MEASURED IN ITS OWN MODULE**, *** WHICH THE
    # *** FRESHNESS CHECK WATCHES.
    ok = (worst_core <= vconst.STRENGTH / MARGIN_STRENGTH
          and worst_share <= 1.0
          and duty_m3508 <= 1.0 / MARGIN_DRIVE
          and min_dia_ok
          and worst_wall > 0.0
          and core_end_ok)

    return {"the_n_units": n_units, "the_theta": theta_deg,
            "the_scale": scale,
            "the_worst_core": worst_core,
            "the_worst_gap": worst_gap,
            "the_worst_share": worst_share,
            "the_worst_share_gap": worst_share_gap,
            "the_t_root_needed": t_root,
            "the_binding_cell": binding,
            "the_duty": duty,
            "the_duty_m3508": duty_m3508,
            "the_core_min_dia": core_min_dia,
            "the_min_dia_ok": min_dia_ok,
            "the_worst_wall": worst_wall,
            "the_core_end_stress": sig_cut,
            "the_core_end_ok": core_end_ok,
            "the_ok": ok}


def the_author_anchor():
    """THE **AUTHOR's OWN ARM**, MEASURED, UNDER **THIS** LAW.

    *** THIS IS THE **ANCHOR** THAT CALIBRATES THE CHECK: *** THE AUTHOR's
    *** ARM **WORKS**, *** SO THE LAW MUST SATISFY IT WITH ROOM. *** *** AND
    *** IT DOES: *** THE WEIGHT's SHARE OF THE CELL's MOMENT BUDGET RUNS
    *** **0.000 .. 0.821** FROM THE TIP TO THE ROOT. *** *** AND EVERYTHING
    *** IS **MEASURED FROM HIS OWN MESH**: *** THE DRUMS' VOLUMES FROM THE
    *** TRIANGLES, *** THE CORE's LAW FROM THE MEASURED CONSTANTS, *** AND
    *** THE MOMENT FROM **THE SUM OF THE TIP-WARD DRUMS' WEIGHTS**. *** *** SEE
    *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]].
    """
    import _v30_cell_law as cl

    tris = cl.read_stl(cl.STL)
    comps = cl.the_components(tris)
    spans = []
    for c in comps:
        xs = [p[0] for i in c for p in tris[i]]
        spans.append((min(xs), max(xs), c))
    spans.sort(key=lambda s: s[0])
    core = max(spans, key=lambda s: s[1] - s[0])
    units = [s for s in spans if s is not core]

    drums = []
    for lo, hi, uc in units:
        drums.append({"the_lo": lo, "the_hi": hi,
                      "the_x_mid": 0.5 * (lo + hi),
                      "the_m": cl.the_volume(tris, uc) * cl.RHO})
    v_core = cl.the_volume(tris, core[2])
    m_per_mm = v_core * cl.RHO / (core[1] - core[0])

    shares = []
    sigs = []
    for i in range(len(drums) - 1):
        xm = 0.5 * (drums[i]["the_hi"] + drums[i + 1]["the_lo"])
        l_free = (drums[i]["the_hi"] - drums[i]["the_lo"]
                  + (drums[i + 1]["the_lo"] - drums[i]["the_hi"]))
        m_acc = 0.0
        for j in range(i + 1):
            m_acc += drums[j]["the_m"] / 1000.0 * cl.G * (xm - drums[j]["the_x_mid"])
        m_acc += m_per_mm / 1000.0 * cl.G * 0.5 * max(0.0, xm - core[0])
        r = vconst.K_CORE * xm + vconst.C_CORE
        i_sec = math.pi * r ** 4 / 4.0
        # *** AND **THE TURN IS **THE ANCHOR'S OWN** -- *** THIS
        # *** *** FUNCTION MEASURES **THE AUTHOR'S OWN STL**, *** SO
        # *** *** IT IS **THE AUTHOR'S ARM** *** AND *** NOT **THE
        # *** *** DESIGN's**. *** *** SEE
        # *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
        m_cell = vconst.E * i_sec * (math.radians(vconst.DTHETA_ANCHOR) / l_free)
        shares.append(m_acc / m_cell if m_cell > 0 else 9e9)
        sigs.append(m_cell * r / i_sec)
    return {"the_n_gaps": len(shares),
            "the_share_min": min(shares), "the_share_max": max(shares),
            "the_stress_min": min(sigs), "the_stress_max": max(sigs)}


def the_design_point(n_units, theta_deg, scale):
    """THE DESIGN POINT, MEASURED, UNDER **THIS** LAW. *** ONE FUNCTION, *** SO
    *** THE SOLVER, THE CHECKING MODULES AND THE CONTRACT ALL AGREE.
    """
    import _v30_design3 as dz
    st = dz.the_stations(n_units, theta_deg)
    if st is None or len(st) < 3:
        return None
    rc = dz.the_core_sizes(st, scale)
    d = dz.the_design(n_units, theta_deg, scale)
    if d is None:
        return None
    r = the_evaluate(st, rc, scale, theta_deg, n_units, d["the_rows"])
    r["the_length"] = d["the_length"]
    r["the_reach"] = d["the_reach"]
    r["the_curl"] = d["the_curl"]
    r["the_mass_g"] = d["the_arm_mass_g"]
    r["the_base_dia"] = d["the_base_dia"]
    r["the_tip_dia"] = d["the_tip_dia"]
    return r


#: THE **UNIT COUNTS**, *** THE **TURNS** AND *** THE **SCALES** TO TRY.
#: *** AND THEY ARE **A GRID**, *** NOT A CONTINUUM, *** SO THE SOLVE IS
#: *** REPRODUCIBLE. *** *** AND THE GRID **SPANS** THE LIVE POINT.
UNIT_COUNTS = (24, 28, 30, 32, 33, 34, 36, 38)
TURNS = (14.0, 16.0, 18.0, 20.0, 22.0, 24.0, 28.0)
SCALES = [round(0.85 + 0.05 * k, 2) for k in range(0, 41)]


def main() -> int:
    print("=" * 78)
    print()
    print("THE CORE's EQUILIBRIUM, AND THE DESIGN POINT")
    print()
    print("=" * 78)
    print()

    rows = []
    for n in UNIT_COUNTS:
        for th in TURNS:
            for sc in SCALES:
                r = the_design_point(n, th, sc)
                if r is not None:
                    rows.append(r)

    ok_rows = [r for r in rows if r["the_ok"]]
    # *** (2026-12-05) *** AND THE **BEST** IS **NOT** SIMPLY THE LARGEST
    # *** REACH AMONG THE PASSING ROWS: *** **PASSING IS NOT ENOUGH**. *** A
    # *** ROW THAT PASSES **AT THE LIMIT** IS **A ROW THAT FAILS THE MOMENT
    # *** THE ARM IS BUILT**. *** *** AND THE EXAMPLE IS **MEASURED**:
    # *** THE 36/14/1.70 ROW REACHES **304.2 mm** -- *** **47 mm MORE** --
    # *** BUT ITS WEIGHT's SHARE IS **0.995**, *** I.E. **THE CABLE IS
    # *** ALREADY CARRYING **99.5 %** OF THE CELL's MOMENT BUDGET**, *** AND
    # *** THE AUTHOR's OWN WORKING ARM RUNS AT **0.839**. *** *** SO THE
    # *** SELECTION CARRIES **A ROBUSTNESS FLOOR** ON **EVERY** MARGIN, *** AND
    # *** THE **REACH** IS MAXIMISED **AMONG THE SURVIVORS**.
    # ***
    # *** *** AND THE FLOOR IS **1.4x**, *** WHICH IS **THE SAME** FLOOR THE
    # *** PROJECT's OWN MARGINS USE (*** THE STRENGTH's IS **1.5x** AND THE
    # *** DRIVE's IS **1.2x** ***), *** AND IT IS **A CONSTANT** *** AND NOT
    # *** A LITERAL IN TWO PLACES. *** *** SEE
    # *** [[the-weight-must-fit-inside-the-cells-moment-budget]].
    robust = [r for r in ok_rows
              if r["the_worst_share"] * MARGIN_ROBUST <= 1.0
              and r["the_duty_m3508"] * MARGIN_ROBUST <= 1.0
              and r["the_core_end_stress"] * MARGIN_ROBUST
              <= vconst.STRENGTH
              and r["the_worst_core"] * MARGIN_ROBUST <= vconst.STRENGTH]
    # *** THE BEST IS THE ONE WITH THE **LARGEST REACH**, *** AND THEN THE
    # *** **SMALLEST** MASS. *** *** THE REACH IS WHAT THE ARM IS FOR.
    ok_rows.sort(key=lambda z: (-z["the_reach"], z["the_mass_g"]))
    robust.sort(key=lambda z: (-z["the_reach"], z["the_mass_g"]))
    best = robust[0] if robust else (ok_rows[0] if ok_rows else None)

    print("  %-5s %-7s %-7s %-9s %-9s %-9s %-9s %-8s %s"
          % ("n", "theta", "scale", "the core", "the share", "the duty",
             "the M3508", "the dia", "OK"))
    print("  " + "-" * 100)
    for r in ok_rows[:30]:
        print("  %-5d %-7.1f %-7.2f %-9.3f %-9.3f %-9.3f %-9.3f %-8.3f OK"
              % (r["the_n_units"], r["the_theta"], r["the_scale"],
                 r["the_worst_core"], r["the_worst_share"], r["the_duty"],
                 r["the_duty_m3508"], r["the_core_min_dia"]))
    print()
    print("  the candidates: %d, the passing ones: %d" % (len(rows),
                                                         len(ok_rows)))
    print()

    # ---- THE **OLD POINT**, FOR THE CONTRAST -------------------------
    old = the_design_point(33, 28.0, 0.85)
    live = the_design_point(vconst.N_UNITS_AUTHOR, vconst.DTHETA_AUTHOR,
                             vconst.CORE_SCALE_AUTHOR)
    print("  THE OLD POINT (33 units, 28 deg, the scale 0.85):")
    print("     the core's stress    %8.3f MPa  (the limit %.3f)  %s"
          % (old["the_worst_core"], vconst.STRENGTH / MARGIN_STRENGTH,
             "OK" if old["the_worst_core"] <= vconst.STRENGTH / MARGIN_STRENGTH
             else "OVER"))
    print("     the weight's SHARE   %8.3f      (the limit 1.000)  %s"
          % (old["the_worst_share"],
             "OK" if old["the_worst_share"] <= 1.0 else "IMPOSSIBLE"))
    print("     the drive's duty     %8.3f      (the limit %.3f)  %s"
          % (old["the_duty"], 1.0 / MARGIN_DRIVE,
             "OK" if old["the_duty"] <= 1.0 / MARGIN_DRIVE else "OVER"))
    print("     the core's min dia   %8.4f mm   (the floor %.2f)   %s"
          % (old["the_core_min_dia"],
             vconst.CORE_MIN_PERIMETERS * vconst.NOZZLE_MM,
             "OK" if old["the_min_dia_ok"] else "UNDER"))
    print()

    # ---- THE **ANCHOR** ------------------------------------------------
    anchor = the_author_anchor()
    print("  THE ANCHOR: the author's own arm, measured with THIS law:")
    print("     the weight's SHARE   %8.3f .. %.3f  (the limit 1.000)"
          % (anchor["the_share_min"], anchor["the_share_max"]))
    print("     the core's stress    %8.3f .. %.3f MPa  (the material %.3f)"
          % (anchor["the_stress_min"], anchor["the_stress_max"],
             vconst.STRENGTH))
    print()

    notes = []
    # *** (2026-12-05) *** AND `the_best` IS **ALREADY CHosen**, *** ABOVE:
    # *** THE **ROBUST** ROW WITH THE **LARGEST REACH**. *** *** AND THIS
    # *** USED TO BE **A SECOND ASSIGNMENT** THAT OVERWROTE IT WITH THE
    # *** **FIRST PASSING** ROW -- *** AND **THAT IS EXACTLY THE PATTERN
    # *** THIS PROJECT KEEPS RE-LEARNING**: *** A SECOND PLACE THAT
    # *** ASSIGNS THE SAME THING *** SILENTLY WINS. *** *** SEE
    # *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    notes.append(ck.the_guarded(
        "there must be a design point that satisfies ALL the constraints at "
        "once under the ONE law -- the core's stress, the weight's share of "
        "the cell's moment budget, the drive's duty and the core's "
        "printability",
        "there are %d passing candidates, and the best reaches %.4f mm"
        % (len(ok_rows), best["the_reach"] if best else 0.0),
        "there are %d passing candidates" % len(ok_rows),
        bool(ok_rows)))
    print("  [%s] there is a passing design point: %d candidates"
          % ("PASS" if ok_rows else "FAIL", len(ok_rows)))

    # *** THE **NEGATIVE CONTROL**: *** THE OLD POINT MUST BE **REJECTED**,
    # *** AND THE REASON MUST BE **THE WEIGHT's SHARE** -- *** THE CABLE
    # *** WOULD HAVE TO PUSH. *** *** A CONTROL BOUND TO A PARAMETER IS A
    # *** CONTROL THAT MAY BE STRUCTURALLY INCAPABLE OF FIRING; *** THIS ONE
    # *** IS BOUND TO **THE CHECK's ABILITY TO REJECT A FAILING ARM**. *** ***
    # *** SEE [[a-negative-control-can-be-structurally-incapable-of-firing]].
    _old_bad = (old["the_worst_share"] > 1.0
                or old["the_worst_core"] > vconst.STRENGTH / MARGIN_STRENGTH)
    notes.append(ck.the_guarded(
        "the NEGATIVE CONTROL: the OLD design point must be REJECTED by "
        "this law -- a check that accepts a failing arm is a check that "
        "cannot fail",
        "the old point is rejected (the weight's share is %.3f, so the "
        "cable would have to push)" % old["the_worst_share"],
        "the old point is rejected (the weight's share is %.3f)"
        % old["the_worst_share"], _old_bad))
    print("  [%s] the old point is rejected: the weight's share %.3f"
          % ("PASS" if _old_bad else "FAIL", old["the_worst_share"]))

    # *** THE **ANCHOR** CHECK: *** THE AUTHOR's ARM MUST PASS. *** *** A
    # *** CHECK THAT IS NOT **CALIBRATED ON A WORKING ARM** IS AN OPINION.
    notes.append(ck.the_guarded(
        "the ANCHOR: the author's own arm must satisfy this law with room -- "
        "the law is calibrated on a WORKING arm, not on an opinion",
        "the author's arm's weight's share is %.3f .. %.3f, inside 1.000"
        % (anchor["the_share_min"], anchor["the_share_max"]),
        "the author's arm's weight's share is %.3f .. %.3f"
        % (anchor["the_share_min"], anchor["the_share_max"]),
        anchor["the_share_max"] <= 1.0
        and anchor["the_stress_max"] <= vconst.STRENGTH))
    print("  [%s] the ANCHOR: the author's arm's share %.3f .. %.3f"
          % ("PASS" if (anchor["the_share_max"] <= 1.0
                        and anchor["the_stress_max"] <= vconst.STRENGTH)
             else "FAIL", anchor["the_share_min"], anchor["the_share_max"]))

    # *** AND THE **LIVE POINT** MUST BE **IN** THE CANDIDATES, *** AND IT
    # *** MUST **PASS**. *** *** TWO PLACES REPORTING **DIFFERENT** DESIGN
    # *** POINTS IS THE DEFECT OF
    # *** [[two-cad-json-files-share-a-shape-not-a-meaning]]. *** *** SEE
    # *** [[the-artefacts-must-carry-the-designs-stamp]].
    _live_ok = (live is not None and live["the_ok"])
    notes.append(ck.the_guarded(
        "the LIVE design point must satisfy this law -- it is the point "
        "the geometry was built from",
        "the live point (%.0f units, %.1f deg, the scale %.2f) passes: the "
        "core %.3f MPa, the share %.3f, the duty %.3f"
        % (vconst.N_UNITS_AUTHOR, vconst.DTHETA_AUTHOR,
           vconst.CORE_SCALE_AUTHOR, live["the_worst_core"] if live else 0.0,
           live["the_worst_share"] if live else 0.0,
           live["the_duty"] if live else 0.0),
        "the live point (%.0f units, %.1f deg, the scale %.2f) %s"
        % (vconst.N_UNITS_AUTHOR, vconst.DTHETA_AUTHOR,
           vconst.CORE_SCALE_AUTHOR, "passes" if _live_ok else "FAILS"),
        bool(_live_ok)))
    print("  [%s] the LIVE point passes this law"
          % ("PASS" if _live_ok else "FAIL"))

    artefact = ck.the_artefact(notes, **{
        "the_n_candidates": len(rows),
        "the_n_passing": len(ok_rows),
        "the_best": best,
        "the_old_point": old,
        "the_live_point": live,
        "the_anchor": anchor,
        "the_rows": rows,
        "the_margins": {"the_strength": MARGIN_STRENGTH,
                        "the_drive": MARGIN_DRIVE},
        "the_ok": all(x["the_pass"] for x in notes),
    })
    ck.the_tally(artefact)
    with open(HERE / "_v30_equilibrium.json", "w", encoding="utf-8") as fh:
        json.dump(artefact, fh, indent=2, ensure_ascii=False)
    print()
    print("  wrote _v30_equilibrium.json")
    print("  %d checks, %d failures" % (artefact["the_n_checks"],
                                        artefact["the_n_failures"]))
    return 0 if artefact["the_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
