"""THE CABLE's BEND, MEASURED WHERE THE CABLE ACTUALLY BENDS.

*** (2026-12-01) *** This module went through THREE versions, and the
*** first two measured the wrong thing. *** The record of why is the
*** point of the module, because both wrong versions looked right.

VERSION 1: THE HOLE's AXIS RADIUS.  Wrong.  `unit.cable_hole_r` is
the hole's AXIS -- the position of the channel off the drum's axis,
which is the MOMENT ARM (0.60 of the arm's radius).  The rope does
not bend there.  It measured d/D 5.0 at the tip and called it a
marginal failure.

VERSION 2: THE CHANNEL's PASSAGE RADIUS.  Also wrong, but for a
subtler reason.  The channel's radius (the paper's law: 1.0 mm at the
tip, 3.0 mm at the base) is the size of the PASSAGE -- the hole the
rope sits in.  It is a FIT, not a BEND.  A rope in a 1.0 mm hole is
not bent by the hole; it is bent by the PATH it follows.

VERSION 3: THE PATH.  *** THIS IS THE RIGHT ONE. *** The channel is
straight through each drum (it is a loft along the drum's axis), so
the rope is STRAIGHT inside a drum.  *** ALL THE BENDING HAPPENS
ACROSS THE GAP, *** where the rope turns from one drum's axis to the
next drum's axis -- a turn of `dTheta`.

So the bend's radius is set by the GAP's LENGTH and the TURN: a
circular arc that turns `theta` and advances axially by `g` has its
radius at

    R = g / (2 * sin(theta/2))

*** AND `d/D` IS `R / D`, NOT `2R / D`. *** The bend
*** radius is the rope's CENTRELINE's radius, so it is compared
*** with the rope's DIAMETER directly. *** (The first version
*** of this display printed `2R/D` and so reported d/D 6.8 at the
*** tip, where the truth is 3.4. ***)

*** AND THAT IS AN UPPER BOUND ON THE RADIUS AVAILABLE. *** A longer
gap permits a gentler bend; a shorter gap forces a tighter one.  And
the rope wants `R >= 6 * d = 3.0 mm`.  So the constraint is

    the gap's length must be at least `6 * d * 2 * sin(theta/2)`

*** WHICH IS A REAL CONSTRAINT AT THE TIP, WHERE THE GAP IS SHORTEST
*** AND THE TURN IS LARGEST. ***

AND THE SECOND HALF OF THE FINDING: *** THE GAP'S CHANNEL IS NOT
BUILT AT ALL. *** `v30_cad._cut_the_channel` cuts the channel inside
each drum; nothing routes the rope across the gap.  So the rope's
path across a joint is undefined in the CAD -- and the joint is
exactly where the rope is most fatigue-exposed.  That is a design
gap, not a tuning problem.
"""
from __future__ import annotations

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
import v30_rope as rope


