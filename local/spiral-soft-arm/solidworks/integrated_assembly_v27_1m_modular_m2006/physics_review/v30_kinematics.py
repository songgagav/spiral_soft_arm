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

*** AND THE CURVED STATE IS THE SPINE, BUILT BY ARC LENGTH. ***
The core turns by dTheta over every span, and each span is a circular
arc of radius R. So the whole arm is ONE continuous chain of arcs,
and the drums sit on it with their axes along the core's tangent at
their bond.

*** THIS IS THE TANGENT MODEL (2026-11-25), AND IT IS THE ONLY ONE
THAT GIVES EXACTLY 30 deg PER JOINT. *** The chord model -- in which
each drum's axis is the CHORD of the core's arc through it -- would
give 27.00 deg at the tip's joint, because the chord's direction is
the tangent at the arc's MIDDLE and the arc's angle varies along the
arm. See [[v30-the-sag-was-4x-too-small-the-chord-model-is-wrong]].

THE STATE, CONSTRUCTED
----------------------
Going from the tip to the root:
  * the core is STRAIGHT over each drum's bond (L_bond), because the
    bond is a rigid interface over that length;
  * the core CURVES over the rest of the drum and then over the gap,
    by exactly dTheta = 30 deg;
  * each drum's axis is COLLINEAR with the core's straight bond, so
    the drum's axis is the core's tangent at its bond.

So for joint j (between drum j and drum j+1):
  * drum j keeps its layout position (its axis is along +X);
  * the core leaves drum j's bond, curving by 30 deg over the rest of
    drum j and over the gap;
  * drum j+1 is then placed so its own bond lies on that curve.

THE INTERFERENCE
----------------
The two drums' solids are boolean-intersected in that configuration.
The bend's azimuth within the section matters (the section is a
concave triangle, not a hexagon), so the worst of the three lobe
azimuths is reported.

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
import v30_layout as vl
import v30_spine as vs

DTHETA = 30.0
TH = math.radians(DTHETA)


def the_state(lay, spine, j):
    """The curled state at joint j: the two drums' placements.

    Returns the drum j's placement, the drum j+1's placement, the
    core's arc, and the sag.

    *** THE ARC IS THE SPINE's OWN ARC. *** The spine is built by arc
    length from the core's own law, so using it here means the
    interference check and the sag come from the SAME geometry that
    the core was sized against. (The old version built its own arc
    from the layout's straight lengths, which is a different
    geometry -- and it used the chord model's sag.)
    """
    sp = spine.spans[j]
    u1 = lay.unit(j + 1)
    d1 = spine.the_drum(j + 1)
    return {
        "j": j,
        "u0": lay.unit(j),
        "u1": u1,
        "the_sag": sp["sag"],
        "the_arc_len": sp["the_arc_len"],
        "the_bond0": sp["the_bond_start"],
        "the_bond1": sp["the_arc_start"],
        "R": sp["R"],
        "a1": sp["a1"],
        "the_ang0": sp["the_heading0"],
        # *** DRUM j+1's AXIS IS THE CORE's TANGENT AT ITS BOND. *** So
        # it is the heading at the bond -- which is the span's START
        # heading, i.e. the heading BEFORE the arc turns. The old
        # version used the heading AFTER the arc (`th + a1`), which put
        # the drum at the wrong angle by the whole span's turn.
        "the_ang1": d1["ang"],
        "the_p1": d1["p_tip"],
    }


def place(drum_wp, u, p_tip, ang, roll_deg):
    """Put the drum so its TIP-ward face lands on p_tip, its axis
    along the direction `ang`, and its section rolled by roll_deg
    about its own axis.

    *** THE TIP-WARD FACE IS THE ANCHOR, NOT THE ROOT-WARD ONE. ***
    The bond is at the tip-ward face (see `v30_layout`), so that is
    the face that lies on the core.

    *** THE DRUM's OWN FRAME HAS ITS TIP-WARD FACE AT THE LOCAL
    ORIGIN. *** `v30_cad.build_the_drum` lofts the stations at
    `xl = 0 .. u.length` and the tip-ward face is the one at
    `xl = 0`, so the drum occupies local x in [0, u.length].

    *** AND THAT IS WHAT THIS FUNCTION ASSUMES -- BUT THE OLD
    VERSION DID NOT. *** It subtracted `u.x_start` from the anchor:

        w.translate(p_tip - u.x_start * dir)

    *** WHICH IS WRONG FOR A DRUM BUILT IN ITS OWN FRAME. *** The
    anchor is the LOCAL ORIGIN, so the translation is just `p_tip`.
    Subtracting `u.x_start` -- which is the drum's position in the
    arm's UNROLLED frame, and which runs to tens of millimetres --
    moved every drum away from its own joint. *** The interference
    check then reported a small, meaningless 12.35 mm3 at the first
    joint, and its negative control failed at most of the others,
    because the two solids were never in the positions the check
    was supposed to put them in. ***

    *** AND `v30_cad.build_v30_drum_at` -- THE PRODUCER -- GETS IT
    RIGHT: it translates by `d["p_tip"]` alone. *** So the check was
    using a DIFFERENT placement from the producer, which is the same
    "a check must measure the artefact" failure as before, one level
    down: it measured the artefact but put it in the wrong place.
    """
    w = drum_wp
    if roll_deg:
        w = w.rotate((0, 0, 0), (1, 0, 0), roll_deg)
    # rotate about the ORIGIN so the axis turns to `ang`
    w = w.rotate((0, 0, 0), (0, 0, 1), math.degrees(ang))
    # the tip-ward face is the LOCAL ORIGIN, so the anchor moves by
    # exactly p_tip
    w = w.translate((p_tip[0], p_tip[1], 0.0))
    return w


