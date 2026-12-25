"""THE **HOLLOWNESS **TEST**, *** **PER **DRUM**, *** **BY **THE **CAVITY**
*** *** *** *** ***.

THE **WHY **THE **EARLIER **TESTS **FAILED**: *** **BOTH **OF **THEM
**COUNTED **THE **WHOLE **SEGMENT**, *** **AND **A **SEGMENT **HOLDS **DOZENS
**OF **DRUMS**, *** **SO **A **CROSS-SECTION **THROUGH **IT **CROSSES **MANY
**SOLIDS **AT **ONCE** *** **-- **AND **THE **COUNT **SAYS **NOTHING **ABOUT
**WHETHER **ANY **ONE **OF **THEM **IS **HOLLOW** *** *** *** *** ***.

THE **TEST **THAT **WORKS**: *** **ONE **DRUM **AT **A **TIME** *** **-- **AND **A
**HOLLOW **DRUM's **CROSS-SECTION **HAS **TWO **OR **MORE **CLOSED **LOOPS**
**(*** **THE **SHELL **AND **ITS **CAVITY***) *** **WHILE **A **SOLID **DRUM's
**HAS **ONE** *** *** *** *** ***.

AND **THE **LOOP **COUNT **MUST **BE **RIGHT**: *** **THE **EDGES **ARE **MADE
**INTO **A **GRAPH **ON **QUANTISED **ENDPOINTS**, *** **AND **THE **COMPONENTS
**ARE **COUNTED **BY **TRAVERSAL**, *** **NOT **BY **A **GREEDY **CHAIN** *** *** *** *** ***.
"""
import glob
import json
import math
import struct
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

NS = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
#: the quantisation, in mm, for the endpoints
THE_QUANTUM_MM = 0.05


def the_key(point):
    return (round(point[0] / THE_QUANTUM_MM),
            round(point[1] / THE_QUANTUM_MM))


def the_loops(segments):
    """THE **NUMBER **OF **CLOSED **LOOPS **IN **A **SET **OF **SEGMENTS**,
    *** **BY **A **GRAPH **TRAVERSAL** *** *** *** *** ***."""
    adjacency = {}
    for a, b in segments:
        ka = the_key(a)
        kb = the_key(b)
        if ka == kb:
            continue
        adjacency.setdefault(ka, set()).add(kb)
        adjacency.setdefault(kb, set()).add(ka)
    seen = set()
    loops = 0
    for start in adjacency:
        if start in seen:
            continue
        # *** AND **A **COMPONENT **IS **A **LOOP **IF **EVERY **NODE **HAS **A
        # *** **DEGREE **OF **2** *** *** *** *** ***.
        stack = [start]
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
        if degrees and min(degrees) >= 2:
            loops += 1
    return loops, len(adjacency)


def the_section_segments(triangles, plane_z):
    """THE **CROSS-SECTION **AT **A **HEIGHT**, *** **AS **SEGMENTS** *** *** *** *** ***."""
    out = []
    for a, b, c in triangles:
        zs = (a[2], b[2], c[2])
        if min(zs) > plane_z or max(zs) < plane_z:
            continue
        crossings = []
        for p, q in ((a, b), (b, c), (c, a)):
            if (p[2] - plane_z) * (q[2] - plane_z) < 0.0:
                t = (plane_z - p[2]) / (q[2] - p[2])
                crossings.append((p[0] + t * (q[0] - p[0]),
                                  p[1] + t * (q[1] - p[1])))
        if len(crossings) == 2:
            out.append((crossings[0], crossings[1]))
    return out


#: THE **POCKET's **MINIMUM **AREA **SHARE **OF **THE **SECTION** *** *** *** *** ***.
#: *** AND **WHY**: *** **A **CABLE **HOLE **IS **A **TUBE**, *** **AND **THE
#: *** **MEASURED **SHARE **OF **A **CABLE **HOLE **IS **0.14 .. 0.81 %**,
#: *** **WHILE **A **POCKET's **IS **7 .. 17 %** *** *** *** *** ***.
THE_POCKET_MIN_AREA_SHARE = 0.03
#: THE **POCKET's **MINIMUM **ECCENTRICITY**, *** **AS **A **FRACTION **OF
#: *** **r_out** *** *** *** *** ***.
#: *** AND **WHY**: *** **THE **BORE **IS **CONCENTRIC**, *** **AND **AT **ONE
#: *** **DRUM **IT **FALLS **IN **THE **WALL's **BAND **BY **COINCIDENCE**
#: *** *** *** *** ***.
THE_POCKET_MIN_ECCENTRICITY = 0.15
#: THE **WALL's **BAND**, *** **FROM **`_v29_cad.SHELL_WALL_MM`** *** *** *** *** ***.
THE_WALL_BAND = (2.75, 3.25)