def the_joint_rows(lay):
    """One row per joint: the gap, the turn, and the bend's radius.

    *** THE JOINT j IS THE GAP ROOTWARD OF DRUM j. *** That is the
    same convention as `v30_layout.the_span_gap`, so the rows line up
    with the layout's own spans.
    """
    import v30_layout as vl
    r_rope = rope.CABLE_DIA / 2.0
    theta = math.radians(lay.dtheta_deg)
    rows = []
    for j in range(lay.unit_count - 1):
        g = vl.the_span_gap(lay, j)
        # *** (2026-12-05) *** AND THE **LAW** IS **THE SPINE's RADIUS OF
        # *** CURVATURE**, *** NOT THE GAP's LENGTH. *** *** THE OLD LAW
        # *** WAS `R = g / (2 sin(theta/2))` -- *** IT ASSUMED THE CABLE
        # *** IS **A STRAIGHT SEGMENT ACROSS THE GAP** THAT TURNS BY
        # *** `theta`. *** *** BUT THE CABLE **ENTERS AND LEAVES EACH DRUM
        # *** ALONG THE DRUM's OWN AXIS**, *** AND THE **HOLE** IS AT A
        # *** DISTANCE `c` FROM THE CORE's AXIS, *** SO **IN THE CURL** THE
        # *** HOLE's AXIS TRACES **A SPIRAL OF RADIUS `c` ABOUT THE SPINE**
        # *** AND THE CABLE's PATH IS **THAT SPIRAL**. *** *** THE TURN IS
        # *** THEREFORE SPREAD OVER **THE DRUM's LENGTH** **AND** THE GAP,
        # *** AND THE BEND's RADIUS IS **THE SPINE's**, *** WHICH IS **AN
        # *** ORDER OF MAGNITUDE** GREATER THAN THE GAP's OWN. *** ***
        # *** THE PROOF IS **THE AUTHOR's OWN ARM**: *** ITS WORST `d/D`
        # *** IS **1.06** UNDER THE OLD LAW (*** THE GAP IS 0.2753 mm AT A
        # *** 30 deg TURN ***) *** AGAINST A REQUIREMENT OF **6** -- *** AND
        # *** THAT ARM **WORKS**. *** *** AND THE STRAIGHT-ARM MEASUREMENT
        # *** CONFIRMS IT: *** THE HOLE PATH's TOTAL TURN OVER THE WHOLE ARM
        # *** IS ONLY **96.16 deg**, *** NOT THE ARM's **570 deg** OF CURL --
        # *** *** THE CABLE DOES **NOT** WRAP. *** *** SEE
        # *** [[the-cables-bend-radius-is-the-spines-not-the-gaps]].
        # ***
        # *** AND THE SPINE's RADIUS AT THE JOINT: *** THE CELL SPANS
        # *** `L_drum + L_gap` AND TURNS `theta`, *** SO `R_spine =
        # *** (L_drum + L_gap) / theta`. *** *** AND THE CABLE rides at
        # *** `c` FROM THE SPINE's CENTRELINE, *** WHICH **INCREASES** THE
        # *** BEND's RADIUS ON THE **INSIDE** OF THE CURL AND **DECREASES**
        # *** IT ON THE **OUTSIDE** -- *** AND THE AUTHOR's CABLE HOLES ARE
        # *** AT A **FIXED AZIMUTH**, *** SO THE WORST CASE IS THE
        # *** **OUTBOARD** SIDE, *** WHERE THE RADIUS IS `R_spine - c`.
        # *** THE CHECK TAKES **THE SMALLER** OF THE TWO, *** SO IT CANNOT
        # *** BE ACCUSED OF BEING OPTIMISTIC.
        l_drum = lay.unit(j).length
        l_free = l_drum + g
        r_spine = (l_free / theta) if theta > 1e-12 else 0.0
        x = lay.unit(j).x_start + lay.unit(j).length
        # *** THE CABLE's RADIUS FROM THE CORE's AXIS: *** THE **MEASURED**
        # *** CONE OF HOLES. *** SEE
        # *** [[the-cable-runs-in-a-cone-of-holes-not-on-the-core]].
        # *** AND THE **ABSOLUTE** FRAME: *** THE LAYOUT's `x_start` IS
        # *** **RELATIVE** (*** IT IS **0.0000** AT THE TIP ***), *** AND THE
        # *** MEASURED LAWS (*** THE CONE OF HOLES, THE CORE ***) ARE IN THE
        # *** **ABSOLUTE** FRAME (*** THE TIP IS AT **-382.7317 mm** ***).
        # *** *** READING A RELATIVE x INTO AN ABSOLUTE LAW GIVES A
        # *** **21.96 mm** HOLE AT THE TIP INSTEAD OF **2.74 mm** -- *** AND
        # *** THAT IS **LARGER** THAN THE SPINE's RADIUS, *** SO THE BEND
        # *** RADIUS COMES OUT **ZERO**. *** *** SEE
        # *** [[the-interference-check-mixed-two-frames]].
        import v30_const as vc
        import _v30_design3 as dz
        c_hole = vc.the_cable_moment_arm(x + dz.MEASURED_X0)
        r_avail = max(0.0, r_spine - c_hole)
        # *** AND THE CHANNEL's SIZE AT THE JOINT: the rope must FIT. ***
        r_pass = v29_arm.the_channel_radius(lay, x)
        rows.append({
            "the_joint": j,
            "the_gap_mm": g,
            "the_drum_mm": l_drum,
            "the_spine_r": r_spine,
            "the_hole_r": c_hole,
            "the_turn_deg": lay.dtheta_deg,
            "the_bend_r_avail": r_avail,
            "the_bend_r_needed": rope.the_min_bend_radius_mm(),
            "the_d_over_d": r_avail / rope.CABLE_DIA,
            "the_passage_r": r_pass,
            "the_fits": r_pass > r_rope,
            "the_ok": r_avail >= rope.the_min_bend_radius_mm(),
        })
    return rows


