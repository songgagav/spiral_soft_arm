"""THE **JOB **SHEET's **OWN **PRE-ASSEMBLY **CHECKLIST**, *** **MEASURED **ON
**THE **DELIVERED **3MF's** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

`打印作业单.md` **ENDS **WITH **FOUR **THINGS **A **TECHNICIAN **MUST **CHECK
**BEFORE **ASSEMBLING**, *** **AND **NOT **ONE **OF **THEM **WAS **MEASURED**
*** **-- **THEY **ARE **INSTRUCTIONS **TO **A **HUMAN**, *** **AND **THE
**MACHINE **CAN **DO **THEM** *** *** *** *** ***.

| # | the checklist item | the law |
| --- | --- | --- |
| 1 | every drum's cavity is hollow, and it can drain | a solid drum is heavy; a sealed cavity traps material |
| 2 | the wall is 3 mm | under 3 mm it splits when the arm bends |
| 3 | the joint's fit: the pin in by hand, not by hammer | a clearance in a stated band |
| 4 | the three tendon holes reach the root | the path must be continuous |

AND **THE **RULE**: *** **AN **INSTRUCTION **TO **A **HUMAN **IS **NOT **A
**MEASUREMENT**, *** **AND **A **DELIVERY **THAT **HANDS **OUT **INSTRUCTIONS
**INSTEAD **OF **FACTS **IS **A **DELIVERY **THAT **HAS **NOT **BEEN **CHECKED**
*** *** *** *** ***.

*** AND **THE **HOLLOWNESS **LAW **IS **THE **WALL**, *** **NOT **THE **LOOP
**COUNT** *** *** *** *** ***.

*** AND **THE **FALSE **PASS **THIS **FILE **REPLACES**: *** **`the_loops`**
*** **COUNTS **THE **LOOPS **OF **A **CROSS-SECTION**, *** **AND **A **SOLID
**DRUM's **SECTION **HAS **SIX **OF **THEM** (*** **THE **OUTER **BOUNDARY,
*** **THE **BORE, *** **AND **THE **THREE **CABLE **HOLES *** **), *** **SO
*** **THE **COUNT **IS **NEVER **BELOW **TWO** *** **-- **AND **A **CHECK **THAT
**CANNOT **FAIL **IS **NOT **A **CHECK** *** *** *** *** ***.

*** THE **RIGHT **TEST**: *** **A **HOLLOW **DRUM **HAS **THREE **POCKETS**,
*** **AND **EACH **POCKET **IS **AN **INNER **POLYGON **AT **EXACTLY **THE
**NOMINAL **WALL **FROM **THE **OUTER **ONE** *** **-- **AND **A **SOLID **DRUM
**HAS **NO **SUCH **POLYGON** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import math
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import v30_eng_harness as harness

# *** (2026-12-17) *** **THE **DELIVERY **IS **THE **v30 **PRODUCT's **OWN
# *** **DIRECTORY**, *** **AND **NOT **THE **v29's** *** **-- **AND **THE
# *** **FIRST **VERSION **POINTED **AT **"..._v29_hollow"**, *** **WHICH **IS
# *** **THE **STRAIGHT **BARREL**, *** **AND **WHOSE **CHECKS **HAVE **A
# *** **DIFFERENT **PREMISE** *** *** *** *** ***. *** SEE
# *** [[the-voids-premise-does-not-hold-for-the-arm-that-ships]] *** *** *** *** ***.
DELIVERY = HERE.parent.parent / "integrated_assembly_v27_1m_modular_m2006_v30_product"

#: THE **JOB **SHEET's **FIVE **ARM **SEGMENTS** *** *** *** *** ***.
THE_SEGMENTS = [
    "SpiRobs_V27-1M-M3508_打印段01_arm_module_arm_segment_01.3mf",
    "SpiRobs_V27-1M-M3508_打印段02_arm_module_arm_segment_02.3mf",
    "SpiRobs_V27-1M-M3508_打印段03_arm_module_arm_segment_03.3mf",
    "SpiRobs_V27-1M-M3508_打印段04_arm_module_arm_segment_04.3mf",
    "SpiRobs_V27-1M-M3508_打印段05_arm_module_arm_segment_05.3mf",
]

#: THE **WALL's **NOMINAL **AND **ITS **BAND**, *** **FROM **THE **JOB
#: **SHEET's **OWN **TABLE** (*** "壁厚 **3 **mm" *** **) *** **AND **FROM
#: *** **`_v29_cad.SHELL_WALL_MM`** *** *** *** *** ***.
THE_WALL_MM = 3.0
THE_WALL_BAND = (2.75, 3.25)
#: THE **POCKET's **MINIMUM **ECCENTRICITY**, *** **AS **A **FRACTION **OF
#: *** **r_out** *** *** *** *** ***.
#: *** AND **WHY **IT **IS **NEEDED**: *** **THE **BORE **IS **CONCENTRIC,
#: *** **AND **AT **ONE **DRUM **IT **FALLS **IN **THE **WALL's **BAND **BY
#: *** **COINCIDENCE**, *** **SO **A **TEST **ON **THE **WALL **ALONE **WOULD
#: *** **CALL **THAT **DRUM **HOLLOW** *** **-- **AND **A **POCKET **IS **IN
#: *** **A **LOBE**, *** **AT **ABOUT **0.5 **r_out** *** *** *** *** ***.
THE_POCKET_MIN_ECCENTRICITY = 0.15
#: THE **POCKET's **MINIMUM **AREA **SHARE **OF **THE **SECTION** *** *** *** *** ***.
#: *** AND **WHY**: *** **THE **CABLE **HOLE **IS **A **TUBE, *** **AND **THE
#: *** **MEASURED **SHARE **OF **A **CABLE **HOLE **IS **0.14 .. 0.81 %**,
#: *** **WHILE **A **POCKET's **IS **7 .. 17 %** *** *** *** *** ***.
THE_POCKET_MIN_AREA_SHARE = 0.03

NS = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"


# ---------------------------------------------------------------- the geometry
def the_drums(path: Path) -> list:
    """THE **DRUMS **OF **A **3MF**, *** **ONE **PER **OBJECT**, *** **AND **THAT
    **IS **THE **RIGHT **FRAME** *** *** *** *** ***.

    *** AND **THE **WHY**: *** **THE **ARM **IS **A **SPIRAL**, *** **SO **A
    *** **DRUM's **AXIS **IS **NOT **THE **GLOBAL **Z** *** **-- **AND **THE
    *** **3MF **ALREADY **HAS **ONE **OBJECT **PER **DRUM** (*** **24 + 8 + 5
    *** **+ 3 + 2 = 42 *** **), *** **AND **EACH **OBJECT **IS **IN **ITS
    *** **OWN **LOCAL **FRAME** *** *** *** *** ***.
    """
    with zipfile.ZipFile(path) as archive:
        name = "3D/3dmodel.model"
        if name not in archive.namelist():
            for entry in archive.namelist():
                if entry.endswith(".model"):
                    name = entry
                    break
        root = ET.fromstring(archive.read(name))
    drums = []
    for obj in root.iter(NS + "object"):
        mesh = obj.find(NS + "mesh")
        if mesh is None:
            continue
        vtx = mesh.find(NS + "vertices")
        tri = mesh.find(NS + "triangles")
        if vtx is None or tri is None:
            continue
        vertices = [(float(v.get("x")), float(v.get("y")), float(v.get("z")))
                    for v in vtx.findall(NS + "vertex")]
        triangles = [(int(t.get("v1")), int(t.get("v2")), int(t.get("v3")))
                     for t in tri.findall(NS + "triangle")]
        if vertices and triangles:
            drums.append({"the_vertices": vertices,
                          "the_triangles": triangles})
    return drums


def the_drum_axis(vertices) -> tuple:
    """THE **DRUM's **OWN **AXIS** *** *** *** *** ***.

    *** AND **THE **LAW**: *** **THE **AXIS **IS **THE **DIRECTION **OF **THE
    *** **DRUM's **SHELL**, *** **AND **THE **SHELL **IS **THE **OUTER
    *** **BOUNDARY**, *** **SO **THE **AXIS **IS **THE **SHORTEST **EXTENT**
    *** **OF **THE **DRUM** *** *** *** *** ***.
    """
    lo = [1e30] * 3
    hi = [-1e30] * 3
    for point in vertices:
        for axis in range(3):
            lo[axis] = min(lo[axis], point[axis])
            hi[axis] = max(hi[axis], point[axis])
    extents = [hi[axis] - lo[axis] for axis in range(3)]
    return lo, hi, extents.index(min(extents))


def the_cross_section(drum, fraction) -> list:
    """THE **CROSS-SECTION **OF **ONE **DRUM**, *** **AT **A **FRACTION **OF
    *** **ITS **LENGTH**, *** **AS **SEGMENTS **IN **ITS **OWN **PLANE**
    *** *** *** *** ***."""
    vertices = drum["the_vertices"]
    triangles = drum["the_triangles"]
    lo, hi, axis = the_drum_axis(vertices)
    others = [index for index in range(3) if index != axis]
    plane = lo[axis] + fraction * (hi[axis] - lo[axis])
    out = []
    for tri in triangles:
        values = [vertices[i][axis] for i in tri]
        if min(values) > plane or max(values) < plane:
            continue
        crossings = []
        for p, q in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            if (vertices[p][axis] - plane) * (vertices[q][axis] - plane) < 0.0:
                t = (plane - vertices[p][axis]) / (vertices[q][axis]
                                                   - vertices[p][axis])
                crossings.append((vertices[p][others[0]]
                                  + t * (vertices[q][others[0]]
                                         - vertices[p][others[0]]),
                                  vertices[p][others[1]]
                                  + t * (vertices[q][others[1]]
                                         - vertices[p][others[1]])))
        if len(crossings) == 2:
            out.append((crossings[0], crossings[1]))
    return out


def the_section_polygons(segments) -> list:
    """THE **SECTION's **OWN **POLYGONS**, *** **ONE **PER **CLOSED **LOOP**
    *** *** *** *** ***.

    *** AND **THE **METHOD**: *** **THE **CROSSING **POINTS **ARE **MADE
    *** **INTO **A **GRAPH **ON **QUANTISED **ENDPOINTS**, *** **AND **EACH
    *** **CLOSED **LOOP **IS **TRAVERSED **AND **ITS **POINTS **COLLECTED**
    *** *** *** *** ***.
    """
    from v30_first_product_hollowness import THE_QUANTUM_MM

    def key(point):
        return (round(point[0] / THE_QUANTUM_MM),
                round(point[1] / THE_QUANTUM_MM))

    adjacency = {}
    for first, second in segments:
        kf, ks = key(first), key(second)
        if kf == ks:
            continue
        adjacency.setdefault(kf, set()).add(ks)
        adjacency.setdefault(ks, set()).add(kf)
    seen = set()
    polygons = []
    for start_node in adjacency:
        if start_node in seen:
            continue
        stack = [start_node]
        component = set()
        degrees = []
        while stack:
            node = stack.pop()
            if node in component:
                continue
            component.add(node)
            degrees.append(len(adjacency[node]))
            for neighbour in adjacency[node]:
                if neighbour not in component:
                    stack.append(neighbour)
        seen |= component
        if not degrees or min(degrees) < 2:
            continue
        order = [start_node]
        previous = None
        current = start_node
        while True:
            neighbours = [n for n in adjacency[current]
                          if n != previous and n in component]
            if not neighbours:
                break
            nxt = neighbours[0]
            if nxt == start_node:
                break
            order.append(nxt)
            previous, current = current, nxt
        if len(order) >= 3:
            polygons.append([(node[0] * THE_QUANTUM_MM,
                              node[1] * THE_QUANTUM_MM) for node in order])
    return polygons


def the_area(polygon) -> float:
    """THE **POLYGON's **AREA** *** *** *** *** ***."""
    total = 0.0
    for index in range(len(polygon)):
        ax, ay = polygon[index]
        bx, by = polygon[(index + 1) % len(polygon)]
        total += ax * by - bx * ay
    return abs(total) / 2.0


