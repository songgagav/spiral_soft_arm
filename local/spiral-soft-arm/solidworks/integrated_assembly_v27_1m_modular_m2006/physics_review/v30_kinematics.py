"""V30's KINEMATICS: THE CURLED STATE, MEASURED, AND THE INTERFERENCE.

THE PROBLEM THIS SOLVES
-----------------------
The V29's clearance was "verified" by `_v29_cad.check_joint`, but that
function rotates each drum about its OWN AXIS (a spin), and rotates the
neighbour about the gap's midpoint -- **it never bends the joint**. So
its 0.000000 mm3 says nothing about the joint's clearance, and the
question "does the arm actually fit when it curls?" was open.

THE RIGHT MODEL FOR TOPOLOGY (B) -- AND IT HAS NO PIVOT AT ALL
--------------------------------------------------------------
In topology (B) the CORE is the bending member and the drums are
collars bonded to it at ONE end face. So the curled state has **no
rigid hinge between the drums**: their relative angle comes from the
core's curvature, and their relative position comes from the core's
shape. **So the pivot question ("is it on the axis or on the
envelope?") DOES NOT ARISE -- and any check that assumes a pivot is
checking a mechanism that the V30 does not have.**

THE STATE, CONSTRUCTED
----------------------
Going from the tip to the root:
  * the core is STRAIGHT over each drum's bond (L_bond), because the
    bond is a rigid interface over that length;
  * the core CURVES over the free span between two bonds, by exactly
    dTheta = 30 deg (that is the law: k = E*I_core/L_UNIT);
  * each drum's axis is COLLINEAR with the core's straight bond, so
    the drum's axis is the core's tangent at its bond.

So for joint j (between drum j and drum j+1):
  * drum j keeps its layout position (its axis is along +X);
  * the core leaves drum j's bond at x_end_j, curving by 30 deg over
    L_eff - L_bond;
  * drum j+1 is then placed so its own bond lies on that curve.

THE INTERFERENCE
----------------
The two drums' solids are boolean-intersected in that configuration.
The bend's azimuth within the section matters (the section is a
concave triangle, not a hexagon), so the worst of the three lobe
azimuths is reported.

THE CORE's SAG -- A REAL CONSEQUENCE OF TOPOLOGY (B)
----------------------------------------------------
The core is a CURVE and the drum is a STRAIGHT body, so the core
leaves the drum's axis as it travels through the bore. The sag is
`L*(1 - cos(phi/2))` with `phi = dTheta*L/L_free`. **The bore must be
big enough to contain that sag**, or the core is forced off its curve
and the whole law is wrong. This module measures it.

Run:  python.exe -X utf8 v30_kinematics.py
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

import cadquery as cq
import v29_arm

DTHETA = 30.0
TH = math.radians(DTHETA)
LBOND = 2.0          # the bond's length, mm
AXIS_EPS = 1e-9


def the_curve(p0, t0, length, phi, n=64):
    """A planar arc: from p0 along t0, turning by phi over `length`."""
    r = length / phi
    # the centre is at p0 + r * n_hat, where n_hat is t0 turned +90 deg
    nx, ny = -t0[1], t0[0]
    cx = p0[0] + r * nx
    cy = p0[1] + r * ny
    pts = []
    a0 = math.atan2(p0[1] - cy, p0[0] - cx)
    for i in range(n + 1):
        a = a0 + phi * i / float(n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def the_state(lay, j):
    """The curled state at joint j: the two drums' placements.

    Returns (drum_j, drum_j1, the core's points, the sag).
    """
    u0 = lay.unit(j)
    u1 = lay.unit(j + 1)

    # the free span: drum j+1's whole length plus the gap between them,
    # MINUS the bond's length (the core is straight over the bond).
    gap = u1.gap_before
    l_eff = u1.length + gap
    l_bond = min(LBOND, 0.6 * u1.length)
    l_curve = l_eff - l_bond

    # the core leaves drum j's bond at its root-ward end
    p0 = (u0.x_end, 0.0)
    t0 = (1.0, 0.0)
    arc = the_curve(p0, t0, l_curve, TH)
    # the final tangent
    tf = (math.cos(TH), math.sin(TH))
    # the straight bond of drum j+1
    p1 = (arc[-1][0] + l_bond * tf[0], arc[-1][1] + l_bond * tf[1])

    return {"u0": u0, "u1": u1, "gap": gap, "l_eff": l_eff,
            "l_bond": l_bond, "l_curve": l_curve,
            "arc": arc, "p1": p1, "tf": tf}


def place(drum_wp, u, p1, tf, roll_deg):
    """Put the drum so its root-ward face lands on p1, its axis along
    tf, and its section rolled by roll_deg about its own axis."""
    a = math.degrees(math.atan2(tf[1], tf[0]))
    w = drum_wp
    if roll_deg:
        w = w.rotate((0, 0, 0), (1, 0, 0), roll_deg)
    w = w.rotate((u.x_end, 0, 0), (u.x_end, 0, 1), a)
    # after the rotation, u.x_end sits at u.x_end*tf; move it onto p1
    w = w.translate((p1[0] - u.x_end * tf[0],
                     p1[1] - u.x_end * tf[1], 0.0))
    return w


def the_sag(l_curve, phi):
    """How far the core's arc departs from the tangent line at its start."""
    r = l_curve / phi
    return r * (1.0 - math.cos(phi))


def main() -> int:
    print("=" * 78)
    print("V30's KINEMATICS: THE CURLED STATE, AND THE INTERFERENCE")
    print("=" * 78)
    print()
    print("  *** NOTE: `_v29_cad.check_joint` SPINS the drums about their")
    print("  *** own axes; it never bends a joint. Its 0.000000 mm3 is")
    print("  *** vacuous. THIS is the real check, from the core's curve.")
    print()

    lay = v29_arm.solve_with_core(verbose=False)
    import _v29_cad as cad

    # ---- the sag, and the bore's clearance it demands ------------------
    print("  THE CORE's SAG: the core is a CURVE, the drum is STRAIGHT")
    print()
    print("     %-5s %9s %9s %9s %9s %9s"
          % ("joint", "L_eff", "L_bond", "the sag", "r_bore", "r_core"))
    print()
    sag_rows = []
    worst_sag_ratio = 0.0
    for j in range(lay.unit_count - 1):
        s = the_state(lay, j)
        sag = the_sag(s["l_curve"], TH)
        u1 = s["u1"]
        rb = lay.bore_radius_at(u1.mid)
        rc = lay.core_radius_at(u1.mid)
        ratio = sag / (rb - rc)
        worst_sag_ratio = max(worst_sag_ratio, ratio)
        sag_rows.append({"j": j, "the_sag": sag, "r_bore": rb,
                         "r_core": rc, "the_ratio": ratio})
        if j % 8 == 0 or j == lay.unit_count - 2:
            print("     %-5d %9.3f %9.3f %9.4f %9.4f %9.4f"
                  % (j, s["l_eff"], s["l_bond"], sag, rb, rc))
    print()
    print("     the bore's clearance is only %.3f mm; the sag is up to"
          % (sag_rows[0]["r_bore"] - sag_rows[0]["r_core"]))
    print("     %.4f mm -- **%.1fx THE BORE's CLEARANCE**."
          % (max(r["the_sag"] for r in sag_rows), worst_sag_ratio))
    print()

    # ---- the interference ------------------------------------------------
    print("  THE INTERFERENCE IN THE CURLED STATE (the real drums)")
    print()
    print("     %-5s %14s %14s %14s" % ("joint", "roll 0", "roll 120",
                                        "roll 240"))
    print()
    worst = 0.0
    worst_j = -1
    worst_roll = 0.0
    rows = []
    for j in range(lay.unit_count - 1):
        s = the_state(lay, j)
        vals = []
        for roll in (0.0, 120.0, 240.0):
            try:
                a = cad.build_drum(lay, j, use_cache=True).val()
                b = place(cad.build_drum(lay, j + 1, use_cache=True),
                          s["u1"], s["p1"], s["tf"], roll).val()
                inter = a.intersect(b)
                v = inter.Volume() if inter is not None else 0.0
            except Exception as e:
                v = -1.0
                print("     j=%d roll=%g FAILED: %s" % (j, roll, e))
            vals.append(v)
            if v > worst:
                worst = v
                worst_j = j
                worst_roll = roll
        rows.append({"j": j, "the_vols": vals})
        if j % 8 == 0 or j == lay.unit_count - 2:
            print("     %-5d %14.6f %14.6f %14.6f" % (j, vals[0], vals[1],
                                                      vals[2]))
    print()
    print("     *** THE WORST INTERFERENCE OVER ALL 41 JOINTS: %.6f mm3"
          % worst)
    print("     *** (at the joint %d, the roll %.0f deg)." % (worst_j,
                                                             worst_roll))
    print()

    out = {"the_worst_interference_mm3": worst, "the_joint": worst_j,
           "the_roll": worst_roll, "the_worst_sag_ratio": worst_sag_ratio,
           "the_sag_rows": sag_rows}
    (HERE / "_v30_kinematics.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v30_kinematics.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