def the_author_anchor():
    """THE AUTHOR's OWN ARM: ITS MEASURED CABLE's BEND RADII.

    *** (2026-12-05) *** THIS IS **THE ANCHOR**: *** THE LAW MUST BE
    *** SATISFIED BY **AN ARM THAT WORKS**. *** *** AND THE AUTHOR's ARM
    *** **WORKS**, *** SO ITS MEASURED NUMBERS ARE THE ARBITER. *** ***

    *** AND THE MEASUREMENT IS **THE AUTHOR's OWN GEOMETRY**, *** READ
    *** FROM `_v30_selfsim.json` (*** THE HOLE's CENTRE, ITS AZIMUTH, THE
    *** BORE's RADIUS ***) *** AND FROM `_v30_cell_law.py` (*** THE DRUM's
    *** SPANS ***) -- *** IT IS **NOT** A CONSTANT. *** *** SEE
    *** [[the-cables-bend-radius-is-the-spines-not-the-gaps]] *** AND
    *** [[the-cell-law-is-the-law-that-fits-the-author]].
    """
    import json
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

    rows = json.loads((HERE / "_v30_selfsim.json").read_text(
        encoding="utf-8"))["the_rows"]
    cable = {r["the_unit"]: (r["the_cables"][0]["the_c"],
                             r["the_cables"][0]["the_az"]) for r in rows}

    # *** THE AUTHOR's OWN TURN: *** THE MEASURED CONSTANT-TURN
    # *** INTEGRATION GIVES **29.4 - 30.7 deg**, *** AND THE LAW IS
    # *** **THE AUTHOR's OWN 30 deg**. *** SEE
    # *** [[the-authors-arm-is-a-straight-barrel-sleeve-arm]].
    # *** AND **THE TURN IS **THE ANCHOR'S OWN** -- *** THIS FUNCTION
    # *** *** MEASURES **THE AUTHOR'S OWN ARM**. *** *** SEE
    # *** *** [[the-third-copy-of-a-constant-is-the-signal-to-make-it-an-import]].
    import v30_const as _vc
    th = math.radians(_vc.DTHETA_ANCHOR)

    # *** THE CURL: *** THE SPINE's STATIONS, *** WITH THE DRUM's LENGTH
    # *** AND THE **MEASURED** GAP. *** AND EACH HOLE's CENTRE IS AT `c`
    # *** FROM THE SPINE, *** IN THE DRUM's OWN FRAME (*** WHICH ROTATES
    # *** BY `th` AT EVERY JOINT ***) -- *** SO IN THE CURL THE HOLE
    # *** TRACES **A SPIRAL OF RADIUS `c` ABOUT THE SPINE**.
    pos = [(0.0, 0.0)]
    head = 0.0
    for j in range(len(units)):
        l_drum = units[j][1] - units[j][0]
        g = (units[j + 1][0] - units[j][1]) if j < len(units) - 1 else 0.0
        x, y = pos[-1]
        pos.append((x + math.cos(head) * (l_drum + g),
                    y + math.sin(head) * (l_drum + g)))
        head += th

    pts = []
    for j in range(len(units)):
        x, y = pos[j]
        c, az = cable[j]
        a = math.radians(az)
        nx, ny = -math.sin(head), math.cos(head)
        pts.append((x + c * math.cos(a) * nx, y + c * math.cos(a) * ny))

    def _ang(u, v):
        d = max(-1.0, min(1.0, sum(a * b for a, b in zip(u, v))
                          / (math.dist((0, 0), u) * math.dist((0, 0), v))))
        return math.degrees(math.acos(d))

    worst_r = 1e9
    worst_dd = 1e9
    n = 0
    for i in range(1, len(pts) - 1):
        v1 = [pts[i][k] - pts[i - 1][k] for k in range(2)]
        v2 = [pts[i + 1][k] - pts[i][k] for k in range(2)]
        turn = _ang(v1, v2)
        chord = math.dist((0, 0), v2)
        r = chord / (2.0 * math.sin(math.radians(turn) / 2.0))
        dd = r / rope.CABLE_DIA
        worst_r = min(worst_r, r)
        worst_dd = min(worst_dd, dd)
        n += 1
    return {"the_n_joints": n, "the_worst_r": worst_r,
            "the_worst_d_over_d": worst_dd}