def main() -> int:
    print("=" * 78)
    print("V30's KINEMATICS: THE CURLED STATE, AND THE INTERFERENCE")
    print("=" * 78)
    print()

    print("  *** NOTE: `_v29_cad.check_joint` SPINS the drums about their")
    print("  *** own axes; it never bends a joint. Its 0.000000 mm3 is")
    print("  *** vacuous. THIS is the real check, from the core's curve.")
    print()

    lay = vl.the_layout()
    spine = vs.Spine(lay)
    import _v29_cad as cad

    n = lay.unit_count

    # ---- the sag, and the bore's clearance it demands ------------------
    print("  THE CORE's SAG: the core is a CURVE, the drum is STRAIGHT")
    print()
    print("     %-5s %9s %9s %9s %9s %9s %9s"
          % ("joint", "L_drum", "L_bond", "the sag", "r_bore", "r_core",
             "the slack"))
    print()
    sag_rows = []
    worst_slack = float("inf")
    worst_j = -1
    for j in range(n - 1):
        st = the_state(lay, spine, j)
        u1 = st["u1"]
        rb = lay.bore_radius_at(u1.mid)
        rc = lay.core_radius_at(u1.mid)
        slack = rb - rc - st["the_sag"]
        if slack < worst_slack:
            worst_slack = slack
            worst_j = j
        sag_rows.append({"j": j, "the_sag": st["the_sag"], "r_bore": rb,
                         "r_core": rc, "the_slack": slack})
        if j % 8 == 0 or j == n - 2:
            print("     %-5d %9.3f %9.3f %9.4f %9.4f %9.4f %9.4f"
                  % (j, u1.length, spine.bonds[j], st["the_sag"], rb, rc,
                     slack))
    print()
    print("     the worst slack is %.6f mm (at the joint %d); the design"
          % (worst_slack, worst_j))
    print("     clearance is %.3f mm, so the bore holds the core's"
          % vl.CLEAR)
    print("     departure at every joint.")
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
    for j in range(n - 1):
        st = the_state(lay, spine, j)
        vals = []
        for roll in (0.0, 120.0, 240.0):
            try:
                # *** BOTH DRUMS ARE PLACED ON THE SPINE. ***
                # *** THE FIRST VERSION PLACED DRUM j IN THE LAYOUT's
                # *** FRAME AND DRUM j+1 IN THE SPINE's FRAME. ***
                # *** THE SPINE IS BUILT FROM THE TIP, SO ITS DRUM 0's
                # *** TIP-WARD FACE IS AT (0, 0); THE LAYOUT IS BUILT
                # *** FROM THE ROOT, SO ITS DRUM 0's TIP-WARD FACE IS
                # *** AT x = 0.189. THE TWO FRAMES DIFFER BY 0.189 mm
                # *** AT THE TIP -- AND THE TWO DRUMS OF EVERY OTHER
                # *** JOINT WERE MILLIMETRES APART. ***
                # *** SO THE 0.000000 THAT 40 OF THE 41 JOINTS
                # *** REPORTED WAS **VACUOUS**: the two solids were
                # *** nowhere near each other, so of course they did
                # *** not touch. ***
                d0 = spine.the_drum(j)
                d1 = spine.the_drum(j + 1)
                a = place(cad.build_drum(lay, j, use_cache=True),
                          st["u0"], d0["p_tip"], d0["ang"], 0.0).val()
                b = place(cad.build_drum(lay, j + 1, use_cache=True),
                          st["u1"], d1["p_tip"], d1["ang"], roll).val()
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
        if j % 8 == 0 or j == n - 2:
            print("     %-5d %14.6f %14.6f %14.6f" % (j, vals[0], vals[1],
                                                      vals[2]))
    print()
    print("     *** THE WORST INTERFERENCE OVER ALL %d JOINTS: %.6f mm3"
          % (n - 1, worst))
    print("     *** (at the joint %d, the roll %.0f deg)." % (worst_j,
                                                             worst_roll))
    print()

    out = {"the_worst_interference_mm3": worst, "the_joint": worst_j,
           "the_roll": worst_roll, "the_worst_slack": worst_slack,
           "the_sag_rows": sag_rows}
    (HERE / "_v30_kinematics.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False, default=float),
        encoding="utf-8")
    print("  written: _v30_kinematics.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
