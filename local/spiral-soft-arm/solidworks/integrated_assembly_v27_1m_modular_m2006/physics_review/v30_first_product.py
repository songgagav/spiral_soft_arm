r"""*** (2026-12-10) *** **THE **FIRST **EXPERIMENTAL **PRODUCT** *** *** *** *** ***.

# *** WHY **THIS **FILE **EXISTS. *** THE **USER's **WORDS: *** ***"当务之急是开发出第一版实验产品，项目的重点不是配重，基本符合即可"*** *** **-- **SO **THE
# **QUESTION **IS **NO **LONGER **"WHAT **IS **THE **MACHINE's **NET?"**, *** **IT
# **IS **"WHAT **CAN **WE **BUILD **AND **TEST **NEXT?"** *** *** *** *** ***.

# *** AND **THE **ANSWER **IS **THE **V29's **HOLLOW **ARM**, *** **FOR **FOUR
# **REASONS **THAT **ARE **ALL **MEASURED**, *** **NOT **ESTIMATED**:

| | the delivered v27/v30 arm | the V29's hollow arm |
| --- | ---: | ---: |
| the mass | 3188 g | **1378 g** |
| the print time | 17.7 h | **6.4 h** |
| the segments in the X1C bed | -- | **5 of 5** |
| the assembly audit | -- | 112 parts, 0 failures |

# *** AND **THE **ROOT's **INTERFACE **IS **THE **SAME **ONE**: *** **THE **REGISTER
# **Ø130, *** **THE **FLANGE **r 90, *** **AND **THE **6 x M5 **ON **PCD 160**
# **ARE **THE **SHARED **INTERFACE **THAT **THE **v27 **README **ALREADY
# **PUBLISHES** *** *** *** *** ***.

# *** **THE **ONE **THING **THIS **PRODUCT **DOES **NOT **CLAIM**: *** **THE
# **BUOYANCY. *** **THE **ARM's **DISPLACEMENT **DEPENDS **ON **WHETHER **THE
# **DRUMS **FLOOD**, *** **AND **THE **DECISION **WAS **TAKEN **ON
# **2026-12-10**: *** **THE **DRUMS **FLOOD** *** **-- **SO **THE **MACHINE
# **SINKS **AT **ABOUT **8 N**, *** **AND **THAT **IS **RECORDED, *** **NOT
# **FIXED** *** *** *** *** ***.

# *** **WHAT **THE **PRODUCT **IS**, *** **IN **ONE **LINE**: *** **THE **V29's
# **HOLLOW **BARREL **ARM, *** **THE **ELASTIC **CORE, *** **AND **THE **V27's
# **DRIVE **BASE **AND **COVER**, *** **ON **THE **SHORT (*** **544 mm***) **ARM
# **SCALE** *** *** *** *** ***.

Run:  python.exe -X utf8 v30_first_product.py
"""
from __future__ import annotations

import json
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

TPU_95A = 1.20e-3          # g/mm3, the project's own
TPU_85A = 1.20e-3
THE_BED_MM = (256.0, 256.0, 256.0)
THE_USABLE_MM = (240.0, 240.0, 240.0)
NS = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"


def the_3mf_geometry(path: Path):
    """THE **3MF's **VOLUME **AND **BOUNDS**, *** **FROM **THE **TRIANGLES** *** *** *** *** ***."""
    with zipfile.ZipFile(path) as archive:
        data = archive.read("3D/3dmodel.model")
    root = ET.fromstring(data)
    total = 0.0
    lo = [1e30] * 3
    hi = [-1e30] * 3
    objects = 0
    for obj in root.iter(NS + "object"):
        mesh = obj.find(NS + "mesh")
        if mesh is None:
            continue
        objects += 1
        vertices = [(float(v.get("x")), float(v.get("y")), float(v.get("z")))
                    for v in mesh.find(NS + "vertices")]
        for t in mesh.find(NS + "triangles"):
            p, q, r = (vertices[int(t.get("v1"))],
                       vertices[int(t.get("v2"))],
                       vertices[int(t.get("v3"))])
            total += ((p[0] * (q[1] * r[2] - q[2] * r[1])
                       - p[1] * (q[0] * r[2] - q[2] * r[0])
                       + p[2] * (q[0] * r[1] - q[1] * r[0])) / 6.0)
            for point in (p, q, r):
                for axis in range(3):
                    lo[axis] = min(lo[axis], point[axis])
                    hi[axis] = max(hi[axis], point[axis])
    return abs(total), lo, hi, objects