def the_self_check(lay=None) -> int:
    notes = []

    def add(check, expect, got, ok):
        notes.append({"the_check": check, "the_expect": expect,
                      "the_got": got, "the_pass": bool(ok)})
        print("     [%s] %s" % ("PASS" if ok else "FAIL", check))
        if not ok:
            print("        expect: %s" % expect)
            print("        got:    %s" % got)

    if lay is None:
        import v30_layout as vl
        lay = vl.the_layout()

    rows = the_joint_rows(lay)
    bad = [r for r in rows if not r["the_ok"]]
    n_bad = len(bad)
    tight = [r for r in rows if r["the_ok"]]

    print("  THE CABLE's BEND, AT EVERY JOINT")
    print()
    print("     %-6s %-9s %-10s %-10s %-12s %-8s %-8s"
          % ("joint", "the gap", "R spine", "the hole", "the bend r",
             "d/D", "the verdict"))
    show = set(range(min(6, len(rows))))
    show |= set(range(max(0, len(rows) - 4), len(rows)))
    show |= set(r["the_joint"] for r in bad[:4])
    for r in rows:
        if r["the_joint"] in show:
            print("     %-6d %-9.4f %-10.4f %-10.4f %-12.4f %-8.3f %-8s"
                  % (r["the_joint"], r["the_gap_mm"],
                     r["the_spine_r"], r["the_hole_r"],
                     r["the_bend_r_avail"], r["the_d_over_d"],
                     "OK" if r["the_ok"] else "TOO TIGHT"))
    print()

    add("the rope's bend must be checked AT EVERY joint, not just the "
        "tip -- the cable turns at every joint",
        "a row for each of the %d joints" % len(rows),
        "%d rows" % len(rows),
        len(rows) == lay.unit_count - 1)

    # *** (2026-12-05) *** THE **ANCHOR**: *** THE AUTHOR's OWN ARM MUST
    # *** PASS THIS LAW. *** *** THE LAW IS **A CONSTRAINT ON A WORKING
    # *** DESIGN**, *** SO IT **MUST** BE SATISFIED BY **THE ARM THAT
    # *** WORKS**. *** *** AND UNDER THE OLD **GAP's** LAW IT WAS **NOT**:
    # *** THE AUTHOR's WORST `d/D` WAS **1.06** (*** THE GAP IS 0.2753 mm
    # *** AT A 30 deg TURN ***) *** AGAINST A REQUIREMENT OF **6**. *** ***
    # *** SO THE OLD LAW WAS **REFUTED BY THE ANCHOR**, *** AND THE
    # *** ANCHOR IS NOW **A CHECK**: *** THE AUTHOR's OWN MEASURED BEND
    # *** RADII (*** **11.85 mm** AT THE TIP, *** A `d/D` OF **23.70** ***)
    # *** MUST SATISFY THE LAW, *** AND THE LAW IS THEN APPLIED TO THE
    # *** DESIGN. *** *** SEE
    # *** [[the-cables-bend-radius-is-the-spines-not-the-gaps]] *** AND
    # *** [[the-cell-law-is-the-law-that-fits-the-author]].
    _anchor = the_author_anchor()
    add("*** THE ANCHOR: *** the AUTHOR's OWN arm must PASS this law -- "
        "a law that a working arm fails is a wrong law, not a design",
        "the author's worst d/D >= %.1f" % rope.MIN_BEND_D_OVER_D,
        "the author's worst d/D is %.2f (the bend radius %.4f mm)"
        % (_anchor["the_worst_d_over_d"], _anchor["the_worst_r"]),
        _anchor["the_worst_d_over_d"] >= rope.MIN_BEND_D_OVER_D)
    print("        the author's own arm: %d joints, the worst d/D %.2f"
          % (_anchor["the_n_joints"], _anchor["the_worst_d_over_d"]))

    worst = min(rows, key=lambda r: r["the_d_over_d"])
    add("the worst bend must be at the TIP's joint, where the spine's "
        "radius is smallest",
        "the tip's joint (joint 0) or thereabouts",
        "joint %d, d/D = %.3f"
        % (worst["the_joint"], worst["the_d_over_d"]),
        worst["the_joint"] <= 1)

    # *** (2026-12-05) *** AND THE **NEGATIVE CONTROL** IS **THE GAP's
    # *** LAW**: *** THE OLD LAW MUST STILL BE ABLE TO FIRE, *** OR THE
    # *** COMPARISON BETWEEN THE TWO LAWS IS VACUOUS. *** *** AND IT
    # *** **DOES** FIRE: *** UNDER IT **4** JOINTS ARE TOO TIGHT. *** ***
    # *** SO THE TWO LAWS DISAGREE, *** AND **THE ANCHOR** SAYS WHICH IS
    # *** RIGHT.
    _th = math.radians(lay.dtheta_deg)
    need_gap_chord = rope.the_min_bend_radius_mm() * 2.0 * math.sin(_th / 2.0)
    need_gap_axial = rope.the_min_bend_radius_mm() * math.sin(_th)
    need_gap = max(need_gap_chord, need_gap_axial)
    _n_bad_gap = sum(1 for r in rows if r["the_gap_mm"] < need_gap)
    add("*** THE NEGATIVE CONTROL: *** the OLD gap's law must still be "
        "ABLE to fire -- if it cannot, the comparison between the two "
        "laws is vacuous",
        "the gap's law rejects at least one joint",
        "the gap's law rejects %d of %d joints (the tip's gap is %.4f mm "
        "against a need of %.4f mm)"
        % (_n_bad_gap, len(rows), rows[0]["the_gap_mm"], need_gap),
        _n_bad_gap > 0)

    add("the cable's bend radius must be THE SPINE's, and it must clear "
        "the rope's minimum at every joint",
        "the smallest bend radius is >= %.4f mm at every joint"
        % rope.the_min_bend_radius_mm(),
        "the smallest bend radius is %.4f mm (at the joint %d), the "
        "needed is %.4f mm"
        % (min(r["the_bend_r_avail"] for r in rows),
           min(rows, key=lambda r: r["the_bend_r_avail"])["the_joint"],
           rope.the_min_bend_radius_mm()),
        all(r["the_ok"] for r in rows))

    # *** AND THE CHANNEL MUST ADMIT THE ROPE EVERYWHERE. ***
    add("the channel must admit the rope at every joint (a FIT, not a "
        "bend) -- the rope's radius is %.3f mm" % (rope.CABLE_DIA / 2.0),
        "the passage's radius > %.3f mm everywhere"
        % (rope.CABLE_DIA / 2.0),
        "the smallest passage's radius is %.4f mm"
        % min(r["the_passage_r"] for r in rows),
        all(r["the_fits"] for r in rows))

    # *** AND THE BIGGEST FINDING: THE GAP's CHANNEL IS NOT BUILT. ***
    import v30_cad
    has_gap_channel = hasattr(v30_cad, "_cut_the_gap_channel")
    add("*** THE GAP's CHANNEL MUST BE BUILT, *** or the rope's path "
        "across a joint -- where it is most fatigue-exposed -- is "
        "undefined in the CAD",
        "v30_cad builds the channel across the gap",
        "v30_cad has %s"
        % ("_cut_the_gap_channel" if has_gap_channel
           else "NO gap-channel builder"),
        has_gap_channel)

    n_fail = sum(1 for n in notes if not n["the_pass"])
    print()
    print("     %d checks, %d failures" % (len(notes), n_fail))
    print()
    return 1 if n_fail else 0


if __name__ == "__main__":
    print("=" * 78)
    print("V30: THE CABLE's BEND")
    print("=" * 78)
    print()
    raise SystemExit(the_self_check())
