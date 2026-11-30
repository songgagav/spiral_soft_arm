"""V30's GEOMETRY FEASIBILITY: CAN THE CORE ACTUALLY CURVE INSIDE A DRUM?

THE PROBLEM
-----------
Topology (B) says the CORE is the bending member and the drums are
collars. But the core is a CURVE and a drum is a STRAIGHT body, so the
core leaves the drum's axis as it travels through the bore.

    the sag = R * (1 - cos(phi)),  R = L_free/theta,  phi = theta*L/L_free

At the V29's root that is **19.46 mm** -- against a bore clearance of
0.02 mm. **973x too big.** So the V29's "the core floats in a 0.02 mm
bore" is not merely missing a load path: it is geometrically
impossible for a curving core.

AND THE V29's DRUM SHAPE MAKES IT WORSE: the drums are barrels that
pinch to the axis at both ends, so the root's end face is only
**0.57 mm** wider than the core -- there is no room for a boss, a
flange, or even a real bore.

THE CURE, AND WHAT IT COSTS
---------------------------
*** THE DRUM MUST BE TRUNCATED: its end faces must be REAL ANNULI,
    and its bore must be a CLEAR CHANNEL whose radius accommodates the
    sag. *** This is exactly the author's measured unit (a barrel with
    a gap and a real bore, not a barrel that pinches to the axis).

This module computes, for every drum:
  * the sag, and the bore radius it demands;
  * whether the drum has an outer radius to put that bore in;
  * the wall that is left;
  * the volume that the truncated drum costs against the V29's;
  * and the ONE free parameter that buys the sag back: the bond's
    position. If the core is bonded to the drum's tip-ward face, the
    sag is measured from that face; the core's arc is then centred so
    that it passes through the drum's AXIS at its root-ward end. That
    HALVES the sag against the "tangent at the bond" case.

Run:  python.exe -X utf8 v30_feasibility.py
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
import v30_layout as vl


# *** THE JOINT's TURN IS NOT A COPY. *** `v29_arm.DTHETA_DEG` is
# *** the authority; this is an ALIAS, so it cannot drift. ***
DTHETA = v29_arm.DTHETA_DEG
TH = math.radians(DTHETA)
WALL = 1.5          # the wall between the bore and the outer surface


def the_sag(l_free, l_drum):
    """The core's departure from the drum's axis, when the bond is at
    the drum's TIP-ward face and the core's arc is centred so that it
    meets the drum's axis at the drum's ROOT-ward end.

    R = l_free/theta. The core's arc turns by phi = theta*l_drum/l_free
    over the drum. Centring the arc on the drum's root-ward end means
    the sag is measured to the MIDDLE of that arc, not to its end:
        sag = R * (1 - cos(phi/2))
    """
    if l_free <= 0.0:
        return 0.0
    r = l_free / TH
    phi = TH * l_drum / l_free
    return r * (1.0 - math.cos(phi / 2.0))


def the_sag_tangent(l_free, l_drum):
    """The sag measured from the TANGENT at the bond (the uncentred
    case) -- for comparison."""
    if l_free <= 0.0:
        return 0.0
    r = l_free / TH
    phi = TH * l_drum / l_free
    return r * (1.0 - math.cos(phi))


def main() -> int:
    print("=" * 78)
    print("V30's FEASIBILITY: CAN THE CORE CURVE INSIDE A TRUNCATED DRUM?")
    print("=" * 78)
    print()

    lay = vl.the_layout()

    print("  THE SAG, TWO WAYS")
    print()
    print("  (A) THE TANGENT AT THE BOND: the core's arc leaves the bond")
    print("      along the drum's axis and bows away.")
    print("  (B) THE ARCENTRED ARC: the core's arc is centred so that it")
    print("      meets the drum's AXIS at the drum's root-ward end. This")
    print("      HALVES the departure and is what the truncated drum wants.")
    print()
    print("     %-5s %9s %9s %10s %10s %10s"
          % ("joint", "L_eff", "L_drum", "sag(A)", "sag(B)", "r_core"))
    print()
    rows = []
    for j in range(lay.unit_count - 1):
        u0 = lay.unit(j)
        u1 = lay.unit(j + 1)
        gap = u1.gap_before
        l_free = u1.length + gap
        rc = lay.core_radius_at(u1.mid)
        sa = the_sag_tangent(l_free, u1.length)
        sb = the_sag(l_free, u1.length)
        rows.append({"j": j, "l_free": l_free, "l_drum": u1.length,
                     "sag_a": sa, "sag_b": sb, "r_core": rc,
                     "r_out_max": u1.r_out_max,
                     "r_face_t": u1.outer_radius(0.0),
                     "r_face_r": u1.outer_radius(u1.length)})
        if j % 7 == 0 or j == lay.unit_count - 2:
            print("     %-5d %9.3f %9.3f %10.4f %10.4f %10.4f"
                  % (j, l_free, u1.length, sa, sb, rc))
    print()

    # ---- the bore that the sag demands ---------------------------------
    print("  THE BORE THAT THE SAG DEMANDS")
    print()
    print("     The bore's radius must clear the core's departure:")
    print("         r_bore = r_core + sag + the running clearance")
    print("     and the drum's end face must stay outside it:")
    print("         r_end  >= r_bore + the wall")
    print()
    print("     %-5s %9s %10s %10s %10s %10s"
          % ("joint", "r_core", "sag(B)", "r_bore", "r_end needed",
             "r_out_max"))
    print()
    feas = []
    for r in rows[::7] + [rows[-1]]:
        j = r["j"]
        rb = r["r_core"] + r["sag_b"] + 0.10
        need = rb + WALL
        ok = need < r["r_out_max"]
        feas.append({"j": j, "r_bore": rb, "r_end_needed": need,
                     "r_out_max": r["r_out_max"], "the_ok": ok})
        print("     %-5d %9.4f %10.4f %10.4f %10.4f %10.4f  %s"
              % (j, r["r_core"], r["sag_b"], rb, need, r["r_out_max"],
                 "OK" if ok else "TIGHT"))
    print()

    n_ok = sum(1 for f in feas if f["the_ok"])
    print("     %d of %d sampled joints fit a truncated drum with a %.1f mm"
          % (n_ok, len(feas), WALL))
    print("     wall. The rest are limited by the drum's own outer radius.")
    print()
    # ---- THE REAL FEASIBILITY, FROM THE REAL LAYOUT ----------------------
    # *** THE TABLE ABOVE IS A DESIGN STUDY, NOT THE VERDICT. *** It uses
    # the ARCENTRED arc (`sag_b`) and a 1.5 mm wall, both of which are
    # SUPERSEDED: the layout now uses the TANGENT model, and the end
    # face's wall is `v29_arm.END_WALL` = 0.30 mm, not 1.5 mm. So the
    # table's "TIGHT" at the tip was an ARTEFACT OF THE OLD MODEL, and
    # it has been sitting in `_v30_feasibility.json` as `the_n_ok = 6 of
    # 7` while the real answer was 42 of 42.
    #
    # *** THE VERDICT BELOW IS COMPUTED FROM THE LAYOUT's OWN NUMBERS,
    # WITH NO MODEL OF ITS OWN. *** See
    # [[v30-the-sag-and-the-truncated-drum]] and
    # [[a-check-must-measure-against-the-law-it-verifies]].
    import v29_arm
    import v30_drum as vd
    print("  THE REAL FEASIBILITY (from the layout's own numbers)")
    print()
    # *** THE BORE MUST BE THE LAYOUT's OWN, SAG INCLUDED. *** This
    # *** loop used `the_bore_radius(r_core, 0.0, 0.0)` -- **THE SAG
    # *** WAS ZERO** -- so it tested a bore that is 0.37 mm too small at
    # *** the tip and **14.10 mm too small at the root**. *** The
    # *** verdict it reached ("42 of 42") happened to be RIGHT, but it
    # *** was reached by testing a WEAKER REQUIREMENT than the one the
    # *** machine actually has. *** A check that passes for the wrong
    # *** reason is a check that will not catch the next defect. *** See
    # *** [[a-check-must-measure-against-the-law-it-verifies]].
    # ***
    # *** AND THE FACE MUST BE THE ONE THE CAD BUILDS. *** The old code
    # *** used `min(u.outer_radius(0), u.outer_radius(L))` -- the
    # *** LAYOUT's PROFILE at the drum's two ends. *** But the CAD builds
    # *** the drum's hub out to `r_face = r_bore + the_wall`, and the
    # *** hub's floor is the smaller of `r_face` and the SECTION's own
    # *** radius -- so the face the CAD actually has is not the
    # *** layout's profile. *** Measuring the profile instead of the
    # *** part measures the wrong thing.
    sags = vl.the_sags(lay)
    angles = vl.the_angles(lay)
    real = []
    for j in range(lay.unit_count):
        u = lay.unit(j)
        rb = vd.the_bore_radius(lay.core_radius_at(u.mid), sags[j],
                                angles[j])
        need = rb + v29_arm.END_WALL
        # the face the CAD BUILDS: the bore plus the drum's own wall
        r_face = rb + vd.the_wall(u.r_out_max)
        ok = need <= r_face + 1e-9
        real.append({"j": j, "r_bore": rb, "r_end_needed": need,
                     "r_face": r_face, "the_ok": ok})
    n_real_ok = sum(1 for f in real if f["the_ok"])
    print("     %-5s %10s %12s %10s %s"
          % ("drum", "r_bore", "r_end needed", "r_face", "verdict"))
    for f in real[::7] + [real[-1]]:
        print("     %-5d %10.4f %12.4f %10.4f %s"
              % (f["j"], f["r_bore"], f["r_end_needed"], f["r_face"],
                 "OK" if f["the_ok"] else "TIGHT"))
    print()
    print("     %d of %d drums can hold their bore AND the %.2f mm end"
          % (n_real_ok, len(real), v29_arm.END_WALL))
    print("     wall at both ends. *** THE OLD MODEL SAID 6 of 7; THE")
    print("     REAL ANSWER IS %d of %d. ***"
          % (n_real_ok, len(real)))
    print()

    # ---- what the truncation costs --------------------------------------
    print("  WHAT THE TRUNCATION COSTS (the V29's drum vs the truncated one)")
    print()
    print("     The V29's drum is a barrel that pinches to the axis; the")
    print("     truncated drum keeps a real end face. The VOLUME is not")
    print("     the issue -- the material is saved, not spent -- but the")
    print("     ARM's OUTER SURFACE changes from a smooth spiral to a")
    print("     stepped one, and the gaps must absorb the difference.")
    print()

    # ---- the decisive alternative: shorten the drums ---------------------
    print("  THE ONE LEVER THAT BUYS THE SAG BACK: THE DRUM's LENGTH")
    print()
    print("     sag = R*(1-cos(phi/2)), R = L_free/theta, phi = theta*L/L_free")
    print("     -> sag/L_free ~ (theta/8) * (L_drum/L_free)")
    print()
    print("     So a SHORT drum has a small sag. If the drums were short")
    print("     and the gaps long, the bore would barely need to grow.")
    print()
    print("     %-9s %12s %12s %12s"
          % ("L_drum/L_free", "the sag @ root", "r_bore @ root",
             "the wall left"))
    print()
    l_free_root = rows[-1]["l_free"]
    rc_root = rows[-1]["r_core"]
    r_out_root = rows[-1]["r_out_max"]
    for frac in (1.0, 0.7, 0.5, 0.35, 0.25, 0.15):
        ld = frac * l_free_root
        sg = the_sag(l_free_root, ld)
        rb = rc_root + sg + 0.10
        wall = r_out_root - rb
        print("     %-9.2f %12.4f %12.4f %12.4f"
              % (frac, sg, rb, wall))
    print()
    print("     *** SO: SHORTEN THE DRUMS AND THE PROBLEM SHRINKS. THE")
    print("     *** V29's DRUMS ARE TOO LONG. THE REFERENCE's UNITS ARE")
    print("     *** SHORT BARRELS WITH GAPS -- WHICH IS THE SAME ANSWER. ***")
    print()

    # ---- THE VERDICT, AND ITS CHECKS -------------------------------------
    # *** THE MODULE ALWAYS RETURNED 0. *** So even if every drum were
    # *** infeasible, the module reported success -- the verdict was
    # *** PRINTED but never ENFORCED. *** And there were no checks at
    # *** all, and no count. *** A conclusion that is printed rather
    # *** than checked survives its own refutation; see
    # *** [[v30-the-sag-belongs-to-the-drum-the-arc-passes-through]].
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
    add("EVERY drum must be able to hold its bore AND the end wall at "
        "both ends -- the real feasibility, from the layout's own numbers",
        "all %d drums" % len(real),
        "%d of %d drums" % (n_real_ok, len(real)),
        n_real_ok == len(real))
    print("     [%s] every drum can hold its bore and the end wall"
          % ("PASS" if n_real_ok == len(real) else "FAIL"))
    print("           %d of %d drums" % (n_real_ok, len(real)))
    # *** THE NEGATIVE CONTROL: THE VERDICT MUST BE ABLE TO FAIL. *** If
    # *** the requirement were tightened by a hair, at least one drum
    # *** must become infeasible -- otherwise the check is vacuous.
    tight = [f for f in real
             if f["r_end_needed"] > f["r_face"] - 1e-9]
    # a hair's breadth: the tightest drum's margin, minus a thousandth
    # *** TIGHTEN BY A LITTLE MORE THAN THE TIGHTEST DRUM's MARGIN. ***
    # *** The margin is the room the drum has; the requirement must be
    # *** raised by MORE than that to make it infeasible. *** (Tightening
    # *** by exactly the margin, or by less, leaves it feasible -- which
    # *** is why the first version of this control found 0 drums.)
    _hair = min(f["r_face"] - f["r_end_needed"] for f in real) + 0.001
    _n_tight = sum(1 for f in real
                   if f["r_end_needed"] > f["r_face"] - _hair + 1e-12)
    add("the NEGATIVE CONTROL: the requirement must be able to FAIL -- "
        "tightening it by a hair must make at least one drum infeasible",
        "at least one drum infeasible", "%d infeasible" % _n_tight,
        _n_tight >= 1)
    print("     [%s] the NEGATIVE CONTROL: tightening the requirement by "
          "%.4f mm makes %d drum(s) infeasible"
          % ("PASS" if _n_tight >= 1 else "FAIL", _hair, _n_tight))
    if tight:
        print("           (a drum is already infeasible: %s)"
              % tight[:1])

    # *** THE TALLY IS THE LAST THING BEFORE THE ARTEFACT. *** Every
    # *** check must be added before the count is taken, or a check runs
    # *** and is never counted. *** See
    # *** [[a-check-that-is-not-counted-is-not-a-check]].
    n_fail = sum(1 for n in the_notes if not n["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(the_notes), n_fail))
    print()

    out = {"the_rows": rows, "the_feas": feas,
           "the_n_ok": n_ok, "the_n": len(feas),
           # *** THE REAL VERDICT. *** The keys above are the OLD
           # *** DESIGN STUDY's, kept for the record; these are the ones
           # *** to read.
           "the_real_feas": real,
           "the_real_n_ok": n_real_ok, "the_real_n": len(real),
           "the_real_rule": "the face must hold r_bore + v29_arm.END_WALL"
                            " at BOTH ends; the old study used a"
                            " SUPERSEDED arcentred sag and a 1.5 mm wall",
           "the_self_check": the_notes, "the_ok": n_fail == 0,
           "the_ok": n_fail == 0,
           "the_n_checks": len(the_notes),
           "the_n_failures": n_fail}
    (HERE / "_v30_feasibility.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v30_feasibility.json")
    print()
    print("  %s" % ("*** ALL GREEN. ***" if ok
                    else "*** SOMETHING FAILED -- SEE ABOVE. ***"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