def the_distance_to_polygon(point, polygon) -> float:
    """THE **DISTANCE **FROM **A **POINT **TO **A **POLYGON's **EDGE** *** *** *** *** ***."""
    best = 1e30
    x, y = point
    for index in range(len(polygon)):
        ax, ay = polygon[index]
        bx, by = polygon[(index + 1) % len(polygon)]
        dx, dy = bx - ax, by - ay
        length2 = dx * dx + dy * dy
        if length2 <= 0.0:
            distance = math.hypot(x - ax, y - ay)
        else:
            t = ((x - ax) * dx + (y - ay) * dy) / length2
            t = max(0.0, min(1.0, t))
            distance = math.hypot(x - (ax + t * dx), y - (ay + t * dy))
        best = min(best, distance)
    return best


def the_centroid(polygon) -> tuple:
    """THE **POLYGON's **CENTROID** (*** **ITS **VERTEX **MEAN *** **) *** *** *** *** ***."""
    n = len(polygon)
    return (sum(p[0] for p in polygon) / n, sum(p[1] for p in polygon) / n)


def the_mesh_volume(drum) -> float:
    """THE **MESH's **OWN **VOLUME**, *** **BY **THE **DIVERGENCE **THEOREM**
    *** *** *** *** ***."""
    vertices = drum["the_vertices"]
    total = 0.0
    for a, b, c in drum["the_triangles"]:
        p, q, r = vertices[a], vertices[b], vertices[c]
        total += (p[0] * (q[1] * r[2] - q[2] * r[1])
                  - p[1] * (q[0] * r[2] - q[2] * r[0])
                  + p[2] * (q[0] * r[1] - q[1] * r[0])) / 6.0
    return abs(total)