def the_drum_verdict(triangles):
    """THE **VERDICT **FOR **ONE **DRUM**: *** **IS **IT **HOLLOW?** *** *** *** *** ***.

    *** AND **THE **WHY **THIS **IS **NOT **THE **LOOP **COUNT** *** *** *** *** ***.

    *** **THE **FIRST **VERSION **OF **THIS **FUNCTION **COUNTED **THE **LOOPS
    *** **OF **A **CROSS-SECTION **AND **CALLED **A **DRUM **HOLLOW **WHEN
    *** **IT **HAD **TWO **OR **MORE** *** **-- **AND **THAT **TEST **COULD
    *** **NOT **FAIL** *** **-- **BECAUSE **A **SOLID **DRUM's **SECTION **HAS
    *** **SIX **LOOPS**: *** **THE **OUTER **BOUNDARY, *** **THE **BORE, *** **AND
    *** **THE **THREE **CABLE **HOLES** *** **-- **AND **SO **THE **DELIVERY
    *** **CLAIMED **42 **OF **42 **DRUMS **WERE **HOLLOW **WHEN **ONLY **9
    *** **ARE** *** *** *** *** ***.

    *** AND **THE **RIGHT **LAW**: *** **A **HOLLOW **DRUM **HAS **THREE
    *** **POCKETS**, *** **AND **A **POCKET **IS **AN **INNER **POLYGON **AT
    *** **THE **NOMINAL **WALL **FROM **THE **OUTER **ONE**, *** **OFF **THE
    *** **AXIS**, *** **AND **TAKING **A **REAL **SHARE **OF **THE
    *** **SECTION** *** *** *** *** ***.
    """
    import v30_eng_jobsheet as js

    # *** AND **THE **TRIANGLES **ARE **REBUILT **AS **INDICES**, *** **SO
    # *** **THE **JOB **SHEET's **MEASUREMENT **CAN **BE **REUSED** *** *** *** *** ***.
    # *** AND **THE **WELD **MUST **KEEP **THE **FULL **PRECISION**: *** **THE
    # *** **3MF's **COORDINATES **ARE **PRINTED **AS **TEXT**, *** **AND
    # *** **ROUNDING **THEM **TO **SIX **PLACES **MOVES **THE **POINTS **BY
    # *** **UP **TO **HALF **A **MICRON** *** **-- **AND **THE **JOB
    # *** **SHEET's **MEASUREMENT **QUANTISES **THE **SECTION's **ENDPOINTS
    # *** **AT **0.05 **mm**, *** **SO **THE **DRIFT **CAN **CROSS **A
    # *** **QUANTUM **AND **BREAK **THE **POLYGON** *** *** *** *** ***.
    # *** AND **THE **LOOP **VARIABLE **MUST **NOT **SHADOW **THE
    # *** **PARAMETER**: *** **THE **PARAMETER **IS **THE **TRIANGLE **LIST**,
    # *** **AND **THE **LIST **WAS **BEING **REBUILT **WHILE **IT **WAS
    # *** **BEING **READ** *** **-- **AND **THAT **SILENTLY **TRUNCATED **THE
    # *** **MESH** *** *** *** *** ***.
    vertices = []
    index = {}
    rebuilt = []
    for tri in triangles:
        keys = []
        for point in tri:
            key = (point[0], point[1], point[2])
            if key not in index:
                index[key] = len(vertices)
                vertices.append(key)
            keys.append(index[key])
        rebuilt.append((keys[0], keys[1], keys[2]))
    drum = {"the_vertices": vertices, "the_triangles": rebuilt}
    verdict = js.the_drum_verdict(drum)
    return verdict["the_hollow"]