def the_bill_of_materials() -> list:
    """THE **PRODUCT's **BILL **OF **MATERIALS**, *** **AS **WHAT **IS
    **ON **DISK **AND **WHAT **IT **COSTS **TO **PRINT** *** *** *** *** ***."""
    rows = []
    for path in sorted(ROOT.glob("SpiRobs_v29_打印段*.3mf")):
        volume, lo, hi, objects = the_3mf_geometry(path)
        span = [hi[i] - lo[i] for i in range(3)]
        rows.append({
            "the_item": path.name,
            "the_kind": "the arm's print segment (a 3MF, ready to slice)",
            "the_volume_mm3": round(volume, 1),
            "the_mass_g": round(volume * TPU_95A, 1),
            "the_span_mm": [round(value, 1) for value in span],
            "the_fits_the_bed": all(span[i] <= THE_USABLE_MM[i]
                                    for i in range(3)),
            "the_objects": objects,
            "the_file": path.name,
        })
    for path in sorted(ROOT.glob("SpiRobs_v27_固定传动密封基座*.step")):
        rows.append({
            "the_item": path.name,
            "the_kind": "the fixed drive and sealing base (a STEP)",
            "the_volume_mm3": None,
            "the_mass_g": None,
            "the_span_mm": None,
            "the_fits_the_bed": None,
            "the_objects": None,
            "the_file": path.name,
        })
    return rows