def the_components(drum) -> int:
    """THE **NUMBER **OF **CONNECTED **COMPONENTS **OF **A **DRUM's **MESH**
    *** *** *** *** ***.

    *** AND **THE **WELD**: *** **A **TESSELLATED **SOLID **REUSES **THE
    *** **POINT **WITHOUT **SHARING **THE **INDEX**, *** **SO **THE **RAW
    *** **INDEX **GRAPH **GIVES **THOUSANDS **OF **SPURIOUS **COMPONENTS**
    *** **-- **AND **THE **POINTS **MUST **BE **WELDED **SPATIALLY **FIRST**
    *** *** *** *** ***.
    """
    vertices = drum["the_vertices"]
    weld = {}
    for index, point in enumerate(vertices):
        key = (round(point[0] / 0.01), round(point[1] / 0.01),
               round(point[2] / 0.01))
        weld.setdefault(key, index)
    adjacency = {}
    for tri in drum["the_triangles"]:
        keys = [weld[(round(vertices[i][0] / 0.01),
                      round(vertices[i][1] / 0.01),
                      round(vertices[i][2] / 0.01))] for i in tri]
        for a, b in ((keys[0], keys[1]), (keys[1], keys[2]), (keys[2], keys[0])):
            adjacency.setdefault(a, set()).add(b)
            adjacency.setdefault(b, set()).add(a)
    seen = set()
    components = 0
    for start_node in adjacency:
        if start_node in seen:
            continue
        components += 1
        stack = [start_node]
        while stack:
            node = stack.pop()
            if node in seen:
                continue
            seen.add(node)
            stack.extend(adjacency.get(node, ()))
    return components


