"""DOES THE +-25 mm OFFSET PUT THE FASTENER's HOLE ON THE PANEL's OWN
MATERIAL?

**WHY.**  The offset sweep found that a symmetric tangent offset of
**+-25 mm** clears every motor (and +-26 already clashes by
0.35 mm3, so +-25 has a 1 mm margin).  **But a hole is only useful if
the panel is solid where it is.**  The panel's own shell, its ribs and
its boss all have to be there.

**AND THE HOLE's POSITION ON THE PANEL MUST NOT FALL ON:**
* the panel's **edge** (where the hole would break out);
* the **window surround** (the observation window's frame);
* the **seam** with the neighbouring panel;
* the panel's own **boss** -- because the boss is where the screw
  bears, and the boss has to be **under** the hole, not beside it.

**THE MEASUREMENT IS DONE ON THE REAL PANEL.**  For each candidate
offset, the panel is sliced at the fastener's height and the section
is checked: is there material all the way round the hole?  The
"material all the way round" test is done by probing a ring of points
at the hole's radius.

THE NEGATIVE CONTROL: the same test at an offset where the hole falls
off the panel must report **no material**.  And the test at the
current +-35 must report **material**, because the current design
works.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import model_contract as mct  # noqa: E402
import root_cover  # noqa: E402

THE_ROWS = (-84.0, -76.0)
THE_AXIS_R = 144.69
THE_HOLE_D = 3.4
#: THE **RING's **PROBE **RADIUS**, mm *** *** *** *** *** -- *** **JUST **OUTSIDE
#: *** **THE **HOLE's **EDGE**, *** **SO **IT **TESTS **THE **MATERIAL **AROUND **IT**.
THE_PROBE_R = 2.2
#: THE **NUMBER **OF **PROBE **POINTS**, *** *** *** *** ***.
THE_PROBES = 16


def _the_azimuth(normal_deg: float, offset: float) -> float:
    normal = math.radians(normal_deg)
    tx = -math.sin(normal)
    ty = math.cos(normal)
    x = THE_AXIS_R * math.cos(normal) + offset * tx
    y = THE_AXIS_R * math.sin(normal) + offset * ty
    return math.degrees(math.atan2(y, x))


def _the_axis_point(normal_deg: float, offset: float, z: float):
    normal = math.radians(normal_deg)
    tx = -math.sin(normal)
    ty = math.cos(normal)
    x = THE_AXIS_R * math.cos(normal) + offset * tx
    y = THE_AXIS_R * math.sin(normal) + offset * ty
    return x, y, z


def _the_ring_is_solid(panel: cq.Shape, point, azimuth_deg: float,
                       z: float) -> int:
    """How many of the probe points around the hole are in material.

    *** AND **THE **PROBES **MUST **BE **TAKEN **IN **THE **PANEL's **OWN **PLANE**,
    # *** *** *** *** *** **WHICH **IS **THE **RADIAL-TANGENTIAL **PLANE**, *** **NOT
    # *** *** *** *** *** **THE **RADIAL-AXIAL **ONE** *** *** *** *** ***.
    # *** *** *** *** *** **THE **FIRST **VERSION **PROBED **IN **Z**, *** **AND
    # *** *** *** *** *** **THE **PANEL **IS **A **RADIAL **CURVE**, *** **SO **THOSE
    # *** *** *** *** *** **PROBES **ALL **MISSED **THE **PANEL** *** *** *** *** ***.
    #
    # *** AND **THE **RING **MUST **BE **PUSHED **INWARD **ALONG **THE **AXIS**
    # *** *** *** *** *** **TO **WHERE **THE **MATERIAL **IS**, *** **BECAUSE **THE
    # *** *** *** *** *** **AXIS **POINT **IS **ON **THE **OUTSIDE **OF **THE **PANEL**
    # *** *** *** *** *** **BY **0.1 mm**, *** **AND **SO **A **RING **DRAWN **THERE
    # *** *** *** *** *** **IS **ENTIRELY **IN **AIR** *** *** *** *** ***.
    inward = (-math.cos(math.radians(azimuth_deg)),
              -math.sin(math.radians(azimuth_deg)), 0.0)
    solid = 0
    radial = (math.cos(math.radians(azimuth_deg)),
              math.sin(math.radians(azimuth_deg)), 0.0)
    tangent = (-radial[1], radial[0], 0.0)
    # find the depth at which the material starts
    depth = None
    for step in range(0, 40):
        t = 0.2 * step
        probe = cq.Solid.makeCylinder(
            0.2, 0.3, cq.Vector(point[0] + inward[0] * t,
                                 point[1] + inward[1] * t,
                                 point[2]), cq.Vector(0.0, 0.0, 1.0))
        try:
            common = panel.intersect(probe)
        except Exception:
            continue
        if common is not None and common.Volume() > 1.0e-6:
            depth = t
            break
    if depth is None:
        return 0
    base = (point[0] + inward[0] * (depth + 0.2),
            point[1] + inward[1] * (depth + 0.2),
            point[2])
    for index in range(THE_PROBES):
        angle = 2.0 * math.pi * index / THE_PROBES
        px = base[0] + THE_PROBE_R * math.cos(angle) * radial[0] \
            + THE_PROBE_R * math.sin(angle) * tangent[0]
        py = base[1] + THE_PROBE_R * math.cos(angle) * radial[1] \
            + THE_PROBE_R * math.sin(angle) * tangent[1]
        pz = base[2]
        probe = cq.Solid.makeCylinder(0.15, 0.3, cq.Vector(px, py, pz),
                                      cq.Vector(0.0, 0.0, 1.0))
        try:
            common = panel.intersect(probe)
        except Exception:
            continue
        if common is not None and common.Volume() > 1.0e-6:
            solid += 1
    return solid


