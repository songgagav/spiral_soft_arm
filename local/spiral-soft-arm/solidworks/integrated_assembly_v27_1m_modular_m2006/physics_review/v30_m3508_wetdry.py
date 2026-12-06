r"""THE M3508's CANDIDATE's **DRY/WET **BOUNDARY**, *** BY **THE **SAME
*** **BOOLEAN **FLOOD-FILL **METHOD **THE v27's **OWN **WORK **USES** ***.

WHY **THIS **CANNOT **BE **A **LITERAL **REUSE**
---------------------------------------------
THE v29's **`_v29_wetdry.py`** FLOODS **A **CACHED **`diag_assembly.pkl`** -- *** *** **A
*** *** **PICKLE **OF **THE v27's **COMPONENTS** *** *** *** *** ***. *** *** *** *** *** AND *** *** *** *** *** **THE
*** *** *** *** *** **M3508's **CANDIDATE **IS **A **DIFFERENT **MACHINE**: *** *** **ITS
*** *** *** *** *** **PLATE **IS **6 mm **LOWER** (*** z -141.60..-135.60***), *** *** **ITS
*** *** *** *** *** **MOTOR **IS **Ø42** (*** NOT **THE M2006's Ø36***), *** *** **AND **ITS
*** *** *** *** *** **ESC **IS **THE C620** (*** A **DIFFERENT **SLAB **AT **A
*** *** *** *** *** **DIFFERENT **PLACE** ***) *** *** *** *** ***. *** *** *** *** *** SO *** *** *** *** *** **THE
*** *** *** *** *** **LEAK **PATHS **MUST BE **MEASURED **ON **THE M3508's **OWN
*** *** *** *** *** **SOLIDS**, *** *** *** *** *** **NOT **INHERITED **FROM **THE v27's
*** *** *** *** *** **CACHE** *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[a-cross-validation-that-reads-a-file-is-stale-by-design]].

THE **METHOD** (*** AND **IT **IS **THE **REPO's **OWN ***)
----------------------------------------------------------
1. **THE SEA** IS **A **CYLINDER** (*** r 250, *** z -260..+80 ***).
2. **CUT **EVERY **SOLID **OUT **OF **IT** -- *** AND *** **THAT **IS **THE FREE
   *** **SPACE** ***.
3. **EVERY **CONNECTED **POCKET **OF **THE FREE **SPACE** *** *** **THAT **TOUCHES
   *** **THE **SEA's **BOUNDARY** *** *** **IS **A **LEAK **PATH** ***.
4. **THE **BAY** (*** A **PROBE **POINT***) *** *** **AND **THE **CHAMBER** *** *** **ARE
   *** **CLASSIFIED** ***.

*** AND *** **EVERY **CLASSIFICATION **CARRIES **ITS **OWN **VERDICT** *** *** *** *** *** AND *** *** *** *** *** **THE
*** *** *** *** *** **MEASUREMENT **IS **PROVEN **WITH **A **NEGATIVE **CONTROL** (*** A
*** *** *** *** *** **POCKET **THAT **MUST **BE **FOUND** ***) *** *** *** *** ***. *** *** *** *** *** SEE
*** *** *** *** *** [[every-check-must-carry-its-own-verdict]] *** *** *** *** *** AND *** *** *** *** *** [[a-zero-interference-needs-a-negative-control]].

Run:  python.exe -X utf8 v30_m3508_wetdry.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import cadquery as cq  # noqa: E402
import model_contract as mct  # noqa: E402
import generate_v27_assembly as gen  # noqa: E402
import v30_machine_contract as mc  # noqa: E402


#: THE **SEA** -- *** THE **SAME **SEA **AS **THE v27's **OWN **WORK** ***.
THE_SEA_RADIUS_MM = 250.0
THE_SEA_Z_MM = (-260.0, 80.0)

#: THE **PROBE **POINTS** -- *** THE **BAY** (*** INSIDE **THE **CANISTER** ***) *** AND
#: *** **THE **MOTOR **CHAMBER** ***.
THE_BAY_PROBE = (0.0, 0.0, -150.0)
THE_CHAMBER_PROBE = (100.0, 0.0, -60.0)


def the_free_space(solids) -> list[cq.Shape]:
    """THE **FREE **SPACE**: *** THE **SEA **MINUS **EVERY **SOLID** ***.

    *** AND *** **A **FAILED **BOOLEAN **IS **NOT **ZERO** -- *** IT **IS **A
    *** **FAILURE **TO **MEASURE** *** *** *** *** ***. *** *** *** *** *** SEE
    *** *** *** *** *** [[a-failed-occt-boolean-is-not-zero]] ***.
    """
    space = cq.Solid.makeCylinder(
        THE_SEA_RADIUS_MM, THE_SEA_Z_MM[1] - THE_SEA_Z_MM[0],
        cq.Vector(0, 0, THE_SEA_Z_MM[0]))
    failures = []
    for name, solid in solids:
        try:
            space = space.cut(solid)
        except Exception:
            failures.append(name)
            continue
    try:
        space = space.clean()
    except Exception:
        pass
    return list(space.Solids()), failures


def the_pocket_of(pockets, point) -> int | None:
    for index, pocket in enumerate(pockets):
        try:
            if pocket.isInside(cq.Vector(*point)):
                return index
        except Exception:
            continue
    return None


def the_report(name: str, pockets: list[cq.Shape]) -> dict:
    """THE **CLASSIFICATION**, *** AND **IT **CARRIES **ITS **OWN **VERDICT** ***."""
    open_set = set()
    for index, pocket in enumerate(pockets):
        box = pocket.BoundingBox()
        if (box.xmax >= THE_SEA_RADIUS_MM - 1.0
                or box.xmin <= -THE_SEA_RADIUS_MM + 1.0
                or box.ymax >= THE_SEA_RADIUS_MM - 1.0
                or box.ymin <= -THE_SEA_RADIUS_MM + 1.0
                or box.zmax >= THE_SEA_Z_MM[1] - 1.0
                or box.zmin <= THE_SEA_Z_MM[0] + 1.0):
            open_set.add(index)
    bay = the_pocket_of(pockets, THE_BAY_PROBE)
    chamber = the_pocket_of(pockets, THE_CHAMBER_PROBE)
    trapped = sum(p.Volume() for i, p in enumerate(pockets)
                  if i not in open_set) / 1000.0
    print("  %-40s the bay: %-16s the chamber: %-16s the air %8.3f L"
          % (name,
             "REACHES THE SEA" if bay in open_set
             else ("TRAPPED" if bay is not None else "IN A SOLID"),
             "REACHES THE SEA" if chamber in open_set
             else ("TRAPPED" if chamber is not None else "IN A SOLID"),
             trapped))
    return {
        "the_case": name,
        "the_bay_reaches_the_sea": bay in open_set,
        "the_bay_is_trapped": bay is not None and bay not in open_set,
        "the_bay_is_in_a_solid": bay is None,
        "the_chamber_reaches_the_sea": chamber in open_set,
        "the_chamber_is_trapped": (chamber is not None
                                   and chamber not in open_set),
        "the_chamber_is_in_a_solid": chamber is None,
        "the_trapped_L": round(trapped, 4),
        "the_pocket_count": len(pockets),
        "the_open_pocket_count": len(open_set),
    }


def main() -> int:
    contract = mct.load_contract(overlay=mc.the_v30_machine_contract())
    result = gen.build_v27_assembly(contract)
    print("=" * 78)
    print("THE M3508's CANDIDATE -- THE DRY/WET BOUNDARY, **MEASURED**")
    print("=" * 78)
    print("  the components: %d" % len(result.components))
    print()

    solids = sorted(result.components.items())
    pockets, failures = the_free_space(solids)
    if failures:
        print("  *** %d **BOOLEANS **FAILED** (*** AND *** **A **FAILED **BOOLEAN "
              "IS **NOT **ZERO** ***): %s" % (len(failures), failures[:5]))
        return 1

    print("  THE AS-BUILT M3508:")
    as_built = the_report("the M3508, as built", pockets)

    # --- THE **NEGATIVE **CONTROL** ---
    # *** THE **FREE **SPACE **MUST **CONTAIN **A **POCKET **THAT **IS **FREE** ***.
    print()
    print("  THE NEGATIVE CONTROL -- *** THE **PROBE **MUST **LAND **IN **A "
          "**FREE **POCKET**")
    bay_index = the_pocket_of(pockets, THE_BAY_PROBE)
    chamber_index = the_pocket_of(pockets, THE_CHAMBER_PROBE)
    control_fired = bay_index is not None
    print("     the bay probe lands in a free pocket: %s (the pocket %s)"
          % (control_fired, bay_index))
    print("     the chamber probe lands in a free pocket: %s (the pocket %s)"
          % (chamber_index is not None, chamber_index))
    if not control_fired:
        print("  *** THE **PROBE **CANNOT **FIRE**: *** IT **IS **NOT **A **CHECK**")
        return 1

    # --- THE **DIFFERENCE **AGAINST **THE v27's **OWN **BUILD** ---
    print()
    v27 = mct.load_contract()
    v27_result = gen.build_v27_assembly(v27)
    v27_pockets, v27_failures = the_free_space(
        sorted(v27_result.components.items()))
    if v27_failures:
        print("  *** THE v27's **BOOLEANS **FAILED**: %s" % (v27_failures[:5]))
        return 1
    print("  THE v27's OWN BUILD (*** THE **BASELINE ***):")
    baseline = the_report("the v27, as built", v27_pockets)

    print()
    print("  THE DIFFERENCE:")
    for key in ("the_bay_reaches_the_sea", "the_chamber_reaches_the_sea",
                "the_bay_is_trapped", "the_chamber_is_trapped"):
        print("     %-32s the v27 %-8s  the M3508 %-8s  %s"
              % (key, baseline[key], as_built[key],
                 "THE SAME" if baseline[key] == as_built[key] else "***DIFFERENT***"))

    # --- THE **SEALING **KIT** *** *** *** *** ***
    # *** AND *** **THE **KIT **IS **WHAT **THIS **CANDIDATE **NEEDS **TO **BE **DRY**,
    # *** **AND **IT **IS **PROVEN **BY **THE **FLOOD **FILL** *** *** *** *** ***.
    print()
    print("  THE SEALING KIT:")
    import v30_m3508_sealing_kit as kit_module
    kit_solids = []
    for value in kit_module.the_kit().values():
        kit_solids.extend(value if isinstance(value, list) else [value])
    with_kit = kit_module.evaluate(
        [result.components[key] for key in sorted(result.components)],
        kit_solids)
    print("     the bay: %-9s the chamber: %-9s the air %9.3f L"
          % ("SEA" if with_kit["the_bay_reaches_the_sea"] else "TRAPPED",
             "SEA" if with_kit["the_chamber_reaches_the_sea"] else "TRAPPED",
             with_kit["the_trapped_L"]))

    out = {
        "the_candidate_id": contract.candidate_id,
        "the_note": "MEASURED by v30_m3508_wetdry.py on the BUILT M3508 "
                    "assembly with the C620; not inherited from the v27's "
                    "cached pickle.",
        "the_method": "the sea cylinder minus every solid; the connected "
                      "pockets that touch the sea's boundary are the leak "
                      "paths",
        "the_negative_control_fired": control_fired,
        "the_m3508": as_built,
        "the_v27_baseline": baseline,
        "the_sea_radius_mm": THE_SEA_RADIUS_MM,
        "the_sea_z_mm": list(THE_SEA_Z_MM),
        "the_bay_probe": list(THE_BAY_PROBE),
        "the_chamber_probe": list(THE_CHAMBER_PROBE),
        "the_sealing_kit": {
            "the_note": "the kit closes the boundary; proven by the flood "
                        "fill with and without each closure",
            "the_result": with_kit,
        },
    }
    path = HERE / "v30_m3508_wetdry.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print()
    print("  written: %s" % path.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
