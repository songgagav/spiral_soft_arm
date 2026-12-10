"""WHERE DO TWO ADJACENT PANELS ACTUALLY TOUCH, AND IS THERE ROOM FOR A TONGUE?

**WHY THIS HAS TO BE MEASURED FIRST.** The lower cover is a closed
ring: the panels butt against each other, and the ring's dovetail has
to go **somewhere along that butt joint**.  But the panels are
2.4 mm printed shells, so a groove cut into their side walls would
cut straight through them.  **So the question is whether the side
wall has room for a boss, and where the contact actually is.**

**AND THE CONTACT IS NOT OBVIOUS.** The panels' *shells* are set
apart by `panel_edge_gap_mm = 4.0`, yet the measured distance
between two adjacent panels is 0.000 mm.  Something else is touching
-- a rib, a boss, a pad -- and **the ring's dovetail has to be
where the load actually goes**, not where the design assumed.

**THIS FINDS THE CONTACT PATCH.** For each pair of adjacent lower
panels it finds the coplanar, opposed face pairs, and then measures
the patch where they actually meet, by intersecting both panels with
a thin slab centred on the shared plane and dividing the volume by
the slab's thickness.

THE NEGATIVE CONTROL: the same measurement on a pair of panels that
are **not** adjacent (two panels three apart) must find **no**
coplanar opposed faces and **no** contact patch.  If it finds one,
the method is inventing contacts.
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

#: THE **SLAB's **THICKNESS**, mm *** *** *** *** *** -- *** **IT **STRADDLES **THE
#: *** **SHARED **PLANE**, *** **SO **THE **CONTACT **VOLUME **DIVIDED **BY **IT
#: *** **IS **THE **CONTACT **PATCH's **AREA** *** *** *** *** ***.
THE_SLAB_MM = 0.04
#: THE **SMALLEST **CONTACT **PATCH **WORTH **CALLING **A **CONTACT**, mm^2 *** *** *** *** ***.
THE_MIN_PATCH_MM2 = 1.0
#: TWO **PLANAR **FACES **ARE **COPLANAR **IF **THEIR **NORMALS **ARE **OPPOSED
#: *** **AND **THEIR **PLANE **OFFSETS **AGREE**, mm *** *** *** *** ***.
THE_PLANE_TOLERANCE_MM = 0.05


def _the_planar_faces(shape: cq.Shape) -> list[dict[str, Any]]:
    """The shape's planar faces, with their normal, plane offset and
    centre."""
    out = []
    for face in shape.Faces():
        if face.geomType() != "PLANE":
            continue
        normal = face.normalAt()
        centre = face.Center()
        # the plane's offset from the origin, along the normal
        offset = (centre.x * normal.x + centre.y * normal.y
                  + centre.z * normal.z)
        out.append({"the_face": face, "the_normal": normal,
                    "the_centre": centre, "the_offset": offset,
                    "the_area": face.Area()})
    return out


def _the_contacts(first: cq.Shape, second: cq.Shape) -> list[dict[str, Any]]:
    """The patches where the two shapes touch."""
    contacts = []
    for one in _the_planar_faces(first):
        for two in _the_planar_faces(second):
            dot = (one["the_normal"].x * two["the_normal"].x
                   + one["the_normal"].y * two["the_normal"].y
                   + one["the_normal"].z * two["the_normal"].z)
            if dot > -0.999:
                continue  # not opposed
            if abs(one["the_offset"] - two["the_offset"]) > THE_PLANE_TOLERANCE_MM:
                continue  # not coplanar
            # the shared plane, and the slab that straddles it
            normal = one["the_normal"]
            slab = (
                cq.Workplane("XY")
                .box(600.0, 600.0, THE_SLAB_MM)
                .translate((normal.x * one["the_offset"],
                           normal.y * one["the_offset"],
                           normal.z * one["the_offset"]))
                .val()
            )
            try:
                common = first.intersect(second).intersect(slab)
            except Exception:
                continue
            if common is None:
                continue
            volume = sum(solid.Volume() for solid in common.Solids())
            if volume <= 0.0:
                continue
            area = volume / THE_SLAB_MM
            if area < THE_MIN_PATCH_MM2:
                continue
            centre = one["the_centre"]
            contacts.append({
                "the_area_mm2": round(area, 2),
                "the_normal": [round(normal.x, 4), round(normal.y, 4),
                               round(normal.z, 4)],
                "the_centre": [round(centre.x, 2), round(centre.y, 2),
                               round(centre.z, 2)],
                "the_r": round(math.hypot(centre.x, centre.y), 2),
                "the_z": round(centre.z, 1),
            })
    contacts.sort(key=lambda item: -item["the_area_mm2"])
    return contacts


def main() -> int:
    # *** AND **THE **v30's **OWN **CONTRACT**, *** **NOT **THE **v27's** *** **-- **THE
    # *** **v30 **MOVES **THE **FASTENER's **TANGENT **OFFSET **FROM **±35 mm **TO
    # *** **±25 mm** *** **AND **GIVES **THE **MIDDLE **TWO **ROWS **TO **THE
    # *** **CHAMBER **WALL** *** **-- **AND **THE **COVER **IS **A **DIFFERENT
    # *** **PART **UNDER **THE **TWO**: *** **48 **PANEL-SIDE **BOSSES **AGAINST
    # *** **24 **PANEL-SIDE **PLUS **24 **WALL-SIDE**, *** **AND **THE **v30's
    # *** **CHAMBER **WALL **IS **AT **r 138…142 **INSTEAD **OF **r 128…132** *** **-- **SO
    # *** **A **CHECK **THAT **BUILDS **THE **COVER **FROM **THE **DEFAULT
    # *** **CONTRACT **IS **MEASURING **A **COVER **THAT **DOES **NOT **SHIP** *** *** *** *** ***.
    # *** AND **THE **SAME **TRAP **FOUND **THE **SIX **INNER-BOSS
    # *** **COLLISIONS**: *** **THEY **WERE **MEASURED **ON **THE **v27's
    # *** **CONTRACT**, *** **AT **±35**, *** **AND **THE **v30 **AT **±25 **HAS
    # *** **NONE **OF **THEM** *** *** *** *** ***.
    import v30_machine_contract as vmc
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    cover = root_cover.build_root_cover(contract)
    cfg = contract.integration["root_cover"]
    print("THE PANEL EDGE GAP IN THE CONFIG = %.1f mm"
          % float(cfg["panel_edge_gap_mm"]))
    print("THE PANEL THICKNESS = %.2f mm" % float(cfg["panel_thickness_mm"]))
    print()

    lower = list(cover.lower_panel_names)
    rows = []
    print("=== THE CONTACT BETWEEN ADJACENT LOWER PANELS ===")
    for index in range(len(lower)):
        first = lower[index]
        second = lower[(index + 1) % len(lower)]
        a = cover.components[first]
        b = cover.components[second]
        contacts = _the_contacts(a, b)
        print("%s -> %s" % (first, second))
        if not contacts:
            print("    NO CONTACT PATCH FOUND")
        for contact in contacts:
            print("    the patch = %9.2f mm2  the normal = (%+.3f, %+.3f, %+.3f)"
                  % (contact["the_area_mm2"], *contact["the_normal"]))
            print("        the centre = (%.1f, %.1f, %.1f)  r = %.1f"
                  % (contact["the_centre"][0], contact["the_centre"][1],
                     contact["the_centre"][2], contact["the_r"]))
        rows.append({"the_first": first, "the_second": second,
                     "the_contacts": contacts})

    # ---- the negative control ----
    print()
    print("=== THE NEGATIVE CONTROL ===")
    print("  two panels that are NOT adjacent (three apart)")
    first = lower[0]
    second = lower[3]
    a = cover.components[first]
    b = cover.components[second]
    distance = a.distance(b)
    contacts = _the_contacts(a, b)
    print("    %s vs %s: the distance = %.3f mm, %d contact patch(es)"
          % (first, second, distance, len(contacts)))
    control_ok = distance > 1.0 and not contacts
    print("  THE CONTROL: %s"
          % ("PASSES -- non-adjacent panels do not touch"
             if control_ok else "FAILS"))

    # *** AND **THE **VERDICT**, *** **IN **THE **STANDARD **KEYS** *** **-- **FOR
    # *** **THE **SAME **REASON **AS **THE **COVER's **ATTITUDE**: *** **THE
    # *** **ARTEFACT **HAD **NO **KEY **THE **TRACKER **COULD **READ **A
    # *** **VERDICT **FROM**, *** **SO **IT **COUNTED **AS **COVERED **BY
    # *** **DEFAULT** *** *** *** *** ***.
    # *** AND **THE **LAW **IS **THAT **ADJACENT **PANELS **MUST **NOT
    # *** **INTERFERE**: *** **THEY **ARE **FITTED **ONE **AT **A **TIME,
    # *** **AND **A **CONTACT **PATCH **BETWEEN **TWO **OF **THEM **MEANS
    # *** **THEY **CANNOT **BOTH **BE **IN **PLACE** *** *** *** *** ***.
    interfering = [row for row in rows if row["the_contacts"]]
    problems = []
    if interfering:
        problems.append("%d adjacent panel pair(s) interfere" % len(interfering))
    out = {
        "the_edge_gap_mm": float(cfg["panel_edge_gap_mm"]),
        "the_panel_thickness_mm": float(cfg["panel_thickness_mm"]),
        "the_pairs": rows,
        "the_control_ok": control_ok,
        "the_n_interfering": len(interfering),
        "the_problems": problems,
        "the_verdict_ok": (not problems),
        "the_ok": (not problems),
    }
    out_file = HERE / "v30_panel_joint.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