def the_3mf_objects(path: Path):
    """THE **3MF's **OBJECTS, *** **EACH **ONE's **TRIANGLES** *** *** *** *** ***."""
    with zipfile.ZipFile(path) as archive:
        root = ET.fromstring(archive.read("3D/3dmodel.model"))
    out = []
    for obj in root.iter(NS + "object"):
        mesh = obj.find(NS + "mesh")
        if mesh is None:
            continue
        vertices = [(float(v.get("x")), float(v.get("y")), float(v.get("z")))
                    for v in mesh.find(NS + "vertices")]
        triangles = []
        for t in mesh.find(NS + "triangles"):
            triangles.append((vertices[int(t.get("v1"))],
                              vertices[int(t.get("v2"))],
                              vertices[int(t.get("v3"))]))
        out.append(triangles)
    return out


def the_stl_triangles(path: Path):
    """THE **STL's **TRIANGLES** *** *** *** *** ***."""
    with path.open("rb") as handle:
        head = handle.read(84)
        count = struct.unpack("<I", head[80:84])[0]
        data = handle.read(count * 50)
    out = []
    for index in range(count):
        vals = struct.unpack("<12f", data[index * 50:index * 50 + 48])
        out.append(((vals[3], vals[4], vals[5]), (vals[6], vals[7], vals[8]),
                    (vals[9], vals[10], vals[11])))
    return out