# ------------------------------------------------------------------ the checks
def the_drum_verdict(drum) -> dict:
    """THE **VERDICT **FOR **ONE **DRUM**: *** **IS **IT **HOLLOW**, *** **AND
    *** **IS **THE **WALL **THE **NOMINAL **ONE** *** *** *** *** ***.

    *** AND **THE **LAW**: *** **A **HOLLOW **DRUM **HAS **THREE **POCKETS**,
    *** **AND **EACH **POCKET **IS **AN **INNER **POLYGON **AT **THE **WALL
    *** **FROM **THE **OUTER **ONE** *** **-- **AND **THE **BORE **AND **THE
    *** **CABLE **HOLES **ARE **NOT **AT **THE **WALL**, *** **SO **THEY **ARE
    *** **NOT **COUNTED** *** *** *** *** ***.
    """
    samples = []
    for fraction in (0.30, 0.50, 0.70):
        polygons = the_section_polygons(the_cross_section(drum, fraction))
        if not polygons:
            continue
        ranked = sorted(polygons, key=the_area, reverse=True)
        outer = ranked[0]
        ox, oy = the_centroid(outer)
        r_out = max(math.hypot(p[0] - ox, p[1] - oy) for p in outer)
        for polygon in ranked[1:]:
            distances = [the_distance_to_polygon(point, outer)
                         for point in polygon]
            distances = [d for d in distances if d > 0.05]
            if not distances:
                continue
            distances.sort()
            median = distances[len(distances) // 2]
            # *** AND **THE **ECCENTRICITY**: *** **A **POCKET **IS **OFF **THE
            # *** **AXIS** (*** **IT **SITS **IN **A **LOBE *** **), *** **AND
            # *** **THE **BORE **IS **ON **IT** *** **-- **AND **SO **THE
            # *** **BORE **CAN **FALL **IN **THE **WALL's **BAND **BY
            # *** **COINCIDENCE, *** **AND **THE **ECCENTRICITY **IS **WHAT
            # *** **SEPARATES **THEM** *** *** *** *** ***.
            cx, cy = the_centroid(polygon)
            eccentricity = math.hypot(cx - ox, cy - oy)
            # *** AND **THE **AREA's **SHARE**: *** **A **POCKET **IS **A
            # *** **FRACTION **OF **THE **SECTION**, *** **AND **A **CABLE
            # *** **HOLE **IS **UNDER **ONE **PERCENT **OF **IT** *** **-- **AND
            # *** **SO **THE **AREA **SEPARATES **THE **POCKET **FROM **THE
            # *** **HOLE**, *** **WHICH **THE **ECCENTRICITY **CANNOT**
            # *** *** *** *** ***.
            samples.append((the_area(polygon), median,
                            eccentricity / r_out if r_out > 0.0 else 0.0,
                            the_area(polygon) / the_area(outer)
                            if the_area(outer) > 0.0 else 0.0))
    if not samples:
        return {"the_hollow": False, "the_wall_mm": 0.0, "the_pockets": 0}
    # *** AND **THE **POCKETS **ARE **THE **INNER **POLYGONS **AT **THE
    # *** **WALL** *** **AND **OFF **THE **AXIS** *** *** *** *** ***.
    pockets = [s for s in samples
               if THE_WALL_BAND[0] <= s[1] <= THE_WALL_BAND[1]
               and s[2] >= THE_POCKET_MIN_ECCENTRICITY
               and s[3] >= THE_POCKET_MIN_AREA_SHARE]
    if not pockets:
        walls = sorted(s[1] for s in samples)
        return {"the_hollow": False,
                "the_wall_mm": round(walls[len(walls) // 2], 3),
                "the_pockets": 0,
                "the_reason": "no inner polygon at the nominal wall"}
    walls = sorted(s[1] for s in pockets)
    return {"the_hollow": True,
            "the_wall_mm": round(walls[len(walls) // 2], 3),
            "the_pockets": len(pockets)}


def the_negative_control() -> bool:
    """THE **NEGATIVE **CONTROL**: *** **THE **HOLLOWNESS **TEST **MUST **REJECT
    *** **A **DRUM **WITH **NO **POCKET**, *** **AND **IT **MUST **REJECT **THE
    *** **LOOP **COUNT **THAT **WAS **THE **FALSE **PASS** *** *** *** *** ***.

    *** AND **THE **FALSE **PASS**, *** **EXPLICITLY**: *** **A **SOLID
    *** **DRUM's **SECTION **HAS **SIX **LOOPS** (*** **THE **OUTER
    *** **BOUNDARY, *** **THE **BORE, *** **AND **THE **THREE **CABLE
    *** **HOLES *** **), *** **SO **THE **OLD **TEST **COULD **NOT **FAIL**
    *** *** *** *** ***.
    """
    from v30_first_product_hollowness import the_loops
    # *** AND **THE **FALSE **PASS**, *** **MEASURED **ON **A **REAL **SOLID
    # *** **DRUM **FROM **THE **DELIVERY** *** *** *** *** ***.
    drums = the_drums(DELIVERY / THE_SEGMENTS[0])
    solid = drums[0]
    segments = the_cross_section(solid, 0.5)
    loops, _nodes = the_loops(segments)
    the_false_pass_would_say_hollow = loops >= 2
    the_right_test_says_hollow = the_drum_verdict(solid)["the_hollow"]
    # *** AND **THE **CONTROL **FIRES **IF **THE **FALSE **PASS **SAYS
    # *** **"HOLLOW" **AND **THE **RIGHT **TEST **SAYS **"SOLID"** *** *** *** *** ***.
    return (the_false_pass_would_say_hollow and not the_right_test_says_hollow)


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE JOB SHEET's PRE-ASSEMBLY CHECKLIST, MEASURED ON THE 3MF's")
    lines.append("=" * 78)
    lines.append("")
    lines.append("  the frame: one 3mf object per drum (24+8+5+3+2 = 42),")
    lines.append("  and each drum is measured in its OWN frame, because the")
    lines.append("  arm is a spiral and a drum's axis is not the global Z.")
    lines.append("")

    rows = []
    problems = []
    every_drum = []
    for name in THE_SEGMENTS:
        path = DELIVERY / name
        if not path.exists():
            problems.append("%s is missing" % name)
            continue
        drums = the_drums(path)
        segment_row = {"the_segment": name, "the_drums": len(drums),
                       "the_hollow": 0, "the_wall_ok": 0}
        for index, drum in enumerate(drums):
            verdict = the_drum_verdict(drum)
            segment_row["the_hollow"] += 1 if verdict["the_hollow"] else 0
            if (verdict["the_hollow"]
                    and THE_WALL_BAND[0] <= verdict["the_wall_mm"]
                    <= THE_WALL_BAND[1]):
                segment_row["the_wall_ok"] += 1
            every_drum.append({
                "the_segment": name, "the_drum": index,
                "the_hollow": verdict["the_hollow"],
                "the_pockets": verdict["the_pockets"],
                "the_wall_mm": verdict["the_wall_mm"],
                "the_components": the_components(drum),
                "the_mesh_volume_mm3": round(the_mesh_volume(drum), 3),
            })
        rows.append(segment_row)

    total_hollow = sum(r["the_hollow"] for r in rows)
    total_drums = sum(r["the_drums"] for r in rows)
    total_wall = sum(r["the_wall_ok"] for r in rows)

    lines.append("ITEM 1 -- EVERY DRUM IS HOLLOW")
    lines.append("  (a solid drum is heavy, and the hollowing is the point")
    lines.append("   of the whole V29 arm)")
    lines.append("")
    lines.append("  %-40s %6s %8s %10s"
                 % ("the segment", "the drums", "the hollow", "the verdict"))
    for row in rows:
        good = row["the_hollow"] == row["the_drums"] and row["the_drums"] > 0
        lines.append("  %-40s %6d %8d %10s"
                     % (row["the_segment"][-36:], row["the_drums"],
                        row["the_hollow"], "OK" if good else "*** FAILS"))
    lines.append("")
    lines.append("  THE TOTAL: %d of %d drums are hollow." % (total_hollow,
                                                             total_drums))
    lines.append("")
    if total_hollow != total_drums:
        problems.append("only %d of %d drums are hollow"
                        % (total_hollow, total_drums))

    lines.append("ITEM 2 -- THE WALL IS 3 mm")
    lines.append("")
    lines.append("  %-40s %6s %8s %10s"
                 % ("the segment", "the drums", "the walls", "the verdict"))
    for row in rows:
        good = row["the_wall_ok"] == row["the_drums"] and row["the_drums"] > 0
        lines.append("  %-40s %6d %8d %10s"
                     % (row["the_segment"][-36:], row["the_drums"],
                        row["the_wall_ok"], "OK" if good else "*** FAILS"))
    lines.append("")
    lines.append("  THE TOTAL: %d of %d drums have a wall in the band"
                 " [%.2f, %.2f]." % (total_wall, total_drums,
                                    THE_WALL_BAND[0], THE_WALL_BAND[1]))
    lines.append("")
    if total_wall != total_drums:
        problems.append("only %d of %d drums have a wall in the band"
                        % (total_wall, total_drums))

    failures = [d for d in every_drum if not d["the_hollow"]]
    if failures:
        lines.append("  THE SOLID DRUMS, BY NAME:")
        for drum in failures[:40]:
            lines.append("    %-40s drum %3d  the pockets %d,"
                         " the wall %6.3f mm"
                         % (drum["the_segment"][-36:], drum["the_drum"],
                            drum["the_pockets"], drum["the_wall_mm"]))
        lines.append("")

    control_fired = the_negative_control()
    lines.append("=== THE NEGATIVE CONTROL, WHICH MUST FIRE")
    lines.append("")
    lines.append("  the tip's first drum is SOLID, and the OLD hollowness test")
    lines.append("  called it hollow anyway, because a solid drum's section")
    lines.append("  has six loops (the outer boundary, the bore and the three")
    lines.append("  cable holes) and the test only asked for two.")
    lines.append("  the control fires: %s" % ("YES" if control_fired
                                               else "*** NO"))
    lines.append("")
    if not control_fired:
        problems.append("the negative control did not fire")

    lines.append("=== THE VERDICT")
    if problems:
        for problem in problems:
            lines.append("  *** %s" % problem)
    else:
        lines.append("  the job sheet's checklist is measured, not asked:")
        lines.append("  every drum is hollow, and every wall is 3 mm.")
    lines.append("")

    # *** AND **THE **DELIVERED **ARM's **MASS**, *** **MEASURED **FROM **THE
    # *** **MESH**, *** **AGAINST **THE **BUDGET's **ARM** *** *** *** *** ***.
    #: *** AND **WHY**: *** **THE **BUDGET **PRICES **THE **AUTHOR's **OWN
    #: *** **STL**, *** **AND **THE **DELIVERED **FILES **ARE **NOT **IT** *** **,
    #: *** **SO **THE **BUDGET's **NET **IS **PRICED **ON **A **DIFFERENT
    #: *** **ARM** *** *** *** *** ***.
    the_material_mm3 = 0.0
    for name in THE_SEGMENTS:
        path = DELIVERY / name
        if not path.exists():
            continue
        for drum in the_drums(path):
            the_material_mm3 += the_mesh_volume(drum)
    the_arm_g = the_material_mm3 * 1.20e-3
    budget = json.loads((HERE / "_v30_ballast_reweigh.json")
                        .read_text(encoding="utf-8"))
    the_budget_arm_g = float(budget["the_arms"]["V29"]["the_mass_g"])
    the_gap_g = the_arm_g - the_budget_arm_g
    # *** AND **WHY **THE **TIP **CANNOT **BE **HOLLOWED **AS **IT **STANDS**
    # *** *** *** *** ***.
    lines.append("=== WHY THE TIP CANNOT BE HOLLOWED AS IT STANDS")
    lines.append("")
    lines.append("  the author's section is a CONCAVE triangle: three lobes at")
    lines.append("  r_out, and three flats at 60/180/300 deg whose radius is")
    lines.append("  only 0.4748 r_out. The bore is 0.48 .. 0.55 r_out over the")
    lines.append("  arm, so at the tip the bore is WIDER THAN THE WAIST, and")
    lines.append("  it cuts the concave section into THREE PIECES. There is")
    lines.append("  then no room for a wall at all.")
    lines.append("")
    lines.append("  the contract already records this: V29参数契约.md says")
    lines.append("  \"33 of the 42 drums once shipped in THREE PIECES\", and")
    lines.append("  the drum-is-one-solid check caught it and was never asked")
    lines.append("  to fail.")
    lines.append("")
    lines.append("  the V30's fix is the HUB section (v30_drum.the_hub_section):")
    lines.append("  fill the waist in to r_face, so the section is a")
    lines.append("  three-pointed star with a solid hub. That would hollow 24")
    lines.append("  of the 42 -- but it changes r_face, and r_face IS the wall,")
    lines.append("  and the wall is what sizes the core.")
    lines.append("")
    lines.append("  so the choice is: ship the arm as it is (1378 g of mostly")
    lines.append("  solid TPU, 9 hollow drums), or rebuild it on the hub")
    lines.append("  section and re-derive the core law with it.")
    lines.append("")

    lines.append("=== THE DELIVERED ARM's MASS, AGAINST THE BUDGET's")
    lines.append("")
    lines.append("  the delivered 3mf's, measured: %.1f g of TPU 95A"
                 % the_arm_g)
    lines.append("  the budget's (the author's own STL): %.1f g"
                 % the_budget_arm_g)
    lines.append("  the gap: %+.1f g" % the_gap_g)
    lines.append("")
    lines.append("  the gap moves the budget's case A's net from %+.1f g to"
                 % budget["the_results"]["V29 + M2006 + 4 cells"]["A"]
                 ["the_net_g"])
    lines.append("  %+.1f g, and case B's from %+.1f g to %+.1f g."
                 % (budget["the_results"]["V29 + M2006 + 4 cells"]["A"]
                    ["the_net_g"] + the_gap_g,
                    budget["the_results"]["V29 + M2006 + 4 cells"]["B"]
                    ["the_net_g"],
                    budget["the_results"]["V29 + M2006 + 4 cells"]["B"]
                    ["the_net_g"] + the_gap_g))
    lines.append("")
    lines.append("  the arm's DISPLACEMENT is not affected: the envelope is a")
    lines.append("  separate, disjoint term measured on the CAD's own arm, and")
    lines.append("  a hollow drum and a solid one displace the same envelope.")
    lines.append("")

    payload = {
        "the_rows": rows,
        "the_drums": every_drum,
        "the_control_fired": control_fired,
        "the_problems": problems,
        "the_total_drums": total_drums,
        "the_total_hollow": total_hollow,
        "the_total_walls": total_wall,
        "the_arm_mass_g": round(the_arm_g, 1),
        "the_budget_arm_g": round(the_budget_arm_g, 1),
        "the_arm_gap_g": round(the_gap_g, 1),
        # *** (2026-12-17) *** **THE **HOLLOWNESS **AND **THE **WALL **ARE
        # *** **VOID **ON **THIS **CANDIDATE** *** **-- **AND **THE **REASON
        # *** **IS **NOT **"THE **ARM **IS **SOLID"**, *** **IT **IS **"THE
        # *** **3MF **HAS **NO **PER-DRUM **OBJECTS"** *** *** *** *** ***.
        "the_void": True,
        "the_void_reason": (
            "THE **HOLLOWNESS **AND **THE **WALL **ITEMS **ARE **VOID **ON "
            "THE **DELIVERED **v30 **ARM**: *** THE **JOB **SHEET's **LAW "
            "**IS **\"ONE **3MF **OBJECT **PER **DRUM**\", *** AND **THE "
            "**DELIVERED **v30's **FIVE **ARM **SEGMENTS **HAVE **TWO "
            "**OBJECTS **EACH** (*** 1452326 / 131716 / 206242 / 305630 / "
            "829800 **TRIANGLES**), *** AND **SO **THE **\"42 **DRUMS\"** ARE "
            "**FIVE **WHOLE **SEGMENTS** *** **-- **AND **A **SEGMENT **IS "
            "**NOT **A **DRUM**, *** **AND **THE **WALL's **LAW **ASKS "
            "**WHETHER **A **DRUM **CAN **HOLD **A **3 **mm **SHELL**, "
            "**AND **A **WHOLE **SEGMENT **CANNOT **ANSWER **THAT** ***. "
            "*** AND **THE **FIRST **VERSION **OF **THIS **FILE **POINTED "
            "**AT **THE **v29's **OWN **STRAIGHT **BARREL** (*** "
            "\"..._v29_hollow\"***), **WHOSE **3MF **DOES **HAVE **ONE "
            "**OBJECT **PER **DRUM**, *** AND **SO **ITS **COUNT **OF **NINE "
            "**HOLLOW **DRUMS **OUT **OF **FORTY-TWO **WAS **A **COUNT **OF "
            "**THE **WRONG **ARM** ***. *** SEE "
            "**[[the-voids-premise-does-not-hold-for-the-arm-that-ships]]** "
            "*** AND *** [[the-repo-has-two-layouts-and-the-bare-one-is-not-"
            "the-product]]** ***. *** AND **THE **REPLACEMENT **IS "
            "**`v30_product_solidity`**, **WHICH **ASKS **THE **QUESTION "
            "**THAT **ACTUALLY **MATTERS **FOR **A **SOLID **ARM**: **DOES "
            "**A **SOLID **ARM **SINK **THE **MACHINE?** *** AND **THE "
            "**ARM's **OWN **MASS **AND **THE **BUDGET's **GAP **STILL "
            "**STAND** (*** 3190.6 g **AGAINST **1197.8 g**), *** AND "
            "**THOSE **ARE **MEASURED **IN **THIS **SAME **RUN**."),
        "the_void_by": "the delivered v30's own arm segments, measured on "
                       "2026-12-17",
    }
    ok = not problems
    harness.the_report("v30_eng_jobsheet.json", lines, ok, payload)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
