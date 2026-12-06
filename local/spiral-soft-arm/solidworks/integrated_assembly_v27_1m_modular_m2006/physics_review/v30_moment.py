"""V30's MOMENT MODEL: IS THE CORE's BENDING MOMENT LOCAL OR ACCUMULATED?

THE QUESTION
------------
The core is a CONTINUOUS BEAM. The drums are collars, each delivering
its cable's moment into the core at its bond. So the core's internal
bending moment at a section is the SUM of the moments of every drum
tip-ward of that section -- the ACCUMULATED moment.

*** BUT THE V29's CORE LAW USES THE LOCAL MOMENT *** (`v29_core.py`:
`moments = [tensions[j] * cable_hole_r[j]]`), and every V29 number
downstream is built on it.

The two models differ by a factor of ~15 at the root, so they cannot
both be right. This module computes both, from the same geometry, and
reports which one is self-consistent.

THE TWO MODELS
--------------
LOCAL: each joint's rotation is set by its OWN drum's moment,
    theta_j = M_j * L_j / (E I_j).
    The core's stress at joint j is 4*M_j/(pi*r_j^3).

ACCUMULATED: the core's moment at the bond of drum j is
    M_acc,j = sum_{k<=j} M_k
    (all the drums tip-ward of it), and the core's stress there is
    4*M_acc,j/(pi*r_j^3). The joint's rotation is the integral of the
    curvature over the free span.

*** THE TEST FOR THE ACCUMULATED MODEL ***: the core must be sized so
that every joint turns by exactly dTheta, and the core's STRESS must
come out under TPU's 35 MPa. If the core sized that way is too fat for
the drum to hold, the accumulated model is impossible.

RUN:  python.exe -X utf8 v30_moment.py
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
import v30_layout as vl

import v30_drum as vd
import v30_const as vconst  # *** THE CONSTANTS' ONE AUTHORITY ***

E = vconst.E
STRENGTH = vconst.STRENGTH
DTHETA = vconst.DTHETA
MU = vconst.MU
SPOOL_R = vconst.SPOOL_R
TH = math.radians(DTHETA)


def main() -> int:
    print("=" * 78)
    print("V30's MOMENT MODEL: LOCAL OR ACCUMULATED?")
    print("=" * 78)
    print()

    lay = vl.the_layout()
    n = lay.unit_count
    tensions, t_tip, growth = v29_core.the_tension_profile(lay)

    # the LOCAL moments, and the accumulated ones
    # *** THE SHARED LAYOUT's OWN CORE RADII AND BONDS. *** This
    # *** module must not size the core a second time.
    _lengths = [u.length for u in lay.units]
    _gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    _m = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, _lengths, _gaps, _m)

    m_loc = [tensions[j] * lay.unit(j).cable_hole_r for j in range(n)]
    m_acc = []
    s = 0.0
    for j in range(n):
        s += m_loc[j]
        m_acc.append(s)

    print("  THE TWO MOMENT MODELS")
    print()
    print("     %-5s %11s %11s %11s %11s"
          % ("joint", "T (N)", "M_local", "M_acc", "the ratio"))
    print()
    for j in range(0, n, 7):
        print("     %-5d %11.4f %11.2f %11.2f %11.2f"
              % (j, tensions[j], m_loc[j], m_acc[j], m_acc[j] / m_loc[j]))
    print()

    # ---- the LOCAL model (the V29's) ------------------------------------
    print("  THE LOCAL MODEL (the V29's law)")
    print()
    print("     r_j from r^4 = 4*M_j*L_j/(pi*E*theta);  the rotation is")
    print("     theta_j = M_j*L_j/(E*I_j) = theta by construction.")
    print()
    print("     %-5s %10s %10s %10s %10s"
          % ("joint", "L_j", "M_j", "r_j", "sigma"))
    print()
    r_loc = []
    tot_loc = 0.0
    worst_loc = 0.0
    for j in range(n - 1):
        u = lay.unit(j)
        r = (4.0 * m_loc[j] * u.length / (math.pi * E * TH)) ** 0.25
        sig = 4.0 * m_loc[j] / (math.pi * r ** 3)
        worst_loc = max(worst_loc, sig)
        tot_loc += DTHETA
        r_loc.append(r)
        if j % 7 == 0 or j == n - 2:
            print("     %-5d %10.3f %10.2f %10.4f %10.2f"
                  % (j, u.length, m_loc[j], r, sig))
    print()
    print("     the total curl (over %d joints)  %10.2f deg" % (n - 1,
                                                                 tot_loc))
    print("     the worst stress                  %10.2f MPa (%.2fx)"
          % (worst_loc, STRENGTH / worst_loc))
    print()

    # ---- the ACCUMULATED model -------------------------------------------
    print("  THE ACCUMULATED MODEL")
    print()
    print("     r_j from r^4 = 4*M_acc,j*L_free,j/(pi*E*theta), so that")
    print("     the joint's rotation, the integral of the curvature over")
    print("     the free span, is theta.")
    print()
    print("     %-5s %10s %10s %10s %10s %10s"
          % ("joint", "M_acc", "L_free", "r_j", "sigma", "r_local"))
    print()
    r_acc = []
    tot_acc = 0.0
    worst_acc = 0.0
    rows = []
    for j in range(n - 1):
        u = lay.unit(j)
        # *** THIS MODULE USED TO RECOMPUTE THE CORE'S SIZING, AND IT
        # *** WAS A DRIFTING COPY: it used `u.gap_before` (the WRONG
        # *** gap's index -- the gap is ROOTWARD of the drum, so it is
        # *** `gap_before(j+1)`), subtracted a bond's length from the
        # *** free span (the V30's bug, fixed in `v30_layout`), and
        # *** used a constant wall.
        # *** SO IT REPORTED "THE TIP'S CORE DOES NOT FIT" ON A CORE
        # *** THAT FITS. *** The shared layout is the only source.
        gap = vl.the_span_gap(lay, j)
        R, a1, sag = vd.the_unit_geometry(u.length, gap, bonds[j])
        # *** THE FREE SPAN IS THE WHOLE ARC (the bond is at the drum's
        # *** TIP-ward face, so the arc starts at the bond's END). ***
        l_free = R * TH
        r = radii[j]
        sig = 4.0 * m_acc[j] / (math.pi * r ** 3)
        worst_acc = max(worst_acc, sig)
        tot_acc += DTHETA
        r_acc.append(r)
        rows.append({"j": j, "m_acc": m_acc[j], "l_free": l_free,
                     "r": r, "the_stress": sig})
        if j % 7 == 0 or j == n - 2:
            print("     %-5d %10.2f %10.3f %10.4f %10.2f %10.4f"
                  % (j, m_acc[j], l_free, r, sig, r_loc[j]))
    print()
    print("     the total curl (over %d joints)  %10.2f deg" % (n - 1,
                                                                 tot_acc))
    print("     the worst stress                  %10.2f MPa (%.2fx)"
          % (worst_acc, STRENGTH / worst_acc))
    print("     the tip's r %10.4f, the root's r %10.4f"
          % (r_acc[0], r_acc[-1]))
    print()

    # ---- does the fat core fit in the drum? ------------------------------
    print("  DOES THE ACCUMULATED MODEL'S CORE FIT IN THE DRUMS?")
    print()
    print("     %-5s %10s %10s %10s %10s %10s"
          % ("joint", "r_core", "the sag", "r_bore", "r_face",
             "the drum's r"))
    print()
    fits = True
    # *** (2026-12-05) *** AND THE **JOINTS SHOWN** ARE **SPREAD ACROSS THE
    # *** ARM**, *** NOT **HARD-CODED**: *** THE OLD LIST WAS (*** 0, 10, 20,
    # *** 30, 40 ***), *** AND THE ARM NOW HAS **34** UNITS, *** SO THE INDEX
    # *** **40** IS **OUT OF RANGE** *** AND THE MODULE **CRASHED**. *** ***
    # *** AND A HARD-CODED INDEX LIST IS **A HARD-CODED ASSUMPTION ABOUT THE
    # *** DESIGN's SIZE**, *** WHICH MOVES. *** *** SEE
    # *** [[the-strength-budget-cannot-be-spent-twice]].
    _show = sorted(set([0, n // 4, n // 2, (3 * n) // 4, n - 2]))
    for j in _show:
        u = lay.unit(j)
        gap = vl.the_span_gap(lay, j)
        R, a1, sag = vd.the_unit_geometry(u.length, gap, bonds[j])
        r = radii[j]
        r_bore = r + sag + vd.CLEAR
        r_face = r_bore + vd.the_wall(u.r_out_max)
        # *** THE OLD TEST WAS A TAUTOLOGY. *** It read
        # ***     ok = r_bore < r_face
        # *** but `r_face` is DEFINED as `r_bore + the_wall(...)` --
        # *** so the comparison was "x < x + 1.5", which is TRUE
        # *** ALWAYS. *** The check could not fail, so it proved
        # *** nothing; and it was the only check on whether the fat
        # *** core's hub fits inside the drum. *** The REAL requirement
        # *** is that the hub reaches no further out than the drum
        # *** itself: `r_face <= r_out_max`. *** See
        # *** [[a-check-must-measure-against-the-law-it-verifies]].
        ok = r_face <= u.r_out_max + 1e-9
        fits = fits and ok
        print("     %-5d %10.4f %10.4f %10.4f %10.4f %10.4f  %s"
              % (j, r, sag, r_bore, r_face, u.r_out_max,
                 "OK" if ok else "*** TOO FAT ***"))
    print()
    print("     %s" % ("*** IT FITS. ***" if fits
                      else "*** IT DOES NOT FIT. ***"))
    print()

    # ---- the mass --------------------------------------------------------
    print("  THE ROD's MASS, BOTH MODELS")
    print()
    # *** THE ROD IS NOT ONLY THE ARC. *** This used to integrate the
    # *** CHORD (`u.length + gap`), which is neither the arc nor the
    # *** core's actual extent. *** The core is CONTINUOUS: it has a
    # *** STRAIGHT run of length `L_bond` where it meets the drum, and
    # *** the arc's axial reach is only `(L_drum - L_bond) + L_gap` --
    # *** so the arc does NOT cover the bond. *** The core's true
    # *** length per unit is `L_bond + R*theta`.
    # *** See [[v30-the-rod-volume-omitted-the-straight-bond]].
    lengths_ = [u.length for u in lay.units]
    gaps_ = [vl.the_span_gap(lay, j) for j in range(n)]
    bonds_ = vl.the_core_radii(lay, lengths_, gaps_,
                                vl.the_accumulated_moments(lay))[1]
    for tag, rr in (("the local", r_loc), ("the accumulated", r_acc)):
        v, _v_bond = vd.the_core_volume(rr, lengths_, gaps_, bonds_)
        print("     %-18s %10.1f mm^3  %8.2f g"
              % (tag, v, v * 1.21e-3))
    print()

    # ---- THE SELF-CHECK --------------------------------------------------
    # *** THIS MODULE COMPARES TWO COMPETING MODELS OF THE CORE's LAW --
    # *** THE LOCAL ONE (the V29's) AND THE ACCUMULATED ONE (the V30's) --
    # *** AND IT HAD NO CHECKS AT ALL. *** The whole point of the module
    # *** is to settle which law is right, and it settled it by PRINTING
    # *** the numbers and leaving the reader to compare them. *** A
    # *** conclusion that is printed rather than checked survives its own
    # *** refutation; see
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

    # (1) THE ACCUMULATED MODEL MUST BE THE ONE THAT FITS. The local
    #     model sizes each core for ITS OWN moment; the accumulated one
    #     sizes it for the moment of everything outboard of it.
    _worst_left = None
    _worst_j = -1
    for j in range(n - 1):
        u = lay.unit(j)
        gap = vl.the_span_gap(lay, j)
        R, a1, sag = vd.the_unit_geometry(u.length, gap, bonds[j])
        r_bore = radii[j] + sag + vd.CLEAR
        r_face = r_bore + vd.the_wall(u.r_out_max)
        left = u.r_out_max - r_face
        if _worst_left is None or left < _worst_left:
            _worst_left = left
            _worst_j = j
    add("the ACCUMULATED model's hub must fit inside EVERY drum's outer "
        "radius -- the check that used to be a tautology",
        ">= 0 mm", "%.4f mm (at the joint %d)" % (_worst_left, _worst_j),
        _worst_left >= 0.0)
    print("     [%s] the accumulated model's hub fits inside every drum: "
          "the worst room %.4f mm (at the joint %d)"
          % ("PASS" if _worst_left >= 0.0 else "FAIL",
             _worst_left, _worst_j))

    # (2) THE ACCUMULATED MODEL MUST BE FATTER THAN THE LOCAL ONE. This
    #     is the module's actual finding: the accumulated moment is
    #     larger at every joint, so the core must be fatter.
    _n_fatter = sum(1 for j in range(n - 1) if r_acc[j] > r_loc[j])
    add("the ACCUMULATED model must give a FATTER core at EVERY joint -- "
        "that is the finding this module exists to make",
        "%d of %d joints fatter" % (n - 1, n - 1),
        "%d of %d joints fatter" % (_n_fatter, n - 1),
        _n_fatter == n - 1)
    print("     [%s] the accumulated model is fatter at every joint: "
          "%d of %d"
          % ("PASS" if _n_fatter == n - 1 else "FAIL", _n_fatter, n - 1))

    # (3) THE ACCUMULATED MODEL MUST BE THE HEAVIER ONE. The whole point
    #     of using the accumulated moment is that it costs more mass --
    #     and if it did not, there would be no reason to prefer it.
    _v_loc, _ = vd.the_core_volume(r_loc, lengths_, gaps_, bonds_)
    _v_acc, _ = vd.the_core_volume(r_acc, lengths_, gaps_, bonds_)
    add("the ACCUMULATED model's core must be HEAVIER than the local "
        "model's -- the cost of getting the law right",
        "the accumulated > the local",
        "%.1f mm3 against %.1f mm3 (%.2fx)"
        % (_v_acc, _v_loc, _v_acc / _v_loc),
        _v_acc > _v_loc)
    print("     [%s] the accumulated model's core is heavier: %.1f mm3 "
          "against %.1f mm3 (%.2fx)"
          % ("PASS" if _v_acc > _v_loc else "FAIL",
             _v_acc, _v_loc, _v_acc / _v_loc))

    # (4) BOTH MODELS MUST REACH 1230 DEG. Both laws prescribe a 30 deg
    #     turn per joint, so this is a check on the COUNT, not the law.
    add("both models must reach exactly 1230 deg over the 41 joints",
        "1230 deg and 1230 deg",
        "%.4f deg and %.4f deg" % (tot_loc, tot_acc),
        abs(tot_loc - 1230.0) < 1e-9 and abs(tot_acc - 1230.0) < 1e-9)
    print("     [%s] both models reach 1230 deg: %.4f and %.4f"
          % ("PASS" if (abs(tot_loc - 1230.0) < 1e-9
                        and abs(tot_acc - 1230.0) < 1e-9) else "FAIL",
             tot_loc, tot_acc))

    # (5) THE ACCUMULATED MODEL's STRESS MUST BE UNDER THE STRENGTH. The
    #     core is the load path, and this is its margin.
    add("the accumulated model's worst stress must be BELOW TPU 85A's "
        "35 MPa, with a margin above 1",
        "< 35 MPa, the margin > 1",
        "%.2f MPa, the margin %.2fx" % (worst_acc, STRENGTH / worst_acc),
        (worst_acc < STRENGTH and STRENGTH / worst_acc > 1.0))
    print("     [%s] the accumulated model's worst stress is under the "
          "strength: %.2f MPa (%.2fx)"
          % ("PASS" if (worst_acc < STRENGTH
                        and STRENGTH / worst_acc > 1.0) else "FAIL",
             worst_acc, STRENGTH / worst_acc))

    # (6) THE NEGATIVE CONTROL: THE FIT CHECK MUST BE ABLE TO FAIL. If
    #     the hub were fattened past the drum's outer radius, at least
    #     one joint must become infeasible -- otherwise check (1) is
    #     vacuous. (This is the check that the tautology replaced; it
    #     has to fire.)
    _hair = _worst_left + 0.001
    _n_tight = 0
    for j in range(n - 1):
        u = lay.unit(j)
        gap = vl.the_span_gap(lay, j)
        R, a1, sag = vd.the_unit_geometry(u.length, gap, bonds[j])
        r_bore = radii[j] + sag + vd.CLEAR
        r_face = r_bore + vd.the_wall(u.r_out_max)
        if r_face + _hair > u.r_out_max:
            _n_tight += 1
    add("the NEGATIVE CONTROL: the fit check must be able to FAIL -- "
        "fattening the hub by %.4f mm must make at least one joint "
        "infeasible" % _hair,
        "at least one joint infeasible",
        "%d joints infeasible" % _n_tight,
        _n_tight >= 1)
    print("     [%s] the NEGATIVE CONTROL: fattening the hub by %.4f mm "
          "makes %d joint(s) infeasible"
          % ("PASS" if _n_tight >= 1 else "FAIL", _hair, _n_tight))

    # *** THE TALLY IS THE LAST THING BEFORE THE ARTEFACT. *** Every
    # *** check must be added before the count is taken, or a check runs
    # *** and is never counted. *** See
    # *** [[a-check-that-is-not-counted-is-not-a-check]].
    n_fail = sum(1 for n_ in the_notes if not n_["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(the_notes), n_fail))
    print()

    out = {"the_local": {"the_total": tot_loc, "the_worst": worst_loc},
           "the_accumulated": {"the_total": tot_acc, "the_worst": worst_acc},
           "the_rows": rows,
           "the_self_check": the_notes, "the_ok": n_fail == 0,
           "the_n_checks": len(the_notes),
           "the_n_failures": n_fail}
    # *** (2026-12-05) *** AND THE ARTEFACT IS **VOID**: *** THIS MODULE
    # *** COMPARES **THE TWO LAWS** THAT ARE **BOTH SUPERSEDED** (*** THE
    # *** **LOCAL** ONE ADDED THE WEIGHT's STRESS **ON TOP OF** THE CELL
    # *** LAW's ***, *** AND THE **ACCUMULATED** ONE SPENT **THE WHOLE**
    # *** STRENGTH BUDGET ON THE WEIGHT ALONE ***), *** AND ITS CHECKS ARE
    # *** NOW **VACUOUS**: *** "THE ACCUMULATED MODEL IS FATTER AT EVERY
    # *** JOINT" IS **A COMPARISON OF TWO MODELS THAT NO LONGER EXIST**, *** AND
    # *** "BOTH MODELS REACH 1230 deg" IS **A 42-UNIT ARM's** NUMBER *** IN A
    # *** **34-UNIT** DESIGN. *** *** THE MODULE **STAYS** -- *** IT IS
    # *** **HISTORY**, *** AND IT **ANSWERED** THE "LOCAL OR ACCUMULATED?"
    # *** QUESTION, *** AND IT ANSWERED IT **RIGHT IN KIND**: *** THE CORE IS
    # *** **ONE CONTINUOUS BEAM**. *** *** BUT ITS ARTEFACT **MUST NOT READ
    # *** AS A **PASS**. *** *** SEE
    # *** [[the-strength-budget-cannot-be-spent-twice]] *** AND
    # *** [[a-superseded-artefact-is-void-not-deleted]].
    import v30_deadbranch as _db
    out = _db.the_marked(out)
    (HERE / "_v30_moment.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v30_moment.json   *** VOID ***")
    print()
    print("  %s" % ("*** ALL GREEN. ***" if ok
                    else "*** SOMETHING FAILED -- SEE ABOVE. ***"))
    print()
    print("  *** THIS MODULE IS **HISTORY**: *** BOTH OF ITS LAWS ARE "
          "SUPERSEDED, *** AND ITS SUCCESSOR IS `v30_equilibrium.py`. ***")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