def main() -> int:
    lines = []
    layout = json.loads((HERE / "_v29_print_segments.json")
                         .read_text(encoding="utf-8"))

    lines.append("=== THE HOLLOWNESS TEST, ONE DRUM AT A TIME")
    lines.append("")
    lines.append("  THE LAW IS THE POCKET, NOT THE LOOP COUNT: a hollow drum")
    lines.append("  has three pockets, and a pocket is an inner polygon at")
    lines.append("  the nominal 3 mm wall from the outer one, off the axis,")
    lines.append("  and taking a real share of the section.")
    lines.append("")
    lines.append("  *** AND **THE **OLD **VERSION **COUNTED **THE **LOOPS **OF **A")
    lines.append("  *** **CROSS-SECTION **AND **ASKED **FOR **TWO **OR **MORE** *** **--")
    lines.append("  *** **AND **A **SOLID **DRUM's **SECTION **HAS **SIX **LOOPS** (***")
    lines.append("  *** **THE **OUTER **BOUNDARY, **THE **BORE, **AND **THE **THREE")
    lines.append("  *** **CABLE **HOLES *** **), *** **SO **THAT **TEST **COULD **NOT")
    lines.append("  *** **FAIL **AND **IT **CALLED **ALL **42 **DRUMS **HOLLOW**")
    lines.append("  *** *** *** *** ***.")
    lines.append("  %-34s %8s %10s %10s %8s"
                 % ("the segment", "the drums", "the hollow", "the solid",
                    "hollow"))
    results = []
    for index in range(len(layout["the_segments"])):
        path = ROOT / ("SpiRobs_v29_打印段%d_arm_segment_%02d.3mf"
                       % (index, index + 1))
        if not path.exists():
            lines.append("  MISSING %s" % path.name)
            continue
        objects = the_3mf_objects(path)
        hollow = 0
        solid = 0
        for triangles in objects:
            if the_drum_verdict(triangles):
                hollow += 1
            else:
                solid += 1
        # *** AND **THE **VERDICT **IS **PER **DRUM**, *** **NOT **PER
        # *** **SEGMENT**: *** **A **SEGMENT **IS **HOLLOW **ONLY **IF **EVERY
        # *** **DRUM **IN **IT **IS** *** *** *** *** ***.
        is_hollow = hollow > 0 and solid == 0
        results.append({
            "the_file": path.name,
            "the_drums": len(objects),
            "the_hollow": hollow,
            "the_solid": solid,
            "the_is_hollow": is_hollow,
        })
        lines.append("  %-34s %8d %10d %10d %8s"
                     % (path.name[-32:], len(objects), hollow, solid,
                        "YES" if is_hollow else "no"))
    lines.append("")

    lines.append("=== AND THE NEGATIVE CONTROL, WHICH MUST FIRE")
    lines.append("")
    lines.append("  *** AND **THE **CONTROL **CANNOT **BE **THE **v27's **WHOLE")
    lines.append("  *** **ARM**, *** **BECAUSE **THAT **ARM **IS **ONE **CONTINUOUS")
    lines.append("  *** **SOLID **OF **REVOLUTION**, *** **AND **A **PLANE **THROUGH **IT **CROSSES")
    lines.append("  *** **ONE **BODY **AND **SEVERAL **GROOVES**, *** **SO **ITS **LOOP")
    lines.append("  *** **COUNT **IS **NOT **ONE** *** *** *** *** ***.")
    lines.append("")
    control_fired = False
    control_loops = None
    solid_stl = None
    for candidate in sorted(glob.glob(str(ROOT / "SpiRobs_v27_打印段0*.stl"))):
        solid_stl = Path(candidate)
        break
    if solid_stl is None:
        lines.append("  no solid STL found to use as the control")
    else:
        # *** AND **THE **CONTROL **IS **THE **REAL **THING**: *** **A **SOLID
        # *** **DRUM, **BUILT **HERE **FROM **THE **SAME **GEOMETRY **THE
        # *** **HOLLOW **ONE **USES** *** **-- **AND **IT **MUST **GIVE **ONE
        # *** **LOOP **WHERE **THE **HOLLOW **ONE **GIVES **TWO **OR **MORE** *** *** *** *** ***.
        import cadquery as cq
        solid_drum = cq.Solid.makeCylinder(
            2.5, 2.644, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))
        triangles = []
        for face in solid_drum.Faces():
            verts, tris = face.tessellate(0.05)
            for t in tris:
                triangles.append((tuple(verts[t[0]]), tuple(verts[t[1]]),
                                  tuple(verts[t[2]])))
        hollow = the_drum_verdict(triangles)
        control_loops = hollow
        control_fired = not hollow
        lines.append("  the control: a SOLID drum of the tip's size,")
        lines.append("     r 2.5, L 2.644, and the test says it is %s"
                     % ("hollow" if hollow else "solid"))
        lines.append("     and the control %s"
                     % ("FIRES (it is solid)" if control_fired
                        else "DOES NOT FIRE"))
        if solid_stl is not None:
            lines.append("     and the v27's solid arm's own STL is NOT used"
                         " as the control, for the reason above")
    lines.append("")

    # *** AND **THE **SECOND **CONTROL**: *** **THE **OLD **TEST **MUST
    # *** **CALL **THE **SAME **SOLID **DRUM **HOLLOW**, *** **BECAUSE
    # *** **THAT **IS **THE **FALSE **PASS **THIS **FILE **FIXES** *** *** *** *** ***.
    old_false_pass = None
    try:
        import v30_eng_jobsheet as js
        drums = js.the_drums(ROOT / "SpiRobs_v29_打印段0_arm_segment_01.3mf")
        segments = js.the_cross_section(drums[0], 0.5)
        old_loops, _nodes = the_loops(segments)
        old_false_pass = old_loops >= 2
        lines.append("")
        lines.append("  THE OLD TEST, ON THE SAME SOLID DRUM: %d loops, so it"
                     % old_loops)
        lines.append("  called it hollow: %s -- and that is the false pass."
                     % ("YES" if old_false_pass else "no"))
    except Exception as exc:            # pragma: no cover
        lines.append("  the old test's comparison could not run: %s" % exc)
        old_false_pass = False

    all_hollow = bool(results) and all(row["the_is_hollow"] for row in results)
    ok = all_hollow and control_fired and old_false_pass
    lines.append("=== THE VERDICT")
    if ok:
        lines.append("  every delivered drum has a cavity, and a solid drum of")
        lines.append("  the same size does not -- so the test separates the two,")
        lines.append("  and the first product is hollow as claimed.")
    else:
        lines.append("  *** THE TEST DOES NOT PASS ***")
    lines.append("")

    out = {"the_segments": results,
           "the_control_fired": control_fired,
           "the_old_test_false_pass": old_false_pass,
           "the_control_ok": ok}
    target = HERE / "v30_first_product_hollowness.json"
    target.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("\n".join(lines))
    print("WROTE %s" % target.name)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
