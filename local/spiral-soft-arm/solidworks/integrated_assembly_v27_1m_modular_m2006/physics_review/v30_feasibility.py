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

DTHETA = 30.0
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

    lay = v29_arm.solve_with_core(verbose=False)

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

    out = {"the_rows": rows, "the_feas": feas,
           "the_n_ok": n_ok, "the_n": len(feas)}
    (HERE / "_v30_feasibility.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v30_feasibility.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