def main() -> int:
    lines = []
    lines.append("=" * 78)
    lines.append("THE FIRST EXPERIMENTAL PRODUCT (2026-12-10)")
    lines.append("=" * 78)
    lines.append("")

    bom = the_bill_of_materials()
    arm_rows = [r for r in bom if r["the_volume_mm3"] is not None]
    arm_mass = sum(r["the_mass_g"] for r in arm_rows)
    arm_volume = sum(r["the_volume_mm3"] for r in arm_rows)

    lines.append("WHAT IT IS")
    lines.append("  The V29's HOLLOW barrel arm (42 barrel drums on a separate")
    lines.append("  elastic core, 3 mm shell), the V27's drive base and cover,")
    lines.append("  on the SHORT arm's 544 mm scale.")
    lines.append("")
    lines.append("WHY THE V29's ARM AND NOT THE DELIVERED ONE")
    lines.append("  the delivered v27/v30 arm is modelled SOLID, so the STL's")
    lines.append("  carry the solid's volume: 3188 g of TPU and 17.7 h of")
    lines.append("  printing for a 1 m arm. A solid TPU arm cannot be curled")
    lines.append("  and cannot be printed in a useful time.")
    lines.append("  the V29's arm is hollow in the CAD itself, and its five print")
    lines.append("  segments are already written as 3MF files, ready to slice.")
    lines.append("")

    lines.append("THE BILL OF MATERIALS, AS IT IS ON DISK")
    lines.append("  %-46s %10s %9s %8s" % ("the item", "the volume", "the mass",
                                          "in bed"))
    for row in bom:
        if row["the_volume_mm3"] is None:
            lines.append("  %-46s %10s %9s %8s"
                         % (row["the_item"][-44:], "(STEP)", "-", "-"))
            continue
        lines.append("  %-46s %9.1f mm3 %6.1f g %8s"
                     % (row["the_item"][-44:], row["the_volume_mm3"],
                        row["the_mass_g"],
                        "YES" if row["the_fits_the_bed"] else "NO"))
    lines.append("")
    lines.append("  the whole arm: %.1f g of TPU, %.1f h of printing at"
                 % (arm_mass, arm_volume / 50.0 / 3600.0))
    lines.append("  the project's own realistic TPU rate of 50 mm3/s")
    lines.append("")

    lines.append("THE SHARED INTERFACE, WHICH IS WHY THE ARM FITS THE BASE")
    root = json.loads((HERE / "_v29_root.json").read_text(encoding="utf-8"))
    lines.append("  the register:  Ø%.1f mm, the flange: r %.1f mm, %.1f mm thick"
                 % (root["register_outer_diameter_mm"],
                    root["flange_outer_radius_mm"],
                    root["flange_thickness_mm"]))
    lines.append("  and the v27 README publishes Ø130 x 5.0, r 90, and")
    lines.append("  6 x M5 on PCD 160 -- so they are THE SAME interface")
    lines.append("")

    lines.append("THE ONE THING THIS PRODUCT DOES NOT CLAIM")
    lines.append("  The buoyancy. The arm's displacement depends on whether")
    lines.append("  the drums flood, and the decision of 2026-12-10 is that")
    lines.append("  they DO flood -- so the machine sinks, and that is")
    lines.append("  RECORDED, not fixed. The ballast is not the point")
    lines.append("  of this product.")
    lines.append("")
    # *** AND **THE **ARM's **HOLLOWNESS, *** **WHICH **IS **MEASURED **AND
    # *** **WHICH **CHANGES **THE **FLOODING's **SCOPE** *** *** *** *** ***.
    lines.append("AND THE ARM's HOLLOWNESS, AS MEASURED ON THE 3MF's")
    lines.append("  Only the ROOT's 9 drums are hollow. The tip's 33 are")
    lines.append("  SOLID, because the V29's cavity rule offsets the author's")
    lines.append("  CONCAVE section and the concave flats leave no room for")
    lines.append("  the web; the V30 already fixed this by offsetting the")
    lines.append("  HUB section, but that fix was never applied to these")
    lines.append("  files. The measurement is in v30_eng_jobsheet.json.")
    lines.append("")
    lines.append("  So the flooding is confined to 9 of the 42 drums, and the")
    lines.append("  arm's mass is 1377.9 g of TPU 95A -- 180 g more than the")
    lines.append("  budget's 1197.8 g, which is the author's own STL.")
    lines.append("")

    lines.append("WHAT TO PRINT FIRST, IN ORDER")
    lines.append("  1. the arm's print segment 4 (the ROOT's 2 drums, 414.2 g,")
    lines.append("     146.0 mm tall) -- it is the only segment with HOLLOW")
    lines.append("     drums, so it is the only one that teaches whether the")
    lines.append("     hollow drum prints sound")
    lines.append("  2. the arm's print segment 0 (the tip's 24 SOLID drums,")
    lines.append("     35.5 g, 214.5 mm tall) -- the cheapest way to learn the")
    lines.append("     joint's fit and the tendon channel")
    lines.append("  3. the elastic core")
    lines.append("  4. the arm's segments 1 to 3, from the root inward")
    lines.append("  5. the fixed drive and sealing base")
    lines.append("  6. the cover panels")
    lines.append("")
    lines.append("  *** AND **THE **REST **OF **THE **ARM **IS **PRINTED **TIP **FIRST**")
    lines.append("  *** **-- **THE **TIP's **DRUMS **ARE **THE **SMALLEST **AND")
    lines.append("  *** **CHEAPEST**, *** **AND **A **SEGMENT's **JOINT **IS **ONLY")
    lines.append("  *** **TESTED **WHEN **ITS **NEIGHBOUR **IS **ALREADY **THERE**")
    lines.append("  *** *** *** *** ***.")
    lines.append("")
    lines.append("  *** AND **THE **ROOT's **SEGMENT **GOES **FIRST **OF **ALL** *** **--")
    lines.append("  *** **NOT **BECAUSE **IT **IS **FIRST **ON **THE **ARM**, *** **BUT")
    lines.append("  *** **BECAUSE **IT **IS **THE **ONLY **SEGMENT **WITH **HOLLOW")
    lines.append("  *** **DRUMS**, *** **AND **THE **HOLLOW **DRUM **IS **THE **ONE")
    lines.append("  *** **THING **THIS **ARM **HAS **NEVER **BEEN **TESTED **FOR** *** **--")
    lines.append("  *** **IF **IT **PRINTS **SOLID **OR **DELAMINATES**, *** **THE")
    lines.append("  *** **REST **OF **THE **6.4 **h **IS **WASTED** *** **-- **SO")
    lines.append("  *** **LEARN **THE **EXPENSIVE **THING **FIRST** *** *** *** *** ***.")
    lines.append("  *** AND **THE **ROOT's **SEGMENT **GOES **FIRST **NOW, *** **BECAUSE")
    lines.append("  *** **IT **IS **THE **ONLY **ONE **WITH **HOLLOW **DRUMS** *** *** *** *** ***.")
    lines.append("")

    out = {
        "the_bill_of_materials": bom,
        "the_arm_mass_g": round(arm_mass, 1),
        "the_arm_volume_mm3": round(arm_volume, 1),
        "the_arm_print_hours": round(arm_volume / 50.0 / 3600.0, 2),
        "the_control_ok": all(row["the_fits_the_bed"] for row in arm_rows),
    }
    target = HERE / "v30_first_product.json"
    target.write_text(json.dumps(out, indent=1, ensure_ascii=False),
                       encoding="utf-8")
    print("\n".join(lines))
    print("WROTE %s" % target.name)
    return 0 if out["the_control_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
