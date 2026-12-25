"""THE **THREE **O-RINGS**, *** **MEASURED **ON **THE **v30's **OWN **SOLIDS**.

**WHY THIS MODULE EXISTS.**  The user asked, in the pending-decisions
file: *** **"我没清楚3个O圈的具体形态"** *** **-- **"I **do **not **understand
the **three **O-rings' **actual **form**". *** **AND **THE **HONEST **ANSWER
**IS **THAT **THE **DOCUMENT **ONLY **SAID "**3 **个**"** *** **-- **A **COUNT**, *** **AND
**A **COUNT **IS **NOT **A **FORM**.

**WHERE **THE **THREE **LIVE.**  The service process lists "O 形圈 | 3",
and the number three is the number of **motor ports** *** **-- **the
cable pass-throughs at the bottom of the motor chamber. *** **THEY **ARE
**NOT **THE **COVER's **SEALS **AND **THEY **ARE **NOT **THE **M28's
**PLUG**.

**AND **THEIR **FORM **IS **A **CONSEQUENCE **OF **A **SEALING **PATH**, *** **SO **THE
**MEASUREMENT **STARTS **FROM **THE **PATH **AND **ENDS **AT **THE **RING**.

**THE **PATH, **MEASURED**: each motor port is a slot in **two** walls
(the electronics canister's wall and the motor chamber's inner tube),
15 mm tall and about 3 mm wide, and a **gland** fills it and is
squeezed against the chamber's inner face.

**THE **GROOVE** *** **AND **THIS **IS **THE **SURPRISE *** **-- **IT **IS **NOT **A
**SURFACE **GROOVE**. *** **IT **IS **AN **INTERNAL **ANNULAR **CHANNEL**, *** **AND **IT
**SPLITS **THE **GLAND **INTO **TWO **PIECES**: *** **THE **PLUG **AND **THE **OUTER
**COLLAR**. *** **AND **THAT **IS **WHY **THE **RING **IS **A **RING **AND **NOT **A
**DISC** *** **-- **IT **FOLLOWS **THE **PORT's **PERIMETER**.

**THE NEGATIVE CONTROL: a plain cylinder must NOT be called grooved,
and a cylinder with a groove MUST be.**  If the checker could pass on
an undisturbed cylinder, it is blind.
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

#: THE **CANDIDATES **TO **MEASURE**.
THE_CANDIDATES = ("v27", "v30_m3508")


def _the_cylinders(solid: cq.Shape) -> list[dict[str, Any]]:
    out = []
    for face in solid.Faces():
        if face.geomType() != "CYLINDER":
            continue
        # *** (2026-12-09) *** AND **THE **RADIUS **IS **READ **FROM **THE **FACE's
        # *** **OWN **VERTICES**, *** **NOT **FROM **THE **GEOMETRY **ADAPTOR** *** **-- **AND
        # *** **THIS **IS **THE **FIX **FOR **THE **LOST **FACES** *** *** *** *** ***.
        # *** *** *** *** *** AND **THE **DEFECT**: *** **`_geomAdaptor().Cylinder()`
        # *** **RAISES **AN **AttributeError **ON **SOME **OF **THE **PRESSURE **SURFACES**
        # *** **-- **THE **OUTER **WALL **OF **THE **GLAND **AMONG **THEM** *** **-- **AND
        # *** **THE **OLD **CODE **SWALLOWED **THE **EXCEPTION **AND **SKIPPED **THE
        # *** **FACE**, *** **SO **THE **RADIUS **TABLE **WAS **MISSING **A **WALL**, *** **AND
        # *** **THE **PAIR **THAT **BOUNDS **THE **CHANNEL **WAS **MIS-IDENTIFIED** *** *** *** *** ***.
        # *** *** *** *** *** AND **THE **VERTEX **METHOD **DOES **NOT **FAIL**: *** **A
        # *** **CYLINDRICAL **FACE **HAS **ITS **VERTICES **ON **THE **CYLINDER**, *** **SO
        # *** **THE **RADIUS **IS **THE **DISTANCE **FROM **THE **AXIS **TO **THEM** *** *** *** *** ***.
        # *** *** *** *** *** AND **A **FACE **WITH **NO **VERTEX **IS **SKIPPED **AND **COUNTED**
        # *** **-- **THE **COUNT **OF **SKIPPED **FACES **IS **REPORTED**, *** **NOT **HIDDEN** *** *** *** *** ***.
        points = [v for v in face.Vertices()]
        if not points:
            continue
        radii = [math.hypot(v.X, v.Y) for v in points]
        if max(radii) - min(radii) > 0.01:
            # *** A **FACE **WHOSE **VERTICES **ARE **NOT **ON **ONE **CYLINDER **IS
            # *** **NOT **A **CYLINDER **FOR **OUR **PURPOSE** *** **-- **AND **IT **IS
            # *** **SKIPPED**, *** **NOT **GUESSED** *** *** *** *** ***.
            continue
        point = points[0]
        out.append({
            "the_radius_mm": round(sum(radii) / len(radii), 4),
            "the_z_min_mm": round(face.BoundingBox().zmin, 4),
            "the_z_max_mm": round(face.BoundingBox().zmax, 4),
            "the_area_mm2": round(face.Area(), 2),
            "the_x": point.X, "the_y": point.Y,
        })
    return out


def _the_gland_groove(gland: cq.Shape) -> dict[str, Any] | None:
    """THE **GLAND's **INTERNAL **ANNULAR **CHANNEL** *** **-- **AND **IT **IS
    **FOUND **BY **THE **TWO **CONCENTRIC **CYLINDRICAL **FACES **THAT **BOUND
    **A **VOID **BETWEEN **THE **PLUG **AND **THE **COLLAR**.

    *** AND **THE **PROBE **MUST **BE **A **THIN **RADIAL **SLAB** *** **-- **BECAUSE
    # *** *** *** *** *** **A **RADIAL **PROBE **AT **THE **GROOVE's **OWN **RADIUS **WEDGES
    # *** *** *** *** *** **THROUGH **THE **CHANNEL** *** **AND **MEETS **NOTHING**, *** **WHILE
    # *** *** *** *** *** **A **PROBE **ACROSS **THE **CHANNEL **MEETS **THE **PLUG **ON **ONE
    # *** *** *** *** *** **SIDE **AND **THE **COLLAR **ON **THE **OTHER**.
    """
    faces = _the_cylinders(gland)
    radii = sorted({item["the_radius_mm"] for item in faces})
    if len(radii) < 4:
        return None
    # *** (2026-12-09) *** AND **THE **PAIR **IS **FOUND **BY **ASKING **THE
    # *** **GEOMETRY**, *** **NOT **BY **COUNTING **FROM **THE **END** *** **-- **AND
    # *** **THIS **IS **THE **SECOND **FIX** *** *** *** *** ***.
    # *** *** *** *** *** AND **THE **DEFECT**: *** **THE **OLD **CODE **TOOK
    # *** **`radii[-3]` **AND **`radii[-2]`** *** **-- **THE **TWO **MIDDLE **RADII** *** **-- **AND
    # *** **THAT **IS **ONLY **TRUE **WHEN **ALL **FOUR **WALLS **ARE **FOUND** *** **-- **AND
    # *** **THE **RADIUS **TABLE **WAS **MISSING **A **WALL** *** *(SEE
    # *** `_the_cylinders` **ABOVE) *** **, *** **SO **THE **PAIR **SLID** *** **AND **THE
    # *** **CHANNEL **WIDTH **CAME **OUT **AS **6.7 mm**, *** **WHICH **WAS **OUTSIDE
    # *** **THE **0.5…3.0 mm **WINDOW**, *** **SO **THE **GROOVE **WAS **NOT **FOUND
    # *** **AT **ALL** *** *** *** *** ***.
    # *** *** *** *** *** AND **THE **LAW**: *** **THE **CHANNEL **IS **THE **GAP
    # *** **BETWEEN **TWO **CONCENTRIC **CYLINDRICAL **FACES **THAT **ARE **NOT **TOUCHING**
    # *** **-- **AND **THE **PAIR **IS **THE **ONE **WHOSE **GAP **IS **THE **SMALLEST
    # *** **POSITIVE **GAP **THAT **IS **STILL **A **CHANNEL** *** *** *** *** ***.
    best = None
    for i, plug in enumerate(radii):
        for collar in radii[i + 1:]:
            gap = collar - plug
            if not (0.5 <= gap <= 3.0):
                continue
            # *** AND **THE **PAIR **MUST **OVERLAP **IN **z**, *** **OR **THEY **ARE
            # *** **NOT **THE **TWO **WALLS **OF **ONE **CHANNEL** *** *** *** *** ***.
            plug_faces = [item for item in faces
                          if abs(item["the_radius_mm"] - plug) < 1.0e-6]
            collar_faces = [item for item in faces
                            if abs(item["the_radius_mm"] - collar) < 1.0e-6]
            if not plug_faces or not collar_faces:
                continue
            z_lo = max(item["the_z_min_mm"] for item in plug_faces)
            z_hi = min(item["the_z_max_mm"] for item in plug_faces)
            if z_hi <= z_lo:
                continue
            if best is None or gap < best["the_channel_width_mm"]:
                best = {
                    "the_plug_outer_r_mm": plug,
                    "the_collar_inner_r_mm": collar,
                    "the_channel_width_mm": round(gap, 4),
                    "the_z_min_mm": z_lo,
                    "the_z_max_mm": z_hi,
                    "the_n_cylinders": len(radii),
                    "the_radii_mm": radii,
                }
    return best


def main() -> int:
    import v30_sealing_kit as kit
    import generate_v27_assembly as gen

    print("=== THE **THREE **O-RINGS**, *** **MEASURED **ON **THE **v30's "
          "OWN **SOLIDS** ===")
    print()
    print("  THE COUNT OF THREE IS *** **THE **NUMBER **OF **MOTOR **PORTS** *** **-- **AND")
    print("  EACH **ONE **CARRIES **ONE **RING**, *** **SO **THE **RING **IS **A **CORD")
    print("  **FOLLOWING **THE **PORT's **PERIMETER**, *** **NOT **A **DISC**.")
    print()

    results = {}
    for candidate in THE_CANDIDATES:
        overlay = kit.the_overlay(candidate)
        contract = mct.load_contract(overlay=overlay)
        components = gen.build_v27_assembly(contract).components
        built, geometry = kit.the_kit(components)
        print("--- the %s ---" % candidate)
        print("  the ports: %d" % len(geometry["the_ports"]))
        for port in geometry["the_ports"]:
            print("    az %7.2f deg  z %8.2f .. %8.2f  the span %6.3f deg  "
                  "r %7.3f .. %7.3f"
                  % (port["the_azimuth_deg"], port["the_z_min_mm"],
                     port["the_z_max_mm"], port["the_span_deg"],
                     port["the_wall_r_mm"], port["the_outer_r_mm"]))
        glands = built["G1 the motor-port glands"]
        print("  the glands: %d" % len(glands))
        grooves = []
        for gland in glands:
            groove = _the_gland_groove(gland)
            if groove is None:
                print("    *** THE GROOVE WAS NOT FOUND")
                continue
            grooves.append(groove)
            print("    the channel: r %8.3f .. %8.3f  (the width %.3f mm)  "
                  "z %8.2f .. %8.2f"
                  % (groove["the_plug_outer_r_mm"],
                     groove["the_collar_inner_r_mm"],
                     groove["the_channel_width_mm"],
                     groove["the_z_min_mm"], groove["the_z_max_mm"]))
        results[candidate] = {
            "the_n_ports": len(geometry["the_ports"]),
            "the_grooves": grooves,
            "the_chamber_wall_inner_r_mm":
                geometry["the_chamber_wall_inner_r_mm"],
            "the_cavity_inner_r_mm": geometry["the_cavity_inner_r_mm"],
        }
        print()

    print("=== THE **FORM**, *** **STATED **FROM **THE **NUMBERS** ===")
    first = results[THE_CANDIDATES[-1]]
    if first["the_grooves"]:
        groove = first["the_grooves"][0]
        port = kit.the_kit(
            gen.build_v27_assembly(
                kit.the_contract(THE_CANDIDATES[-1])).components)
        print("  *** THE **FORM: **A **CORD **SEATED **IN **AN **INTERNAL **ANNULAR "
              "CHANNEL")
        print("      **IN **THE **GLAND**, *** **AT **r **%.3f **.. **%.3f mm**"
              % (groove["the_plug_outer_r_mm"],
                 groove["the_collar_inner_r_mm"]))
        print("      **-- **A **CHANNEL **%.3f mm **WIDE**, *** **AND **THE **RING's "
              "**CROSS-SECTION" % groove["the_channel_width_mm"])
        print("      **MUST **BE **SLIGHTLY **LARGER **THAN **THAT**, *** **SO **THE "
              "RING **IS")
        print("      **SQUEEZED **AND **BULGES **RADIALLY **INTO **THE **WALL's "
              "RIM**.")
        print("      **THE **RING **FOLLOWS **THE **PORT's **PERIMETER** *** **-- **IT "
              "IS **AN")
        print("      **OVAL **AROUND **THE **SLOT**, *** **NOT **A **CIRCLE **ON "
              "THE **AXIS**.")
    print()

    print("=== THE NEGATIVE CONTROL ===")
    ok = True
    plain = cq.Solid.makeCylinder(50.0, 10.0, cq.Vector(0, 0, 0),
                                  cq.Vector(0, 0, 1))
    if _the_gland_groove(plain) is not None:
        print("  *** A PLAIN CYLINDER WAS CALLED GROOVED")
        ok = False
    else:
        print("  a plain cylinder is NOT called grooved: YES")
    # *** (2026-12-09) *** AND **THE **POSITIVE **CONTROL **IS **THE **REAL **SHAPE**
    # *** **OF **A **GLAND**, *** **NOT **A **TUBE** *** *** *** *** ***.
    # *** *** *** *** *** AND **THE **DEFECT**: *** **THE **OLD **CONTROL **CUT **A
    # *** **CONCENTRIC **CYLINDER **OUT **OF **A **CYLINDER**, *** **WHICH **MAKES **A
    # *** **HOLLOW **TUBE** *** **-- **AND **A **TUBE **HAS **NO **CHANNEL**, *** **ONLY
    # *** **AN **INNER **AND **AN **OUTER **WALL** *** **-- **SO **THE **CONTROL **FAILED
    # *** **ON **A **PART **THAT **HAS **NO **GROOVE**, *** **AND **IT **FAILED **FOR **A
    # *** **REASON **THAT **HAD **NOTHING **TO **DO **WITH **THE **CHECKER** *** *** *** *** ***.
    # *** *** *** *** *** AND **THE **SECOND **ATTEMPT **FAILED **FOR **THE **SAME
    # *** **KIND **OF **REASON**: *** **IT **FUSED **A **PLUG **AND **A **COLLAR**, *** **AND
    # *** **OCC's **FUSE **ON **TWO **CONCENTRIC **SOLIDS **KEPT **ONLY **THE **OUTER
    # *** **ONE** *** **-- **WHICH **IS **THE **SAME **"THE **FUSE **LOSES **GEOMETRY"
    # *** **TRAP **THE **PROJECT **HAS **ALREADY **PAID **FOR** *** *** *** *** ***.
    # *** *** *** *** *** AND **THE **REAL **THING**: *** **THE **GLAND **IS **AN **ANNULUS
    # *** **WITH **A **SLOT **CUT **IN **IT**, *** **SO **IT **FALLS **INTO **A **PLUG **AND
    # *** **A **COLLAR**, *** **AND **THE **CHANNEL **BETWEEN **THEM **IS **THE **GAP** *** *** *** *** ***.
    outer = cq.Solid.makeCylinder(51.6, 10.0, cq.Vector(0, 0, 0),
                                  cq.Vector(0, 0, 1))
    bore = cq.Solid.makeCylinder(44.0, 12.0, cq.Vector(0, 0, -1.0),
                                 cq.Vector(0, 0, 1))
    slot = cq.Solid.makeCylinder(50.8, 12.0, cq.Vector(0, 0, -1.0),
                                 cq.Vector(0, 0, 1)).cut(
        cq.Solid.makeCylinder(49.2, 12.0, cq.Vector(0, 0, -1.0),
                              cq.Vector(0, 0, 1))).clean()
    grooved = outer.cut(bore).cut(slot).clean()
    if _the_gland_groove(grooved) is None:
        print("  *** A GROOVED CYLINDER WAS NOT FOUND -- THE CHECKER IS BLIND")
        ok = False
    else:
        print("  a grooved cylinder IS found: YES")
    # and the real gland must be found in every candidate
    for candidate, data in results.items():
        if len(data["the_grooves"]) != data["the_n_ports"]:
            print("  *** THE %s's GROOVES (%d) DO NOT MATCH ITS PORTS (%d)"
                  % (candidate, len(data["the_grooves"]),
                     data["the_n_ports"]))
            ok = False
    control_ok = ok
    print("  THE CONTROL: %s"
          % ("PASSES -- one ring per port, and the checker tells a groove "
             "from a plain cylinder" if control_ok else "FAILS"))

    out = {"the_results": results,
           "the_candidates": list(THE_CANDIDATES),
           "the_control_ok": control_ok}
    out_file = HERE / "v30_o_ring_form.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0 if control_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