def main() -> int:
    # *** AND **THE **VOID **GUARD**: *** **A **SUPERSEDED **CHECK **MUST
    # *** **NOT **BE **RUN**, *** **FOR **ITS **LAW **IS **THE **ONE **THAT
    # *** **WAS **REPLACED** *** **-- **AND **A **PLAIN **RE-RUN **ERASES
    # *** **THE **VOID **MARK**, *** **AND **THEN **THE **TRACKER **CANNOT
    # *** **TELL **THAT **THE **CHECK **WAS **SUPERSEDED** *** *** *** *** ***.
    import v30_artefact_guard as the_guard
    the_guard.the_refuse_if_void("v30_hole_support.json")
    contract = mct.load_contract()
    cover = root_cover.build_root_cover(contract)

    bosses = cover.nut_bosses
    by_row: dict[float, list[dict[str, Any]]] = {}
    for boss in bosses:
        by_row.setdefault(boss["the_row_z_mm"], []).append(boss)

    normals: dict[str, list[float]] = {}
    for z in THE_ROWS:
        for boss in by_row[z]:
            axis = boss["the_axis_point"]
            azimuth = math.degrees(math.atan2(axis[1], axis[0]))
            normals.setdefault(boss["the_panel"], []).append(azimuth)
    means = {panel: sum(values) / len(values)
             for panel, values in normals.items()}

    print("=== THE HOLE's SUPPORT, AT THE CURRENT +-35 AND AT +-25 ===")
    results = []
    ok_current = True
    ok_shifted = True
    for z in THE_ROWS:
        for boss in by_row[z]:
            panel = boss["the_panel"]
            normal_deg = means[panel]
            shape = cover.components[panel]
            line = "  z %+7.1f  %-28s :" % (z, panel)
            entry = {"the_row_z_mm": z, "the_panel": panel}
            for label, offset in (("+-35", 35.0), ("+-25", 25.0)):
                counts = []
                for sign in (-1.0, 1.0):
                    azimuth = _the_azimuth(normal_deg, sign * offset)
                    point = _the_axis_point(normal_deg, sign * offset, z)
                    counts.append(_the_ring_is_solid(shape, point, azimuth, z))
                worst = min(counts)
                line += "  [%s: %2d/%2d probes in material]" % (
                    label, worst, THE_PROBES)
                entry[label] = {"the_counts": counts, "the_worst": worst}
                if label == "+-35" and worst < THE_PROBES:
                    ok_current = False
                if label == "+-25" and worst < THE_PROBES:
                    ok_shifted = False
            print(line)
            results.append(entry)
    print()

    print("=== THE VERDICT ===")
    print("  the current +-35: every hole is ringed by material: %s"
          % ("YES" if ok_current else "NO"))
    print("  the shifted +-25: every hole is ringed by material: %s"
          % ("YES" if ok_shifted else "NO"))
    print()

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL ===")
    # a hole placed out on the panel's edge must have NO material
    boss = by_row[THE_ROWS[0]][0]
    panel = boss["the_panel"]
    shape = cover.components[panel]
    normal_deg = means[panel]
    # the offset that puts the hole past the panel's edge
    edge_offset = 175.0
    azimuth = _the_azimuth(normal_deg, edge_offset)
    point = _the_axis_point(normal_deg, edge_offset, THE_ROWS[0])
    count = _the_ring_is_solid(shape, point, azimuth, THE_ROWS[0])
    print("  a hole at the offset %.0f mm (off the panel): %d of %d probes "
          "in material" % (edge_offset, count, THE_PROBES))
    print("  it must be 0, or the test cannot tell an edge from a hole")
    # and the real one must be full
    azimuth = _the_azimuth(normal_deg, 35.0)
    point = _the_axis_point(normal_deg, 35.0, THE_ROWS[0])
    count_real = _the_ring_is_solid(shape, point, azimuth, THE_ROWS[0])
    print("  a hole at the real offset 35 mm: %d of %d probes in material"
          % (count_real, THE_PROBES))
    control_ok = (count == 0 and count_real == THE_PROBES)
    print("  THE CONTROL: %s"
          % ("PASSES -- the test tells an edge from a real hole"
             if control_ok else "FAILS"))

    out = {"the_positions": results,
           "the_current_ok": ok_current,
           "the_shifted_ok": ok_shifted,
           "the_control_ok": control_ok}
    out_file = HERE / "v30_hole_support.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if (control_ok and ok_shifted) else 1


if __name__ == "__main__":
    raise SystemExit(main())
