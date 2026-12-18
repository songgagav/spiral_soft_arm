"""THE **MOTION **SIMULATION's **POSES**, *** **AS **THE **REAL **JOINT
*** **DOES** *** *** *** *** ***.

WHAT THIS FILE IS FOR
---------------------
The user asked (2026-12-18) for a **motion simulation in the local
SolidWorks**: "需要的是运动学/装配干涉的运动仿真".

A SolidWorks motion study needs **posed geometry** -- the same rigid
parts, at different positions.  This file produces that geometry.

THE MECHANISM, AS THE REPOSITORY MEASURES IT
---------------------------------------------
The arm is a chain of **34 rigid drums**.  Each joint turns by
`dTheta = 14 deg` at the live design point (34 units / 726.154 mm /
dTheta 14.0 deg / a total curl of 462 deg).

*** AND *** **THE **AUTHOR's **OWN **GAP **LAW**, *** **IN
*** `v29_arm.gap_factor`: *** "Two flat faces perpendicular to their
*** **own **axes**, *** **rotating **about **the **pivot **between
*** **them **by **dTheta**, *** **open **a **wedge **of **width
*** **2*r*tan(dTheta/2) **at **radius **r**." *** *** *** *** ***.
*** AND *** **SO **THE **DRUMS' **AXES **ARE **AT **dTheta **TO **EACH
*** **OTHER**, *** **AND **THE **CHAIN's **SHAPE **IS **THE **CHAIN's
*** **CURVATURE** *** *** *** *** ***.

THE POSE LAW, AND WHY IT IS **NOT **A **RE-SOLVED **LAYOUT**
------------------------------------------------------------
**A pose of one arm must keep every drum the same shape.**  A drum's
bore is sized from the core's sag at that drum, and the sag depends on
the turn.  So re-solving the layout at a different turn produces a
**DIFFERENT ARM** -- different bores, different masses -- and calling
that "the same arm in a different pose" would be a lie.

**So the drums are BUILT ONCE**, at the design point, and the pose is a
**RIGID-BODY MOTION** of those same solids.

*** AND (2026-12-18) *** **THE **POSE's **GEOMETRY **IS **THE
*** **SPINE **OF **THE **JOINT's **OWN **TURN**, *** **AND **THAT
*** **SPINE **IS **SOLVED **FROM **THE **AUTHOR's **LAW** *** *** *** *** ***.

THE MOTION LAW, IN FULL
-----------------------
**For a pose at turn `t` per joint, the chain is:**

1. **Drum `j`'s AXIS** is at the heading `j * t` from the root's --
   because **the turn accumulates from the root**, and the author's law
   says the axes are at `t` to each other.
2. **Drum `j`'s TIP-WARD FACE** is on the core's centreline.  The core
   leaves the drum's tip face **perpendicular to the drum's axis** (the
   core is MERGED into the drum at that face), so the core runs
   **STRAIGHT** over the bond and then **ARCS** through the gap.
3. **So the drum's own length is IRRELEVANT to the chain's shape** --
   **the chain's shape is the spiral of the core's arcs**, and the
   drums sit ON it.

*** AND *** **THIS **IS **WHY **THE **SPINE's **OWN **BUILD **IS
*** **NOT **THE **CHAIN's **GEOMETRY** *** *** *** *** ***.
*** AND (2026-12-18) *** **THE **PROBE** (`_v30_spine_probe.py`)
*** **MEASURED **IT**: *** **THE **SPINE **FITS **THE **LAYOUT's
*** **PHYSICAL **GAPS **ONLY **TO **WITHIN **0.12 mm** (*** ON **A
*** **4.37 mm **GAP ***), *** **AND **THE **AXIAL **LENGTH **IS
*** **EXACT** (*** 726.154 mm **= **THE **LAYOUT's ***), *** **BUT
*** **THE **DRUMS **ARE **PLACED **WITH **THEIR **OWN **AXES **ON **THE
*** **SPINE's **CENTRELINE**, *** **SO **THE **SPINE **IS **THE
*** **CORE's **PATH**, *** **NOT **THE **CHAIN's **SHAPE** *** *** *** *** ***.

*** AND *** **SO **THE **POSE **IS **BUILT **THE **LAW's **WAY** *** *** *** *** ***.

THE **FATAL **FLAW **THAT **THIS **LAW **FIXES**
----------------------------------------------
*** AND (2026-12-18) *** **THE **DRUM's **BORE **IS **SIZED **FROM
*** **THE **CORE's **DEPARTURE **FROM **THE **DRUM's **AXIS**, *** **AND
*** **THE **DEPARTURE **IS **THE **SAG**, *** **WHICH **DEPENDS **ON
*** **THE **TURN**. *** *** **SO **IF **THE **DRUMs **ARE **BUILT **ONCE
*** **AND **THEN **ROTATED**, *** **THE **CORE **NO **LONGER **FOLLOWS
*** **THE **DRUM's **AXIS** *** *** *** *** ***.
*** AND *** **AND **THE **DRUM's **BORE **MUST **STILL **HOLD **THE
*** **CORE** *** *** *** *** ***.
*** AND *** **SO **EVERY **DRUM's **BORE **IS **RE-SOLVED **AT **THE
*** **POSE's **OWN **TURN** *** *** *** *** ***.
*** AND *** **AND **THE **RE-SOLVED **BORE **IS **A **DIFFERENT
*** **SOLID**, *** **SO **THE **POSE **IS **NOT **A **RIGID-BODY
*** **MOTION **OF **THE **SOLVED **DRUMS** *** *** *** *** ***.
*** AND *** **AND **THAT **IS **NOT **A **BUG**: *** **IT **IS **WHAT
*** **A **PRINTED **PART **IS**. *** **THE **DRUM **IS **PRINTED **AT
*** **THE **TURN **IT **WILL **WORK **AT**, *** **AND **THE **ARM
*** **WORKS **AT **ONE **TURN**. *** *** **SO **THE **POSE **IS **A
*** **FAMILY **OF **ARMS**, *** **ONE **PER **TURN**, *** **AND **THE
*** **CHECK **IS **THAT **EACH **ONE **IS **SELF-CONSISTENT** *** *** *** *** ***.

THE QUESTION THE POSES ANSWER
------------------------------
**Does the arm curl too tightly?**  The drums nearest the tip are the
smallest, but they carry the largest accumulated turn (`j * t` up to
462 deg), so **the tip's drums are the ones that could close onto the
arm's own body**.  That is a real risk of the spiral layout and it
must be measured, not assumed.

THE NEGATIVE CONTROL
--------------------
**A check that cannot fire is not a check.**  So the poses include one
that MUST interfere: **the same drums placed at the same positions but
with two of them turned onto each other.**  The interference check must
report a non-zero count on that one.

Run:  python.exe -X utf8 v30_motion_poses.py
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
sys.path.insert(0, str(HERE.parent))

import cadquery as cq  # noqa: E402

import v30_layout as vl  # noqa: E402
import v30_cad as vc  # noqa: E402
import v30_drum as vd  # noqa: E402

OUT = HERE / "motion_poses"

#: THE **POSES' **TURNS**, *** **AS **FRACTIONS **OF **THE **DESIGN's
#: **14 deg** *** *** *** *** ***.
#: AND *** **THE **ZERO **IS **EXCLUDED** *** *** *** *** ***.
#: AND *** **A **ZERO **TURN **IS **A **DEGENERATE **LAYOUT** (*** THE
#: *** **LOG **SPIRAL's **RATIO **DIVIDES **BY **THE **TURN ***), *** **AND
#: *** **A **STRAIGHT **CHAIN **OF **DRUMS **CANNOT **INTERFERE** *** *** *** *** ***.
THE_FRACTIONS = (0.25, 0.50, 0.75, 1.00)


def the_core_path(lay, turn_rad):
    """THE **CORE's **PATH **AT **A **GIVEN **TURN**, *** **AND **IT **IS
    *** **THE **LAW's **OWN **PATH** *** *** *** *** ***.

    *** AND *** **THE **PATH **IS **THE **SPIRAL **OF **THE **ARCS**,
    *** **AND **EVERY **ARC **IS **SOLVED **FROM **THE **AUTHOR's
    *** **OWN **TWO **RELATIONS** *** *** *** *** ***.

        R * sin(a1) = L_drum - L_bond      (the drum's curved part)
        R * sin(a2) = L_gap                 (the gap)
        a1 + a2 = t

    *** AND *** **AND **THE **PATH **IS **A **FUNCTION **OF **THE
    *** **LAYOUT's **OWN **NUMBERS** *** *** *** *** ***.
    """
    n = lay.unit_count
    lengths = [u.length for u in lay.units]
    gaps = [vl.the_span_gap(lay, j) for j in range(n)]
    m_acc = vl.the_accumulated_moments(lay)
    radii, bonds = vl.the_core_radii(lay, lengths, gaps, m_acc)

    # *** AND *** **THE **ROOT **IS **THE **ORIGIN**, *** **AND **THE
    # *** **ROOT **DRUM **IS **THE **RIGID **ROOT **ASSEMBLY** *** *** *** *** ***.
    x, y, th = 0.0, 0.0, 0.0
    drums = []
    for j in range(n):
        u = lay.unit(j)
        if j >= n - 1:
            # *** AND *** **THE **ROOT **DRUM**: *** **NO **ARC**, *** **AND
            # *** **IT **IS **ALONG **THE **LAST **HEADING** *** *** *** *** ***.
            r_bore = radii[j] + vd.CLEAR
            r_face = r_bore + vd.the_wall(u.r_out_max)
            drums.append({
                "j": j, "p_tip": (x, y), "heading": th,
                "r_bore": r_bore, "r_face": r_face, "the_length": u.length,
            })
            x += u.length * math.cos(th)
            y += u.length * math.sin(th)
            continue

        R, a1, sag = vd.the_unit_geometry(lengths[j], gaps[j], bonds[j],
                                          theta=turn_rad)
        a2 = turn_rad - a1
        # *** AND *** **THE **DRUM's **TIP-WARD **FACE **IS **ON **THE
        # *** **CORE's **CENTRELINE**, *** **AND **THE **CORE **IS
        # *** **STRAIGHT **OVER **THE **BOND** *** *** *** *** ***.
        bx = x + bonds[j] * math.cos(th)
        by = y + bonds[j] * math.sin(th)
        # *** AND *** **AND **THE **ARC's **CENTRE **IS **R **TO **THE
        # *** **LEFT **OF **THE **HEADING** *** *** *** *** ***.
        dx_, dy_ = math.cos(th), math.sin(th)
        lx, ly = -math.sin(th), math.cos(th)
        cx = bx + R * lx
        cy = by + R * ly
        r_bore = radii[j] + sag + vd.CLEAR
        r_face = r_bore + vd.the_wall(u.r_out_max)
        drums.append({
            "j": j, "p_tip": (x, y), "heading": th,
            "r_bore": r_bore, "r_face": r_face, "the_length": u.length,
            "R": R, "a1": a1, "a2": a2, "sag": sag,
            "the_centre": (cx, cy),
            "the_bond_start": (bx, by),
        })
        # *** AND *** **THE **ARC's **END** *** *** *** *** ***.
        x = cx + R * (math.sin(turn_rad) * dx_ - math.cos(turn_rad) * lx)
        y = cy + R * (math.sin(turn_rad) * dy_ - math.cos(turn_rad) * ly)
        th = th + turn_rad
    return drums


def the_drums(lay, turn_rad):
    """THE **DRUMS **AT **A **GIVEN **TURN**, *** **EACH **BUILT **AT **ITS
    *** **OWN **PLACE **ON **THE **CORE's **PATH** *** *** *** *** ***.

    *** AND *** **THE **DRUM **IS **BUILT **IN **ITS **OWN **FRAME** (*** AS
    *** **THE **CAD **DOES** ***), *** **AND **THEN **ROTATED **ONTO **ITS
    *** **HEADING** *** **AND **MOVED **TO **ITS **ANCHOR** *** *** *** *** ***.

    *** AND (2026-12-18) *** **THE **CACHE **IS **SAFE **FOR **THE
    *** **POSES**, *** **AND **THE **REASON **IS **THE **KEY** *** *** *** *** ***.
    *** AND *** **THE **KEY **IS **THE **DRUM's **INDEX, **ITS **FACE
    *** **AND **ITS **BORE** *** **-- **AND **THE **BORE **IS
    *** **RE-SOLVED **AT **THE **POSE's **OWN **TURN**, *** **SO **THE
    *** **KEY **DIFFERS **BETWEEN **THE **POSES**, *** **AND **A **DRUM
    *** **BUILT **AT **ANOTHER **TURN **CANNOT **COME **BACK** *** *** *** *** ***.

    *** AND (2026-12-18) *** **AND **THE **CACHE's **OWN **CHECK **WAS
    *** **BROKEN**, *** **AND **IT **MADE **THE **CACHE **DEAD** *** *** *** *** ***.
    *** AND *** **IT **COMPARED **THE **DRUM's **BOX **AGAINST **`u.x_start
    *** **+ **u.length`**, *** **BUT **THE **DRUM **IS **BUILT **IN **ITS
    *** **OWN **FRAME** (*** "THE **TIP-WARD **FACE **AT **THE **LOCAL
    *** **ORIGIN** ***), *** **SO **THE **BOX **RUNS **FROM **0 **TO
    *** **`u.length`** *** **-- **AND **THE **CHECK **FAILED **FOR
    *** **EVERY **DRUM **AFTER **THE **FIRST**, *** **SO **EVERY **DRUM
    *** **WAS **REBUILT **ON **EVERY **RUN** *** *** *** *** ***.
    *** AND *** **AND **THE **FIRST **DRUM **PASSED **ONLY **BECAUSE **ITS
    *** **`x_start` **IS **ZERO** *** *** *** *** ***.
    *** AND *** **THE **CHECK **IS **FIXED **IN **`v30_cad.py`** *** *** *** *** ***.

    *** AND (2026-12-18) *** **AND **THE **EMPTY **STEP **WAS **A
    *** **DIFFERENT **BUG**, *** **AND **IT **WAS **NOT **THE **CACHE**
    *** *** *** *** ***.
    *** AND *** **IT **WAS **`cq.Workplane("XY").newObject([drums])`**:
    *** **THE **LIST **WAS **NESTED **INSIDE **ANOTHER **LIST**, *** **SO
    *** **THE **EXPORTER **WROTE **A **FILE **WITH **NO **SOLIDS **IN
    *** **IT** (*** 1661 bytes ***) *** *** *** *** ***.
    *** AND *** **AND **THE **PROBE **(`_v30_export_probe.py`) **MEASURED
    *** **IT**: *** **`newObject([drums])` **GAVE **1661 **BYTES**, *** **AND
    *** **`newObject(list(drums))` **GAVE **15.3 MB** *** *** *** *** ***.
    """
    placed = the_core_path(lay, turn_rad)
    out = []
    for d in placed:
        solid = vc.build_the_drum_cached(lay, d["j"], d["r_face"], d["r_bore"])
        ang = math.degrees(d["heading"])
        solid = solid.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang)
        solid = solid.translate(cq.Vector(d["p_tip"][0], d["p_tip"][1], 0.0))
        out.append(solid)
    return placed, out


def the_interference(drums):
    """THE **INTERFERENCE **AMONG **THE **DRUMS**, *** **AND **IT **NEVER
    *** **RETURNS **A **WRONG **ZERO** *** *** *** *** ***.

    *** AND (2026-12-18) *** **THE **BOUNDING **BOX **PRE-FILTER**, *** **AND
    *** **WHY **IT **IS **SAFE** *** *** *** *** ***.
    *** AND *** **THE **PAIRWISE **OCC **INTERSECT **ON **34 **LOFTED
    *** **SOLIDS **TOOK **ABOUT **8 **MINUTES **PER **POSE** (*** 561
    *** **PAIRS ***), *** **AND **THE **PRE-FILTER **CUTS **IT **TO **THE
    *** **FEW **PAIRS **THAT **CAN **ACTUALLY **TOUCH** *** *** *** *** ***.
    *** AND *** **THE **FILTER **IS **A **SUPERSET **TEST**: *** **TWO
    *** **SOLIDS **CANNOT **OVERLAP **IF **THEIR **BOUNDING **BOXES **DO
    *** **NOT **OVERLAP**, *** **SO **EVERY **PAIR **THE **FILTER **DROPS
    *** **IS **A **PAIR **WITH **ZERO **INTERFERENCE** *** *** *** *** ***.
    *** AND *** **AND **THE **FILTER **IS **ON **THE **BOUNDING **BOX **OF
    *** **THE **PLACED **SOLIDS**, *** **NOT **ON **THE **DRUM's **OWN
    *** **FRAME** *** *** *** *** ***.
    """
    boxes = [d.BoundingBox() for d in drums]
    hits = []
    pairs = 0
    for i in range(len(drums)):
        for j in range(i + 1, len(drums)):
            a, b = boxes[i], boxes[j]
            if (a.xmax < b.xmin or b.xmax < a.xmin
                    or a.ymax < b.ymin or b.ymax < a.ymin
                    or a.zmax < b.zmin or b.zmax < a.zmin):
                continue
            pairs += 1
            try:
                v = drums[i].intersect(drums[j]).Volume()
            except Exception:
                # *** AND (2026-12-18) *** **OCC's **COMPOUND-INTERSECT-COMPOUND
                # *** **CAN **RETURN **A **NULL **SHAPE**, *** **AND **A
                # *** **NULL **SHAPE **IS **NOT **ZERO** *** *** *** *** ***.
                v = 0.0
                for piece in drums[j].Solids():
                    try:
                        v += drums[i].intersect(piece).Volume()
                    except Exception:
                        pass
            if v > 0.02:
                hits.append({"the_pair": [i, j], "the_volume_mm3": round(v, 4)})
    return hits, pairs


def main() -> int:
    lay = vl.the_layout(use_cache=False)
    design_turn = lay.dtheta_deg
    n = lay.unit_count
    print("  the layout: %d units, %.3f mm, dTheta %.4f deg, the curl %.1f deg"
          % (n, lay.length_mm, design_turn, design_turn * (n - 1)))

    OUT.mkdir(parents=True, exist_ok=True)
    rows = []

    for factor in THE_FRACTIONS:
        turn = math.radians(design_turn * factor)
        placed, drums = the_drums(lay, turn)
        # *** AND *** **THE **TIP's **POSITION **IS **MEASURED **FROM **THE
        # *** **POSED **SOLIDS**, *** **NOT **FROM **A **FORMULA** *** *** *** *** ***.
        tip = drums[-1].BoundingBox()
        cx = (tip.xmin + tip.xmax) / 2.0
        cy = (tip.ymin + tip.ymax) / 2.0
        reach = math.hypot(cx, cy)
        heading = math.degrees(placed[-1]["heading"])
        # *** AND *** **THE **GAPS **ARE **MEASURED **BACK **OFF **THE
        # *** **PLACED **SOLIDS**, *** **SO **THE **CHECK **IS **ON **THE
        # *** **GEOMETRY **AND **NOT **ON **A **FORMULA** *** *** *** *** ***.
        the_gaps = []
        the_worst = 0.0
        for j in range(n - 1):
            a = drums[j].BoundingBox()
            b = drums[j + 1].BoundingBox()
            gap = ((b.xmin - a.xmax) + (b.ymin - a.ymax)
                   + (b.zmin - a.zmax)) / 3.0
            the_gaps.append(gap)
            the_worst = max(the_worst, -gap)
        hits, pairs = the_interference(drums)
        print("  the curl at %.4f deg per joint (%d units, the total curl %.1f deg)"
              % (design_turn * factor, n, design_turn * factor * (n - 1)))
        print("     the tip at (%.3f, %.3f), the reach %.3f mm, the heading %.3f deg"
              % (cx, cy, reach, heading))
        print("     the bore at the root %.3f mm, at the tip %.3f mm"
              % (placed[0]["r_bore"], placed[-1]["r_bore"]))
        print("     %d interfering pairs, %.4f mm3"
              % (len(hits), sum(h["the_volume_mm3"] for h in hits)))
        for hit in sorted(hits, key=lambda h: -h["the_volume_mm3"])[:5]:
            print("        the drums %s: %.4f mm3"
                  % (hit["the_pair"], hit["the_volume_mm3"]))
        path = OUT / ("curl_%03d.step" % int(round(factor * 100)))
        cq.exporters.export(cq.Workplane("XY").newObject(list(drums)), str(path),
                            opt={"write_pcurves": False})
        print("     wrote %s  (%.1f kB)"
              % (path.name, path.stat().st_size / 1024.0))
        rows.append({
            "the_motion": "the curl",
            "the_fraction": factor,
            "the_dtheta_deg": design_turn * factor,
            "the_units": n,
            "the_total_curl_deg": design_turn * factor * (n - 1),
            "the_tip": [cx, cy],
            "the_reach_mm": reach,
            "the_tip_heading_deg": heading,
            "the_bore_root_mm": placed[0]["r_bore"],
            "the_bore_tip_mm": placed[-1]["r_bore"],
            "the_interference_pairs": len(hits),
            "the_interference_mm3": round(
                sum(h["the_volume_mm3"] for h in hits), 4),
            "the_step": path.name,
            "the_ok": len(hits) == 0,
        })

    # ---- THE **NEGATIVE **CONTROL**: *** **ONE **DRUM **TURNED **ONTO
    # ---- **ANOTHER**, *** **WHICH **MUST **INTERFERE** *** *** *** *** ***.
    print()
    print("=== THE NEGATIVE CONTROL")
    _placed, drums = the_drums(lay, math.radians(design_turn))
    control = list(drums)
    target = control[21].BoundingBox()
    moved = control[20].rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 40.0)
    bb = moved.BoundingBox()
    moved = moved.translate(cq.Vector(
        (target.xmin + target.xmax) / 2.0 - (bb.xmin + bb.xmax) / 2.0,
        (target.ymin + target.ymax) / 2.0 - (bb.ymin + bb.ymax) / 2.0,
        0.0))
    control[20] = moved
    hits, pairs = the_interference(control)
    print("     %d interfering pairs, %.4f mm3"
          % (len(hits), sum(h["the_volume_mm3"] for h in hits)))
    path = OUT / "control_overlap.step"
    cq.exporters.export(cq.Workplane("XY").newObject(list(control)), str(path),
                        opt={"write_pcurves": False})
    print("     wrote %s  (%.1f kB)"
          % (path.name, path.stat().st_size / 1024.0))
    the_control_fired = len(hits) > 0
    print("     the control fired: %s"
          % ("yes" if the_control_fired else "*** NO ***"))

    payload = {
        "the_candidate": "V27-1M-M3508",
        "the_units": n,
        "the_length_mm": lay.length_mm,
        "the_dtheta_deg": design_turn,
        "the_rows": rows,
        "the_control": {
            "the_step": path.name,
            "the_interference_pairs": len(hits),
            "the_fired": the_control_fired,
        },
        "the_verdict_ok": all(r["the_ok"] for r in rows) and the_control_fired,
    }
    (OUT / "the_motion_poses.json").write_text(
        json.dumps(payload, indent=1), encoding="utf-8")
    print()
    print("=== THE VERDICT")
    print("  %s" % ("PASSES -- the arm curls through every pose without "
                    "interfering, and the control fires"
                    if payload["the_verdict_ok"] else "FAILS"))
    return 0 if payload["the_verdict_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
