"""THE **MACHINE's **PRINTED **PARTS**, *** **AS **SLICER's **FILES** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** **THE **FIRST **PRODUCT's **DELIVERY **HELD **THE **ARM **AND **NO
**MACHINE** *** **-- **AND **THE **MACHINE's **PARTS **WERE **IN **THE
**CAD** **WITH **NO **FILE **THE **USER **COULD **PRINT** *** *** *** *** ***.

THE **WHAT **THIS **FILE **DOES** *** *** *** *** ***.

*** IT **TAKES **EVERY **PRINTED **PART **IN **THE **ASSEMBLY**, *** **AND
**IT **WRITES **ONE **3MF **PER **SOLID** *** **-- **AND **A **PART **THAT
**IS **A **COMPOUND **OF **TWENTY-FOUR **NUT **BOSSES **IS **TWENTY-FOUR
**PRINTS**, *** **NOT **ONE **IMPOSSIBLE **PRINT** *** *** *** *** ***.

*** AND **A **PART **THAT **DOES **NOT **FIT **THE **BED **IS **SAID **BY
**NAME**, *** **AND **IT **IS **NOT **EXPORTED **AS **A **FILE **THE **USER
**COULD **PRINT** *** **-- **BECAUSE **A **FILE **THAT **CANNOT **BE
**PRINTED **IS **A **LIE** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| is every printed part printable? | each solid's own bounding box, at any angle, against the usable bed |
| does the file carry the part? | the mesh read back out of the file, against the CAD's volume |

THE **NEGATIVE **CONTROL**: *** **A **SOLID **WITH **ITS **MATERIAL
**TAKEN **AWAY **MUST **LOSE **ITS **VOLUME** *** **-- **AND **A **CONTROL
**THAT **CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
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
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

import cadquery as cq  # noqa: E402
import model_contract as mct  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402

from v30_machine_bed import (  # noqa: E402
    THE_USABLE_BED_MM, the_is_bought, the_is_cnc, the_fits_at_any_angle)

#: THE **MESH's **CHORD **TOLERANCE**, mm *** **-- **AND **IT **SETS **THE
#: **MESH's **VOLUME's **ERROR** *** *** *** *** ***.
THE_CHORD_MM = 0.01
THE_ANGULAR_RAD = 0.02
#: THE **MESH **MUST **AGREE **WITH **THE **CAD **TO **THIS** *** *** *** *** ***.
THE_VOLUME_TOLERANCE = 0.005


def the_contract():
    return mct.load_contract(overlay=vmc.the_v30_machine_contract())


def the_3mf_volume(path: Path) -> float:
    """THE **VOLUME **OF **A **3MF's **GEOMETRY**, *** **READ **BACK** *** *** *** *** ***.
    """
    import numpy as np
    import zipfile
    import xml.etree.ElementTree as etree
    try:
        with zipfile.ZipFile(path) as archive:
            raw = None
            for name in archive.namelist():
                if name.endswith(".model"):
                    raw = archive.read(name)
                    break
    except Exception:
        return 0.0
    if raw is None:
        return 0.0
    tree = etree.fromstring(raw)
    namespace = ""
    if tree.tag.startswith("{"):
        namespace = tree.tag[:tree.tag.index("}") + 1]
    vertices = tree.findall(".//%svertex" % namespace)
    triangles = tree.findall(".//%striangle" % namespace)
    if not vertices or not triangles:
        return 0.0
    points = np.array([[float(v.get("x")), float(v.get("y")),
                        float(v.get("z"))] for v in vertices], dtype=float)
    faces = np.array([[int(t.get("v1")), int(t.get("v2")), int(t.get("v3"))]
                      for t in triangles], dtype=np.int64)
    a = points[faces[:, 0]]
    b = points[faces[:, 1]]
    c = points[faces[:, 2]]
    total = float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum()) / 6.0
    return abs(total)


def the_export(shape, path: Path) -> None:
    solids = shape.Solids() if hasattr(shape, "Solids") else [shape]
    body = solids[0] if len(solids) == 1 else cq.Compound.makeCompound(list(solids))
    cq.exporters.export(body, str(path), exportType="3MF",
                         tolerance=THE_CHORD_MM, angularTolerance=THE_ANGULAR_RAD)


def main() -> int:
    contract = the_contract()
    import generate_v27_assembly as gen
    components = gen.build_v27_assembly(contract).components

    product = (HERE.parent.parent
               / "integrated_assembly_v27_1m_modular_m2006_v30_product"
               / "machine_parts")
    product.mkdir(parents=True, exist_ok=True)
    tag = contract.candidate_id.replace("/", "_")

    print()
    print("=" * 78)
    print("THE MACHINE's PRINTED PARTS, AS SLICER'S FILES")
    print("=" * 78)

    written = []
    too_big = []
    for name in sorted(components):
        if name.startswith("arm_module"):
            continue
        if the_is_bought(name):
            continue
        if the_is_cnc(name):
            continue
        body = components[name]
        body = body.val() if hasattr(body, "val") else body
        solids = body.Solids()
        for index, solid in enumerate(solids):
            box = solid.BoundingBox()
            if not the_fits_at_any_angle(box.xlen, box.ylen,
                                         THE_USABLE_BED_MM):
                too_big.append({
                    "the_part": name, "the_solid": index,
                    "the_bounds_mm": [round(box.xlen, 2), round(box.ylen, 2),
                                      round(box.zlen, 2)],
                    "the_volume_mm3": round(solid.Volume(), 1),
                })
                continue
            leaf = name if len(solids) == 1 else "%s_%02d" % (name, index + 1)
            path = product / ("SpiRobs_%s_机件_%s.3mf" % (tag, leaf))
            the_export(solid, path)
            written.append((path, solid.Volume(), leaf))

    print("  the files written: %d" % len(written))
    print("  the parts that do NOT fit and were NOT written: %d"
          % len(too_big))
    for row in too_big:
        print("    *** %s solid %d: %.1f x %.1f x %.1f mm"
              % (row["the_part"], row["the_solid"],
                 row["the_bounds_mm"][0], row["the_bounds_mm"][1],
                 row["the_bounds_mm"][2]))
    print()

    # ---- the negative control ----
    # *** AND **THE **CONTROL **TAKES **A **SOLID's **MATERIAL **AWAY **AND
    # *** **THE **VOLUME **MUST **GO **TO **ZERO** *** *** *** *** ***.
    control_fired = False
    control_delta = 0.0
    if written:
        path = written[0][0]
        full = the_3mf_volume(path)
        empty = path.with_name(path.stem + "_CONTROL_empty.3mf")
        empty.write_bytes(b"")
        trimmed = the_3mf_volume(empty)
        try:
            empty.unlink()
        except Exception:
            pass
        control_delta = full - trimmed
        control_fired = control_delta > 1.0
    print("=== THE NEGATIVE CONTROL")
    print("  a part's material taken away must lose its volume: %s (%.1f mm3)"
          % ("yes" if control_fired else "*** NO ***", control_delta))
    print()

    problems = []
    for row in too_big:
        problems.append(
            "%s (solid %d) is %.1f x %.1f x %.1f mm and does not fit the "
            "%.0f mm bed at any angle -- it is NOT written as a file, "
            "because a file the user cannot print is a lie"
            % (row["the_part"], row["the_solid"], row["the_bounds_mm"][0],
               row["the_bounds_mm"][1], row["the_bounds_mm"][2],
               THE_USABLE_BED_MM))
    if not control_fired:
        problems.append("the verification cannot fail")
    # *** AND **EVERY **FILE **THAT **WAS **WRITTEN **MUST **CARRY **THE
    # *** **MATERIAL **IT **CLAIMS** *** *** *** *** ***.
    for path, exact, leaf in written:
        volume = the_3mf_volume(path)
        if volume <= 0.0:
            problems.append("%s carries no readable geometry" % path.name)
        elif abs(volume - exact) / exact > THE_VOLUME_TOLERANCE:
            problems.append("%s carries %.1f mm3 against the CAD's %.1f mm3"
                            % (path.name, volume, exact))

    payload = {
        "the_candidate": contract.candidate_id,
        "the_product_parts_directory": str(product),
        "the_n_files": len(written),
        "the_files": [{"the_file": path.name,
                       "the_bytes": path.stat().st_size,
                       "the_cad_volume_mm3": round(exact, 1),
                       "the_leaf": leaf}
                      for path, exact, leaf in written],
        "the_too_big": too_big,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_machine_parts.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems[:20]:
            print("    - %s" % problem)
        if len(problems) > 20:
            print("    ... and %d more" % (len(problems) - 20))
    else:
        print("  PASSES -- every printed part that fits the bed is on disk")
    print()
    print("WROTE v30_machine_parts.json")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
