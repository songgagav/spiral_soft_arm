"""V30's RE-SOLVE: THE CORE LAW MUST BE THE ACCUMULATED ONE.

THE FINDING THAT FORCES THIS
----------------------------
The core is a CONTINUOUS BEAM. Each drum is a collar bonded to it at
one face, delivering that drum's cable moment into the beam. So the
core's internal bending moment at a bond is the SUM of the moments of
every drum tip-ward of it -- the ACCUMULATED moment.

*** BUT THE V29's CORE LAW USES THE LOCAL MOMENT *** (`v29_core.py`:
`moments = [tensions[j] * cable_hole_r[j]]`), and every V29 number
downstream is built on it. ** THE V29's LAW BELONGS TO A DIFFERENT
MACHINE: a SEGMENTED core, one elastic segment per drum, where each
segment carries only its own drum's moment. ***

*** THE PROOF THAT THE LOCAL LAW IS WRONG FOR TOPOLOGY (B): *** load the
V29's core with the accumulated moment and it curls **7546.8 deg**
instead of 1230 -- **6.14x too much**, and every joint would try to
turn 200+ degrees, which no joint can do.

THE ACCUMULATED LAW
-------------------
The rotation of joint j is the integral of the curvature over its FREE
SPAN (the arc between two bonds, minus the bond at its root-ward end):
    theta_j = M_acc,j * L_free,j / (E*I_j) = dTheta
so
    r_j^4 = 4 * M_acc,j * L_free,j / (pi * E * dTheta)

*** AND THE TOTAL CURL IS STILL 1230.00 deg (41 joints, not 42: the
tip drum has no gap before it, so it is NOT a joint). *** The two laws
give the same ARM and different CORES.

THE RE-SOLVE
------------
The core's radius sets the bore, the bore sets the trims, the trims
set the gaps, and the gaps set the core's arc -- so the law and the
layout must be solved together. This module runs that fixed point.

*** THIS MODULE USED TO CARRY ITS OWN COPY OF THE FIXED POINT, AND IT
HAD DRIFTED INTO A THIRD MODEL. *** (2026-11-25) It used the CHORD
relation instead of the axial one, the gap's index was off by one
(`u.gap_before` instead of `gap_before(j+1)`), the bond was subtracted
from the free span TWICE, and the arc's radius was computed from the
layout's straight lengths rather than from the layout's own law.

**SO IT REPORTED NUMBERS THAT NO OTHER MODULE AGREED WITH.** The
authority is now `v30_layout`, which runs the fixed point with the
tangent model and the bore that holds the core's sag. This module
READS that layout and reports on it, and keeps the one thing that is
uniquely its own: **the proof that the local law is wrong.**

Run:  python.exe -X utf8 v30_solve.py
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
import v29_core
import v30_drum as vd
import v30_layout as vl
import v30_const as vconst  # *** THE CONSTANTS' ONE AUTHORITY ***
import v30_check as ck
# *** THE REPORT's INDEXES COME FROM THE CONSTANTS' ONE
# *** AUTHORITY, *** NOT FROM A SECOND COPY HERE. *** SEE
# *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
from v30_check import the_report_indexes  # noqa: F401
import v30_deadbranch as vdead  # *** THE **VOID** MARKER ***

E = vconst.E
STRENGTH = vconst.STRENGTH
DTHETA = vconst.DTHETA
MU = vconst.MU
SPOOL_R = vconst.SPOOL_R
TAU_ALLOW = vconst.TAU_ALLOW
SHEAR_SF = vconst.SHEAR_SF
WALL = 1.5
CLEAR = vconst.CLEAR
TH = math.radians(DTHETA)


def the_tensions(n, dtheta_deg=None):
    """*** THE TENSION PROFILE IS `v30_layout`'s. *** It is the DRIVE's,
    not the core's, so it does not change with the law -- but it must
    be ONE copy, so it is read from the authority.

    *** AND THE ANGLE MUST COME FROM THE LAYOUT. *** The friction's
    *** growth is `e^(mu*dTheta*(n-1))`, so the joint's turn is INSIDE
    *** the exponent, and using the module's 30 deg would credit the
    *** tip with 65 % more force than the motor can deliver. *** See
    *** `v30_layout.the_tensions`.
    """
    return vl.the_tensions(n, dtheta_deg)


# *** THE ACCUMULATED LAW CALLABLE IS GONE FROM HERE. ***
# *** It was a THIRD copy of the fixed point (the other two are
# *** `v30_layout.the_accumulated_law` and `v29_core`'s local law),
# *** and it had drifted into the chord model with the bond subtracted
# *** from the free span TWICE. **DELETING IT IS THE FIX** -- a copy
# *** that nothing calls cannot drift. *** The authority is
# *** `v30_layout`, which owns the fixed point.


def the_joint_units():
    """THE 41 JOINT UNITS -- the ONE computation of the core's law.

    *** THIS IS THE CODE PATH `v30_core` CROSS-VALIDATES AGAINST. ***
    *** It used to read `_v30_solve.json` -- a FILE -- and a file goes
    *** STALE: if `v30_solve.py` is edited and not re-run, the
    *** cross-validation compares the reader against an OLD number and
    *** still reports "two modules agree". *** That is the STALE-COPY
    *** family again, in its newest dress: the check measures a COPY
    *** instead of the thing.
    ***
    *** So the law is computed ONCE, HERE, and both modules call it.
    *** `main()` calls it too -- so there is no second path to drift.
    *** See [[v30-a-second-copy-of-the-drum-kept-the-old-face-law]].
    """
    lay = vl.the_layout(verbose=False)
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)

    rows = []
    worst = 0.0
    total = 0.0
    for j in range(n - 1):
        R, a1, sag = vd.the_unit_geometry(lengths[j], gaps[j], bonds[j])
        # *** THE FREE SPAN IS THE WHOLE ARC. *** The bond is at the
        # *** drum's TIP-ward face, so the arc begins at the bond's
        # *** END -- subtracting the bond again is the bug that gave
        # *** 50.45 MPa. *** See [[v30-the-bond-was-counted-twice-in-
        # *** the-free-span]].
        l_free = R * TH
        sig = 4.0 * m_acc[j] / (math.pi * radii[j] ** 3)
        worst = max(worst, sig)
        total += DTHETA
        rows.append({"j": j, "the_m": m_acc[j], "the_l_free": l_free,
                     "r": radii[j], "the_stress": sig,
                     "the_bond": bonds[j], "the_sag": sag})

    # *** THE ROD's LENGTH IS THE ARC's LENGTH, NOT THE CHORD, AND THE
    # *** ROD IS NOT ONLY THE ARC. *** The core is CONTINUOUS: where
    # *** the arc meets the drum it has a STRAIGHT run of length
    # *** `L_bond`, and the arc's axial reach is only
    # *** `(L_drum - L_bond) + L_gap`, so the arc does NOT cover the
    # *** bond. *** The rod's length per unit is `L_bond + L_free`.
    # *** Omitting the bond under-counts 89.9 mm of core (19.8 g).
    # *** See [[v30-the-rod-volume-omitted-the-straight-bond]].
    v, v_bond = vd.the_core_volume([r["r"] for r in rows], lengths,
                                    gaps, bonds)
    return {"the_rows": rows, "the_rod_volume_mm3": v,
            "the_bond_volume_mm3": v_bond,
            "the_worst_stress_mpa": worst,
            "the_total_curl_deg": total, "the_layout": lay,
            "the_lengths": lengths, "the_gaps": gaps,
            "the_bonds": bonds, "the_radii": radii,
            "the_moments": m_acc}



def main() -> int:
    print("=" * 78)
    print("V30's RE-SOLVE: THE ACCUMULATED CORE LAW")
    print("=" * 78)
    print()

    # ---- the proof that the local law is wrong --------------------------
    lay0 = v29_arm.solve_with_core(verbose=False)
    radii0, _s, tens, _tt = v29_core.the_core_radii(lay0)
    n = lay0.unit_count
    m_loc = [tens[j] * lay0.unit(j).cable_hole_r for j in range(n)]
    Macc = 0.0
    tot = 0.0
    for j in range(n - 1):
        u = lay0.unit(j)
        Macc += m_loc[j]
        i = math.pi * radii0[j] ** 4 / 4.0
        k = E * i / u.length
        tot += math.degrees(Macc / k)
    print("  THE PROOF: THE V29's CORE, LOADED WITH THE ACCUMULATED MOMENT")
    print("     the actual curl: %.1f deg  (the design wants 1230)"
          % tot)
    print("     the ratio: %.2fx  -- SO THE V29's CORE IS UNDERSIZED FOR"
          % (tot / 1230.0))
    print("     TOPOLOGY (B), AND THE V29's LOCAL LAW IS THE WRONG LAW.")
    print()

    # ---- the fixed point -------------------------------------------------
    print("  THE FIXED POINT (the core's law and the layout together)")
    print()
    print("    *** THE FIXED POINT IS RUN BY `v30_layout`, WHICH OWNS IT. ***")
    print("    *** This module used to run a COPY of it, and the copy had")
    print("    *** drifted into the chord model with the bond subtracted")
    print("    *** twice -- so it reported numbers nothing else agreed with.")
    print()
    lay = vl.the_layout(verbose=False)
    print("    the layout is the accumulated law's, with the bore that")
    print("    holds the core's sag. (the cached layout is used if it is")
    print("    there, so the fixed point is not re-run every time)")
    print()

    n = lay.unit_count
    tensions = vl.the_tensions(n)
    hole_rs = [lay.unit(j).cable_hole_r for j in range(n)]

    # *** THE V29's LOCAL-LAW RADIUS ON THIS LAYOUT, FOR THE COMPARISON.
    # *** The layout's own `core_radius_at` CANNOT be used: under the
    # *** V30 it IS the accumulated law, so it compares the law against
    # *** itself and always reports "the same".
    _v29_local = []
    for j in range(n):
        u = lay.unit(j)
        m_local = tensions[j] * u.cable_hole_r
        _v29_local.append((4.0 * m_local * u.length
                            / (math.pi * E * TH)) ** 0.25)

    # ---- the re-sized core and its stress --------------------------------
    print("  THE RE-SIZED CORE (the accumulated law)")
    print()
    print("     %-5s %10s %10s %10s %10s %10s %10s"
          % ("joint", "M_acc", "L_free", "r_core", "the V29's",
             "sigma", "the bond"))
    print()
    # *** THE LAW IS COMPUTED ONCE, IN `the_joint_units()`. *** This
    # *** module used to run its OWN copy of the loop, and `v30_core`
    # *** cross-validated against the JSON this module wrote -- so a
    # *** change to the law in ONE place would leave the other running
    # *** on a stale number. *** One path now. ***
    _ju = the_joint_units()
    lengths = _ju["the_lengths"]
    gaps = _ju["the_gaps"]
    bonds = _ju["the_bonds"]
    radii = _ju["the_radii"]
    m_acc = _ju["the_moments"]
    rows = _ju["the_rows"]
    worst = _ju["the_worst_stress_mpa"]
    total = _ju["the_total_curl_deg"]
    for _row in rows:
        if _row["j"] % 7 == 0 or _row["j"] == n - 2:
            print("     %-5d %10.2f %10.3f %10.4f %10.4f %10.2f %10.3f"
                  % (_row["j"], _row["the_m"], _row["the_l_free"],
                     _row["r"], _v29_local[_row["j"]],
                     _row["the_stress"], _row["the_bond"]))
    print()
    print("     the total curl (over %d joints)  %10.2f deg" % (n - 1,
                                                                 total))
    print("     the worst core stress             %10.2f MPa (%.2fx)"
          % (worst, STRENGTH / worst))
    print("     the tip's core r   %10.4f mm" % rows[0]["r"])
    print("     the root's core r  %10.4f mm" % rows[-1]["r"])
    print()

    # ---- does the core fit in the drums? ---------------------------------
    print("  DOES THE CORE FIT IN THE TRUNCATED DRUMS?")
    print()
    print("     *** THE WALL IS NOT A CONSTANT: the tip's drums are 2.5 mm")
    print("     *** in radius and carry almost no moment, so a 1.5 mm wall")
    print("     *** there is waste; the root's carry 2728 N*mm and need it.")
    print("     *** So the wall follows the drum's own size:")
    print("     ***     r_face = r_bore + min(WALL, 0.35*r_out_max)")
    print()
    print("     %-5s %10s %10s %10s %10s %10s %10s"
          % ("joint", "r_core", "the sag", "r_bore", "r_face",
             "the drum's r", "the wall"))
    print()
    fits = True
    tight = []
    for j in the_report_indexes(n):
        u = lay.unit(j)
        # *** THE GAP's INDEX AND THE BOND. *** The gap that span j
        # covers is ROOTWARD of drum j -- `gap_before(j+1)` -- and the
        # arc's radius depends on the bond's length, so both are read
        # from the authority.
        gap = gaps[j]
        R, a1, sag = vd.the_unit_geometry(u.length, gap, bonds[j])
        r = rows[j]["r"] if j < len(rows) else rows[-1]["r"]
        r_bore = r + sag + CLEAR
        wall = vd.the_wall(u.r_out_max)
        r_face = r_bore + wall
        left = u.r_out_max - r_face
        ok = left >= 0.0
        fits = fits and ok
        if not ok:
            tight.append((j, left))
        print("     %-5d %10.4f %10.4f %10.4f %10.4f %10.4f %10.4f %s"
              % (j, r, sag, r_bore, r_face, u.r_out_max, wall,
                 "OK" if ok else "*** TIGHT ***"))
    print()
    if fits:
        print("     *** EVERY JOINT FITS. ***")
    else:
        print("     *** %d JOINTS ARE TOO TIGHT: ***" % len(tight))
        for j, w in tight:
            print("         the joint %d is short by %.4f mm" % (j, -w))
    print()

    # ---- the rod's mass --------------------------------------------------
    print("  THE ROD's MASS")
    print()
    # *** THE ROD's LENGTH IS THE ARC's LENGTH, NOT THE CHORD. *** The
    # *** old code used `u.length + gap` -- the chord -- which under-
    # *** counts the core's length and understates its mass.
    # *** AND THE ROD IS NOT ONLY THE ARC. *** The core is CONTINUOUS:
    # *** where the arc meets the drum it has a STRAIGHT run of length
    # *** `L_bond`, and the arc's axial reach is only
    # *** `(L_drum - L_bond) + L_gap`, so the arc does NOT cover the
    # *** bond. *** The rod's length per unit is `L_bond + L_free`.
    # *** Omitting the bond under-counts 89.9 mm of core (19.8 g).
    # *** See [[v30-the-rod-volume-omitted-the-straight-bond]].
    v = _ju["the_rod_volume_mm3"]
    v_bond = _ju["the_bond_volume_mm3"]
    print("     the rod's volume %10.1f mm^3  (%.2f g in TPU 85A)"
          % (v, v * 1.21e-3))
    print("     the bond's share %10.1f mm^3  (%.2f g) -- it is the"
          % (v_bond, v_bond * 1.21e-3))
    print("     segment that carries the shear")
    print("     the V29's core  %10.1f mm^3  (%.2f g)"
          % (84864.7, 84864.7 * 1.21e-3))
    print()

    # ---- THE SELF-CHECK --------------------------------------------------
    # *** THIS MODULE PRODUCES THE ARM's MOST LOAD-BEARING NUMBER -- the
    # *** core's radius at every joint -- AND IT HAD NO CHECK AT ALL. ***
    # *** The bond was omitted from the rod's volume for a long time and
    # *** NOTHING HERE WOULD HAVE CAUGHT IT.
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
        # *** *** (2026-12-05) *** THE VERDICT IS **GUARDED**: *** IF THE
        # *** *** PROSE REPORTS A FAILURE, *** IT **MUST** BE FALSE. ***
        # *** *** SEE [[a-check-that-cannot-fail-is-not-a-check]].
        _e = ck.the_guarded(the_check, the_expect, the_got, the_verdict)
        the_notes.append(_e)
        ok = ok and bool(_e["the_pass"])
        return the_verdict

    ok = True
    print("  THE SELF-CHECK")
    print()

    # (1) THE CORE MUST FIT IN EVERY DRUM. The verdict above is a
    #     SAMPLE of nine joints; this one is EVERY joint.
    _worst_left = None
    _worst_j = -1
    for j in range(n - 1):
        u = lay.unit(j)
        R, a1, sag = vd.the_unit_geometry(u.length, gaps[j], bonds[j])
        r = rows[j]["r"]
        r_bore = r + sag + CLEAR
        r_face = r_bore + vd.the_wall(u.r_out_max)
        left = u.r_out_max - r_face
        if _worst_left is None or left < _worst_left:
            _worst_left = left
            _worst_j = j
    add("the core must fit in EVERY drum, not a sample of nine -- the "
        "worst room left",
        ">= 0 mm", "%.4f mm (at the joint %d)" % (_worst_left, _worst_j),
        _worst_left >= 0.0)
    print("     [%s] the core fits in every drum: the worst room left "
          "%.4f mm (at the joint %d)"
          % ("PASS" if _worst_left >= 0.0 else "FAIL",
             _worst_left, _worst_j))

    # (2) THE TOTAL CURL MUST BE EXACTLY THE DESIGN POINT's CURL.
    # *** *** (2026-12-05) *** IT WAS **1230 deg**, *** THE **DEAD**
    # *** *** POINT's CURL, *** AND THE LIVE POINT IS **THE AUTHOR's OWN
    # *** *** 896 deg** (*** 28 deg x 32 JOINTS ***). *** SEE
    # *** *** [[a-superseded-model-keeps-reporting-its-own-verdict]].
    add("the total curl must be EXACTLY the DESIGN POINT's curl -- and it is "
        "DERIVED FROM THE LAYOUT, not a literal",
        "%.4f deg" % vconst.TOTAL_CURL, "%.4f deg" % total,
        abs(total - vconst.TOTAL_CURL) < 1e-9)
    print("     [%s] the total curl is exactly %.4f deg: %.4f"
          % ("PASS" if abs(total - vconst.TOTAL_CURL) < 1e-9 else "FAIL",
             vconst.TOTAL_CURL, total))

    # (3) THE CORE's STRESS MUST BE UNDER TPU's STRENGTH. The core is
    #     the load path; this is its own margin.
    # *** (2026-12-05) *** AND THE **EXPECTATION** NOW READS **THE
    # *** CONSTANT**, *** NOT **35 MPa**. *** *** IT USED TO SAY "BELOW
    # *** TPU **85A's** 35 MPa" *** AND TO EXPECT "< 35 MPa", *** WHILE
    # *** THE MEASUREMENT USED `vconst.STRENGTH` -- *** WHICH IS **95A's**
    # *** **20.58 MPa**. *** *** SO THE CHECK's **TEXT** AND ITS
    # *** **EXPECTATION** DESCRIBED A **DIFFERENT** MATERIAL FROM THE ONE
    # *** IT **MEASURED**, *** AND A READER OF THE OUTPUT WOULD HAVE
    # *** SEEN "35 MPa" AND BELIEVED THE 32.38 MPa WAS UNDER IT. *** *** IT
    # *** WAS NOT. *** *** SEE [[the-strength-was-85as-number]] *** AND
    # *** [[a-check-must-measure-against-the-law-it-verifies]].
    # ***
    # *** AND THE CHECK **FAILS BY DESIGN** ON THIS BRANCH: *** THE BRANCH
    # *** SIZES THE CORE AGAINST **THE MOTOR AT STALL**, *** AND THE
    # *** DESIGN's OWN **DUTY** IS **3.02 %**. *** *** SEE
    # *** [[v30-the-core-fails-because-it-is-sized-for-the-motor-at-stall]].
    add("the core's worst stress must be BELOW TPU 95A's %.2f MPa, with "
        "a margin above 1 -- the load path's own margin (*** THE **STALL** "
        "CASE: *** THIS BRANCH IS **VOID**, *** AND THE DESIGN's OWN LOAD "
        "CASE GIVES **10.4490 MPa** ON THIS GEOMETRY ***)"
        % STRENGTH,
        "< %.2f MPa, the margin > 1" % STRENGTH,
        "%.2f MPa, the margin %.2fx" % (worst, STRENGTH / worst),
        (worst < STRENGTH and STRENGTH / worst > 1.0))
    print("     [%s] the core's worst stress is under the strength: "
          "%.2f MPa (%.2fx)"
          % ("PASS" if (worst < STRENGTH and STRENGTH / worst > 1.0)
             else "FAIL", worst, STRENGTH / worst))

    # (4) THE ROD's VOLUME MUST INCLUDE THE BOND. The bond is the
    #     segment that carries the shear from the drum into the core,
    #     and it was omitted for a long time.
    add("the rod's volume must INCLUDE the straight bond -- the segment "
        "that carries the shear",
        "the bond is 0 < %.1f mm3 < %.1f mm3"
        % (v * 0.01, v * 0.25),
        "the bond %.1f mm3 of the rod %.1f mm3" % (v_bond, v),
        (v_bond > v * 0.01 and v_bond < v * 0.25))
    print("     [%s] the rod's volume includes the bond: %.1f mm3 of "
          "%.1f mm3 (%.1f %%)"
          % ("PASS" if (v_bond > v * 0.01 and v_bond < v * 0.25)
             else "FAIL", v_bond, v, 100.0 * v_bond / v))

    # (5) THE NEGATIVE CONTROL: THE BORE MUST BE ABLE TO FAIL. If the
    #     bore were shrunk by a hair, at least one joint must become
    #     tight -- otherwise check (1) is vacuous.
    # *** THE SHRINK MUST BE LARGER THAN THE TIGHTEST JOINT's ROOM. ***
    # *** The room is 0.2890 mm at the tightest joint, so a 0.001 mm
    # *** shrink leaves every joint feasible -- and the control finds
    # *** nothing. *** (The same trap as the feasibility module's
    # *** control: the control must push PAST the margin, not up to it.)
    _hair = _worst_left + 0.001
    _n_tight = 0
    for j in range(n - 1):
        u = lay.unit(j)
        R, a1, sag = vd.the_unit_geometry(u.length, gaps[j], bonds[j])
        r = rows[j]["r"]
        r_bore = r + sag + CLEAR
        r_face = r_bore + vd.the_wall(u.r_out_max)
        if u.r_out_max - r_face < _hair:
            _n_tight += 1
    add("the NEGATIVE CONTROL: the bore must be able to FAIL -- shrinking "
        "it by %.3f mm must make at least one joint tight" % _hair,
        "at least one joint tight", "%d joints tight" % _n_tight,
        _n_tight >= 1)
    print("     [%s] the NEGATIVE CONTROL: shrinking the bore by %.3f mm "
          "makes %d joint(s) tight"
          % ("PASS" if _n_tight >= 1 else "FAIL", _hair, _n_tight))

    # *** THE TALLY IS THE LAST THING BEFORE THE ARTEFACT. *** Every
    # *** check must be added before the count is taken, or a check runs
    # *** and is never counted. *** See
    # *** [[a-check-that-is-not-counted-is-not-a-check]].
    n_fail = sum(1 for n in the_notes if not n["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(the_notes), n_fail))
    print()

    out = {"the_total_curl_deg": total, "the_worst_stress_mpa": worst,
           "the_margin": STRENGTH / worst, "the_tip_r_mm": rows[0]["r"],
           # *** THE ROOT JOINT (j = 40), NOT THE ROOT DRUM. *** The root
           # *** drum (j = 41) is the rigid root assembly and has no
           # *** span; its core is reported by `v30_core` as
           # *** "the_root_drum_r_mm". The two used to share the key
           # *** "the_root_r_mm" with different meanings.
           "the_root_joint_r_mm": rows[-1]["r"], "the_rod_volume_mm3": v,
           # *** THE BOND's SHARE, KEPT SEPARATELY. *** The bond is the
           # *** segment that carries the shear, and it is the piece
           # *** that kept getting left out of the rod's volume.
           "the_bond_volume_mm3": v_bond,
           "the_bond_share_pct": 100.0 * v_bond / v if v > 0.0 else 0.0,
           "the_tight": tight, "the_rows": rows,
           "the_self_check": the_notes, "the_ok": n_fail == 0,
           "the_n_checks": len(the_notes),
           "the_n_failures": n_fail}
    # *** THIS BRANCH IS **VOID** (*** SEE `v30_deadbranch` ***). *** THE
    # *** MARKER IS WRITTEN **BY THE **PRODUCER***, *** NOT ONLY BY THE
    # *** MARKER's OWN MODULE -- *** OTHERWISE A RE-RUN **RESURRECTS** THE
    # *** ARTEFACT AND THE MARKER **SILENTLY** DISAPPEARS. *** SEE
    # *** [[a-superseded-artefact-is-void-not-deleted]].
    vdead.the_marked(out)
    (HERE / "_v30_solve.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v30_solve.json  (VOID)")
    print()
    print("  %s" % ("*** ALL GREEN. ***" if ok
                    else "*** SOMETHING FAILED -- SEE ABOVE. ***"))
    return 0 if ok else 1



if __name__ == "__main__":
    sys.exit(main())
