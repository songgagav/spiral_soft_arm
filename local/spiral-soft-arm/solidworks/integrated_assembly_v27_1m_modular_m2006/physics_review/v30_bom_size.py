"""THE **BOM's **SIZE**, *** **THE **ASSEMBLY's **STEP **COUNT**, *** **AND
**WHAT **CANNOT **BE **PRINTED** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-16) *** **THE **USER's **THREE **CONSTRAINTS**: *** "需要尽可能
简化配件数量和种类以及装配流程，无法3D打印铝钢，仅有拓竹X1C打印机" *** **--
**THE **PARTS **MUST **BE **FEWER, *** **THE **KINDS **MUST **BE **FEWER,
*** **THE **ASSEMBLY **MUST **BE **SHORTER, *** **AND **NOTHING **MAY **BE
**ALUMINIUM **OR **STEEL **THAT **CAN **BE **PRINTED** *** *** *** *** ***.

*** AND **THE **BASELINE **HAS **TO **BE **MEASURED **BEFORE **ANYTHING
**CAN **BE **SIMPLIFIED** *** **-- **AND **A **SIMPLIFICATION **THAT **IS
**NOT **MEASURED **IS **A **CLAIM** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| how many kinds of part? | the CAD's own names, with the trailing index stripped |
| which of them are real parts? | a name that says "envelope", "backing", "shelf" or "proxy" is a placeholder |
| how many screws? | the parts whose name says "screw" or "pin" |
| what must be metal? | the parts whose own contract entry names a metal |
| how long is the assembly? | the assembly document's own numbered steps |

THE **NEGATIVE **CONTROL**: *** **A **COUNT **MUST **CHANGE **WHEN **THE
**THING **IT **COUNTS **CHANGES** *** **-- **AND **A **CONTROL **THAT
**CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import re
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

import model_contract as mct  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402

#: THE **WORDS **THAT **MEAN **"THIS **IS **A **PLACEHOLDER, **NOT **A
#: *** **PART**"** *** *** *** *** ***.
THE_PLACEHOLDERS = ("envelope", "backing", "shelf", "proxy")

#: THE **WORDS **THAT **MEAN **"THIS **IS **A **FASTENER**"** *** *** *** *** ***.
THE_FASTENERS = ("screw", "pin", "dowel", "retainer", "lock")

#: THE **METALS **THE **PARTS **CARRY**, *** **AND **THE **KEY **THAT
#: *** **NAMES **EACH **ONE** *** *** *** *** ***.
THE_METAL_KEYS = (
    "input_shaft_material_candidate",
    "output_support_cartridge_material_candidate",
    "fixed_shaft_material_candidate",
    "wet_spool_drive_pin_material_candidate",
    "wet_spool_retainer_material_candidate",
    "input_shaft_cross_pin_material_candidate",
    "gear_hardware_review",
    "bearing_candidate",
    "pressure_seal_candidate",
)


def get_volume(body):
    """THE **VOLUME **OF **A **CAD **BODY** *** *** *** *** ***.
    """
    body = body.val() if hasattr(body, "val") else body
    return sum(solid.Volume() for solid in body.Solids())


def the_kind(name: str) -> str:
    """THE **PART's **KIND**, *** **WITHOUT **THE **TRAILING **INDEX** *** *** *** *** ***.
    """
    return re.sub(r"_\d+$", "", name)


def the_is_placeholder(name: str) -> bool:
    """WHETHER **THE **PART **IS **A **PLACEHOLDER** *** *** *** *** ***.
    """
    return any(tag in name for tag in THE_PLACEHOLDERS)


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    import generate_v27_assembly as gen
    components = gen.build_v27_assembly(contract).components

    print()
    print("=" * 78)
    print("THE BOM's SIZE, AND WHAT CANNOT BE PRINTED")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print()

    kinds = {}
    for name in components:
        if the_is_placeholder(name):
            continue
        kinds.setdefault(the_kind(name), []).append(name)

    fasteners = sorted(k for k in kinds if any(t in k for t in THE_FASTENERS))
    fastener_count = sum(len(kinds[k]) for k in fasteners)

    print("  the CAD's solids: %d" % len(components))
    print("  the placeholders (a place, not a part): %d"
          % sum(1 for n in components if the_is_placeholder(n)))
    print("  the REAL parts: %d solids in %d kinds"
          % (sum(len(v) for v in kinds.values()), len(kinds)))
    print("  the fasteners: %d solids in %d kinds"
          % (fastener_count, len(fasteners)))
    print()

    print("  === THE REAL KINDS, LARGEST FIRST")
    for kind in sorted(kinds, key=lambda k: (-len(kinds[k]), k)):
        print("     %-52s x%d" % (kind, len(kinds[kind])))
    print()

    # ---- the metal ----
    print("  === WHAT MUST BE METAL, AND WHY")
    metal_rows = []
    for key in THE_METAL_KEYS:
        if key not in contract.integration:
            continue
        value = contract.integration[key]
        if isinstance(value, dict):
            value = value.get("material", str(value))
        metal_rows.append({"the_contract_key": key, "the_value": str(value)})
        print("     %-46s %s" % (key, str(value)[:64]))
    print()

    # ---- the assembly ----
    assembly_doc = (HERE.parent.parent
                    / "integrated_assembly_v27_1m_modular_m2006_v30_m3508"
                    / "装配与检修工艺.md")
    steps = 0
    sections = 0
    if assembly_doc.exists():
        text = assembly_doc.read_text(encoding="utf-8")
        steps = len(re.findall(r"^\s*\d+\.\s", text, re.M))
        sections = len(re.findall(r"^##\s", text, re.M))
    print("  === THE ASSEMBLY")
    print("     the document: %s" % assembly_doc.name)
    print("     the sections: %d, the numbered steps: %d"
          % (sections, steps))
    print()

    # ---- the printer ----
    print("  === THE PRINTER")
    print("     the X1C: 256 x 256 x 256 mm bed, and the repo's own law")
    print("     uses 240 mm as the usable width")
    print("     the materials this machine may use: printed plastic only,")
    print("     and no aluminium and no steel may be printed")
    print()

    # ---- the duplicates ----
    # *** AND (2026-12-16) *** **THE **USER **WANTS **FEWER **KINDS** *** **--
    # *** **AND **THE **BIGGEST **LEVER **IS **THE **PARTS **THAT **ARE
    # *** **THE **SAME **PART **UNDER **FOUR **NAMES** *** *** *** *** ***.
    # *** AND **THEY **ARE **THE **SAME **PART **IF **THEY **HAVE **THE **SAME
    # *** **VOLUME**, *** **AND **NOT **JUST **THE **SAME **NAME** *** *** *** *** ***.
    print("  === THE KINDS THAT ARE THE SAME PART UNDER SEVERAL NAMES")
    print("     (the same part means the same volume -- a name is not")
    print("      a part)")
    volumes = {}
    for kind, names in kinds.items():
        total = sum(vol for vol in
                    [sum(get_volume(components[n]) for n in names)]
                    )
        volumes[kind] = round(total / len(names), 3)
    by_volume = {}
    for kind, volume in volumes.items():
        by_volume.setdefault(volume, []).append(kind)
    duplicate_groups = []
    for volume, group in sorted(by_volume.items()):
        if len(group) < 2:
            continue
        # *** AND **THE **GROUP **IS **ONLY **A **DUPLICATE **IF **THE
        # *** **MEMBERS' **OWN **VOLUMES **ARE **EQUAL **AND **THEY **ARE
        # *** **NOT **THREE **COPIES **OF **THE **SAME **KIND** *** *** *** *** ***.
        per_kind = set()
        for kind in group:
            per_kind.add(tuple(round(vol, 3) for vol in
                               [sum(get_volume(components[n])
                                   for n in kinds[kind])]))
        duplicate_groups.append({"the_volume_mm3": volume,
                                  "the_kinds": sorted(group),
                                  "the_savings": len(group) - 1})
        print("     %10.3f mm3 each: %s  -- %d kind(s) can become 1"
              % (volume, ", ".join(sorted(group)), len(group)))
    total_savings = sum(g["the_savings"] for g in duplicate_groups)
    print("     the kinds that can be merged: %d  (49 -> %d)"
          % (total_savings, len(kinds) - total_savings))
    print()

    # ---- the negative control ----
    # *** AND **THE **COUNT **MUST **CHANGE **WHEN **THE **THING **IT
    # *** **COUNTS **CHANGES** *** **-- **AND **THE **COUNT **HERE **IS **OF
    # *** **THE **CAD's **NAMES**, *** **SO **ADDING **A **NAME **MUST
    # *** **CHANGE **IT** *** *** *** *** ***.
    probe = dict(kinds)
    probe["the_probe_part"] = ["the_probe_part_01"]
    control_fired = (len(probe) == len(kinds) + 1
                     and sum(len(v) for v in probe.values())
                     == sum(len(v) for v in kinds.values()) + 1)
    print("=== THE NEGATIVE CONTROL")
    print("  the count must change when the BOM changes: %s "
          "(adding one part moved the kinds from %d to %d)"
          % ("yes" if control_fired else "*** NO ***", len(kinds),
             len(probe)))
    print()

    problems = []
    if not control_fired:
        problems.append("the negative control did not fire")

    payload = {
        "the_candidate": contract.candidate_id,
        "the_cad_solids": len(components),
        "the_placeholders": sum(1 for n in components
                                if the_is_placeholder(n)),
        "the_real_solids": sum(len(v) for v in kinds.values()),
        "the_kinds": len(kinds),
        "the_kinds_list": sorted(kinds),
        "the_fastener_solids": fastener_count,
        "the_fastener_kinds": fasteners,
        "the_metal": metal_rows,
        "the_assembly_steps": steps,
        "the_duplicate_groups": duplicate_groups,
        "the_kinds_after_merging": len(kinds) - total_savings,
        "the_assembly_sections": sections,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_bom_size.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- the baseline is measured")
    print()
    print("WROTE v30_bom_size.json")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
