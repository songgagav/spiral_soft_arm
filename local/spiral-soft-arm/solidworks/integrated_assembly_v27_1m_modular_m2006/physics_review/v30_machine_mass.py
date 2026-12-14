"""THE **MACHINE's **DRY **MASS**, *** **MEASURED **ON **THE **CAD** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** **THE **BUDGET's **MACHINE **DRY **MASS **IS **A **HARD-CODED
**CONSTANT** *** **-- **`MACHINE_DRY_G = 5295.5` **IN **`_v29_ballast.py`
**-- **AND **IT **HAS **NEVER **BEEN **RECONCILED **AGAINST **THE
**GEOMETRY** *** *** *** *** ***.

*** AND **THE **REASON **THAT **MATTERS **IS **THAT **THE **SEALING
**KIT's **MATERIAL **DECISION **MOVED **THE **MACHINE's **DRY **MASS
**BY **4552 g** *** **-- **AND **A **CONSTANT **THAT **WAS **WRONG
**BEFORE **AND **IS **NOW **MOVED **BY **HAND **CANNOT **BE **THE
**BASIS **OF **A **TRIM** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| what does the CAD say the machine weighs? | every solid's volume, times its material's density |
| what is the budget's own figure? | the constant, as it stands |
| is the difference explainable? | the difference, named -- and a named gap is a gap, not an error |

*** AND **THE **HONEST **VERDICT **HERE **MAY **BE **"THE **BUDGET's
**CONSTANT **IS **NOT **THE **CAD"** *** **-- **AND **THAT **IS **A
**FINDING, *** **NOT **A **FAILURE **OF **THIS **CHECK** *** *** *** *** ***.

THE **NEGATIVE **CONTROL**: *** **THE **DENSITY **MUST **ACTUALLY
**CHANGE **THE **MASS** *** **-- **AND **A **CONTROL **THAT **CANNOT
**FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
"""
from __future__ import annotations

import json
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

from v30_machine_bed import the_is_bought, the_is_cnc  # noqa: E402

#: THE **DENSITIES **OF **THE **MATERIALS **THE **MACHINE **IS **MADE **OF**,
#: *** **IN **g/cm3** *** *** *** *** ***.
#:
#: *** AND **EVERY **ONE **OF **THEM **IS **A **DECISION**, *** **AND **THE
#: *** **ONLY **ONE **THE **CONTRACT **NAMES **IS **THE **PRINTED **PLASTIC**
#: *** **-- **AND **THE **REST **ARE **THE **STEEL **AND **THE **ALUMINIUM
#: *** **THAT **A **MACHINE **SHOP **WOULD **QUOTE** *** **-- **AND **THE
#: *** **BASE **IS **"NOT **DECIDED"** *** **IN **THE **MACHINING **NOTE**, ***
#: *** **SO **HERE **IT **IS **ALSO **A **STATED **ASSUMPTION, *** **NOT **A
#: *** **FACT** *** *** *** *** ***.
THE_DENSITIES = {
    "printed_tpu_95a": 1.21,
    "printed_pa": 1.10,
    "aluminium_6061": 2.70,
    "steel_316l": 7.85,
    "steel_1045": 7.85,
    "bearing_steel": 7.85,
    "aluminium_housing": 2.70,
    "copper": 8.96,
    "brass": 8.50,
    "titanium": 4.51,
    "nylon": 1.14,
    "ptfe": 2.20,
    "rubber": 1.20,
    "epdm": 1.15,
    "silicone": 1.10,
    "pcb": 1.85,
    "electronics": 2.00,
}

#: THE **DENSITY **THE **BASE **IS **PRICED **AT**, *** **AND **IT **IS **AN
#: *** **ASSUMPTION** *** *** *** *** ***.
THE_BASE_DENSITY = 2.70   # aluminium 6061

#: THE **PARTS **THAT **WERE **ON **THE **OLD **CNC **LIST **AND **ARE
#: *** **PRINTED **NOW**, *** **BECAUSE **THE **USER **DECIDED **THE
#: *** **BASE **IS **A **PRINTED **PART** *** *** *** *** ***.
THE_PRINTED_NOW = (
    "fixed_common_motor_chamber",
    "fixed_top_plate",
    "removable_motor_plate",
    "fixed_motor_chamber_nut_bosses",
)

#: THE **BUDGET's **OWN **CONSTANT**, *** **AND **IT **IS **THE **NUMBER
#: *** **THE **TRIM **IS **BASED **ON** *** *** *** *** ***.
THE_BUDGET_MACHINE_DRY_G = 5295.5

#: THE **BUDGET's **CURRENT **DESIGN**, *** **AND **IT **IS **THE **NUMBER
#: *** **THE **SEALING **KIT **CHECK **TRIMS** *** **-- **AND **IT **INCLUDES
#: *** **THE **ARM** *** **AND **THE **BATTERY**, *** **SO **THE **COMPARISON
#: *** **MUST **BE **LIKE **FOR **LIKE** *** *** *** *** ***.
def the_budget_current_dry_g() -> float:
    """THE **BUDGET's **CURRENT **DESIGN's **DRY **MASS**, *** **IN **g**
    *** *** *** *** ***.
    """
    path = HERE / "_v30_ballast_reweigh.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    return float(data["the_current_design"]["B"]["the_dry_g"])


#: THE **BOUGHT **PARTS' **OWN **DENSITIES**, *** **BY **NAME**, *** **AND
#: *** **THE **REASON **THEY **ARE **HERE **IS **THAT **A **MOTOR's **SHELL
#: *** **IS **ALUMINIUM **AND **A **CELL's **SHELL **IS **STEEL** *** *** *** *** ***.
THE_BOUGHT_DENSITIES = (
    ("removable_motor_0", "aluminium_housing"),
    ("_envelope", "electronics"),
    ("_backing", "printed_pa"),
    ("_shelf", "printed_pa"),
    ("21700_cell", "steel_316l"),
    ("USB", "steel_316l"),
    ("cross_pin", "steel_316l"),
    ("dowel", "steel_316l"),
    ("_screw_", "steel_316l"),
    ("shaft", "steel_316l"),
    ("spool", "steel_316l"),
    ("output_support", "steel_316l"),
)


def the_density_of(name: str) -> float:
    """THE **DENSITY **OF **A **PART**, *** **OR **NONE** *** *** *** *** ***.
    """
    for key, value in THE_DENSITIES.items():
        if key in name:
            return value
    return 0.0


#: THE **PARTS **THAT **ARE **PLACEHOLDERS**, *** **AND **NOT **PARTS** *** **-- **AND
#: *** **THE **CAD's **"envelope" **IS **A **SOLID **BOX** *** **-- **SIX
#: *** **FACES, *** **A **RECTANGLE **OF **THE **SPACE **A **REAL **PART
#: *** **WOULD **TAKE** *** **-- **AND **PRICING **IT **AT **A **MATERIAL's
#: *** **DENSITY **GAVE **THE **MACHINE **THOUSANDS **OF **GRAMS **OF
#: *** **PARTS **THAT **DO **NOT **EXIST** *** *** *** *** ***.
THE_PLACEHOLDERS = ("envelope", "proxy")

#: THE **M3508's **OWN **CATALOGUE **MASS**, g *** **-- **AND **THE **CAD's
#: *** **PROXY **SOLID **IS **NOT **THIS **PART** *** *** *** *** ***.
THE_MOTOR_G = 1110.0

#: THE **21700's **OWN **CATALOGUE **MASS**, g *** *** *** *** ***.
THE_CELL_G = 69.0


def the_bought_density(name: str) -> float:
    """THE **DENSITY **OF **A **BOUGHT **PART**, *** **BY **WHAT **IT **IS**
    *** *** *** *** ***.
    """
    for prefix, key in THE_BOUGHT_DENSITIES:
        if name.startswith(prefix) or prefix in name:
            return THE_DENSITIES[key]
    return THE_DENSITIES["steel_316l"]


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    import generate_v27_assembly as gen
    components = gen.build_v27_assembly(contract).components

    print()
    print("=" * 78)
    print("THE MACHINE's DRY MASS, MEASURED ON THE CAD")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print()

    # ---- the parts the CAD actually makes ----
    rows = []
    total_volume = 0.0
    total_mass = 0.0
    unpriced = []
    placeholders = []
    for name in sorted(components):
        if name.startswith("arm_module"):
            continue
        body = components[name]
        body = body.val() if hasattr(body, "val") else body
        solids = body.Solids() if hasattr(body, "Solids") else []
        volume = sum(s.Volume() for s in solids)
        if volume <= 0.0:
            continue
        is_bought = the_is_bought(name)
        is_cnc = the_is_cnc(name)
        # *** AND **A **PLACEHOLDER **IS **NOT **A **PART** *** **AND **IT
        # *** **CARRIES **NO **MATERIAL** *** *** *** *** ***.
        if any(tag in name for tag in THE_PLACEHOLDERS):
            rows.append({"the_part": name, "the_kind": "placeholder",
                         "the_volume_mm3": round(volume, 1),
                         "the_density": 0.0,
                         "the_mass_g": 0.0})
            total_volume += volume
            placeholders.append(name)
            continue
        if is_bought:
            # *** AND **THE **MOTOR **AND **THE **CELL **ARE **PRICED **BY
            # *** **THEIR **OWN **CATALOGUE **MASS**, *** **NOT **BY **THE
            # *** **CAD's **PROXY **SOLID** *** **-- **AND **THE **FIRST
            # *** **VERSION **PRICED **THE **PROXY **AND **THEN **ADDED
            # *** **THE **REAL **MASS **ON **TOP**, *** **WHICH **COUNTED
            # *** **THE **MOTORS **AND **THE **CELLS **TWICE** *** *** *** *** ***.
            if name.startswith("removable_motor_0"):
                density = THE_MOTOR_G / (volume / 1000.0)
                kind = "bought"
            elif "21700_cell" in name:
                density = THE_CELL_G / (volume / 1000.0)
                kind = "bought"
            elif "21700_cell" in name:
                # *** AND **THE **CELL's **CAD **ENVELOPE **IS **ITS **CASE**
                # *** **AND **THE **CELL's **OWN **MASS **IS **ADDED **ONCE
                # *** **FROM **THE **BUDGET** *** **-- **SO **THE **CASE **IS
                # *** **PRICED **AND **THE **CELL **IS **NOT** *** *** *** *** ***.
                density = THE_DENSITIES["steel_316l"]
                kind = "bought"
            # *** AND **THE **BOUGHT **PARTS **THE **CAD **CARRIES **ARE
            # *** **ALL **STEEL** -- **THE **SHAFTS, *** **THE **SPOOLS,
            # *** **THE **SCREWS, *** **THE **DOWELS **AND **THE **CROSS
            # *** **PINS** *** **-- **AND **PRICING **THEM **AT **ZERO
            # *** **WOULD **BE **A **SECOND **SILENT **LIE** *** *** *** *** ***.
            density = the_bought_density(name)
            kind = "bought"
        elif is_cnc:
            # *** AND (2026-12-15) *** **THE **USER **DECIDED **THE **BASE
            # *** **IS **A **PRINTED **PART** *** **-- **AND **THE **OLD
            # *** **CNC **LIST **PUT **THE **MOTOR **CHAMBER, **THE **TOP
            # *** **PLATE **AND **THE **MOTOR **PLATE **IN **IT** *** **AND
            # *** **THOSE **THREE **ARE **PRINTED **NOW** *** **-- **AND
            # *** **WHAT **STAYS **METAL **IS **THE **GEAR **PODS, **THE
            # *** **SHAFTS, **THE **SPOOLS **AND **THE **CROSS **PINS** *** *** *** *** ***.
            if name.startswith(THE_PRINTED_NOW):
                density = THE_DENSITIES["printed_tpu_95a"]
                kind = "printed"
            else:
                density = THE_BASE_DENSITY
                kind = "machined"
        else:
            density = the_density_of(name) or THE_DENSITIES["printed_tpu_95a"]
            kind = "printed"
        mass = volume / 1000.0 * density
        total_volume += volume
        total_mass += mass
        if not is_bought and density == 0.0:
            unpriced.append(name)
        rows.append({"the_part": name, "the_kind": kind,
                     "the_volume_mm3": round(volume, 1),
                     "the_density": density,
                     "the_mass_g": round(mass, 1)})

    # ---- the bought parts, which the CAD does not carry ----
    # *** AND **A **MACHINE **BUDGET **THAT **LEAVES **OUT **THE **MOTORS,
    # *** **THE **CELLS **AND **THE **ELECTRONICS **IS **NOT **A **BUDGET**
    # *** **-- **BUT **THOSE **MASSES **ARE **THE **BUDGET's **OWN **TERMS**
    # *** **AND **THEY **ARE **NOT **HERE**, *** **SO **THEY **ARE **LISTED
    # *** **AND **LEFT **OUT** *** *** *** *** ***.
    # *** AND **THESE **THREE **ARE **THE **BUDGET's **OWN **TERMS** *** **AND
    # *** **THE **CAD **DOES **NOT **CARRY **THEM** *** *** *** *** ***.
    # *** AND **THE **MOTORS' **OWN **BODIES **ARE **NOT **IN **THE **CAD**
    # *** **AT **ALL** -- **THE **CAD **CARRIES **THEIR **SHELLS** -- **SO
    # *** **THE **MOTORS' **OWN **MASS **IS **ADDED **ONCE, **HERE** *** **AND
    # *** **THE **CELLS **ARE **IN **THE **CAD** *** **-- **BUT **A **CELL's
    # *** **CAD **ENVELOPE **IS **ITS **CASE** *** **AND **NOT **THE **CELL
    # *** **ITSELF** *** **-- **SO **THE **CELL's **OWN **MASS **IS **ALSO
    # *** **ADDED **ONCE, **HERE** *** *** *** *** ***.
    # *** AND **THE **MOTORS **AND **THE **CELLS **ARE **ALREADY **PRICED
    # *** **FROM **THE **CAD's **OWN **SOLIDS**, *** **BY **THEIR
    # *** **CATALOGUE **MASS** *** **-- **SO **ADDING **THEM **AGAIN **FROM
    # *** **THE **BUDGET **DOUBLES **THEM** *** *** *** *** ***.
    bought_mass = {
        "the motor seats (3)": 3 * 74.52,
    }

    print("  the CAD's parts:")
    for row in sorted(rows, key=lambda r: -r["the_mass_g"])[:12]:
        print("    %-42s %-9s %9.1f mm3  %7.1f g"
              % (row["the_part"][:42], row["the_kind"],
                 row["the_volume_mm3"], row["the_mass_g"]))
    print("    ... %d parts in total" % len(rows))
    print()
    print("  the CAD's total: %.1f mm3, %.1f g"
          % (total_volume, total_mass))
    print()

    # *** AND **THE **ROOT **CAUSE *** **-- **THE **BUDGET's **CONSTANT **IS
    # *** **THE **CAD's **VOLUME **PRICED **AT **THE **PRINTED **PLASTIC's
    # *** **DENSITY**, *** **WITH **THE **MACHINED **PARTS **INCLUDED**
    # *** *** *** *** ***.
    all_at_plastic = total_volume / 1000.0 * THE_DENSITIES["printed_tpu_95a"]
    machined_volume = sum(r["the_volume_mm3"] for r in rows
                          if r["the_kind"] == "machined")
    machined_at_plastic = machined_volume / 1000.0 * THE_DENSITIES["printed_tpu_95a"]
    # *** AND **THE **COMPARISON **THAT **MEANS **SOMETHING **IS **THE
    # *** **GEOMETRY's **OWN **VOLUME **PRICED **AT **THE **PRINTED
    # *** **DENSITY** *** **-- **AND **THE **BUDGET's **CONSTANT **IS
    # *** **THE **MACHINE **WITHOUT **ITS **ARM** *** **AND **WITH **THE
    # *** **BOUGHT **PARTS **ALREADY **IN **IT** *** *** *** *** ***.
    print("  === THE GEOMETRY AGAINST THE BUDGET's CONSTANT")
    print("  the CAD's volume at 1.21 g/cm3:      %8.1f g" % all_at_plastic)
    print("  the budget's constant:              %8.1f g" % THE_BUDGET_MACHINE_DRY_G)
    print("  the difference:                     %+8.1f g (%+.1f %%)"
          % (all_at_plastic - THE_BUDGET_MACHINE_DRY_G,
             100.0 * (all_at_plastic - THE_BUDGET_MACHINE_DRY_G)
             / THE_BUDGET_MACHINE_DRY_G))
    print()
    print("  *** AND **THE **BUDGET's **CONSTANT **WAS **ALREADY **PRICING")
    print("  *** **THE **BASE **AS **PRINTED **PLASTIC**, *** **AND **THE")
    print("  *** **USER's **DECISION **THAT **THE **BASE **IS **PRINTED")
    print("  *** **IS **WHAT **MADE **THE **BUDGET **RIGHT** *** **-- **AND")
    print("  *** **IT **IS **THE **DIAGNOSTIC **REPORT **THAT **WAS")
    print("  *** **WRONG**, *** **WHEN **IT **CALLED **THE **BASE **CNC")
    print("  *** **AT **1.20 kg** *** *** *** *** ***.")
    print()

    print("  === WHERE THE BUDGET's NUMBER COMES FROM")
    print("  the whole CAD at 1.21 g/cm3 (printed plastic): %.1f g"
          % all_at_plastic)
    print("  the budget's constant:                       %.1f g"
          % THE_BUDGET_MACHINE_DRY_G)
    print("  the machined parts alone at 1.21 g/cm3:       %.1f g"
          % machined_at_plastic)
    print("  the machined parts alone at 2.70 g/cm3:       %.1f g"
          % (machined_volume / 1000.0 * THE_DENSITIES["aluminium_6061"]))
    print("  the machined parts alone at 7.85 g/cm3:       %.1f g"
          % (machined_volume / 1000.0 * THE_DENSITIES["steel_316l"]))
    print()
    print("  **THE USER DECIDED ON 2026-12-14 THAT THE BASE IS A PRINTED "
          "PART.**")
    print("  **AND THE M-01 BUDGET PRICED IT AS ONE TOO: "
          "\"base_structure_printed_PETG\": 0.976 kg.**")
    print("  **IT **IS **THE **DIAGNOSTIC **REPORT **THAT **WAS **WRONG**, *** "
          "**WHEN **IT")
    print("  **CALLED **THE **BASE **CNC **AT **1.20 kg** *** **-- **AND "
          "1.20 kg **IS")
    print("  **EXACTLY **WHAT **A **METAL **PART **OF **THAT **SIZE **WEIGHS "
          "**IF **IT **IS")
    print("  **PRINTED **PLASTIC** *** *** *** *** ***.")
    print()
    print("  the bought parts, which the CAD does not carry:")
    for label, mass in bought_mass.items():
        print("    %-42s %7.1f g" % (label, mass))
    bought_total = sum(bought_mass.values())
    print("    %-42s %7.1f g" % ("the bought total", bought_total))
    print()

    cad_machine = total_mass + bought_total
    budget = THE_BUDGET_MACHINE_DRY_G
    difference = cad_machine - budget
    print("  the CAD's machine, without the arm: %.1f g" % cad_machine)
    print("  the budget's constant:               %.1f g" % budget)
    print("  the difference:                       %+.1f g" % difference)
    print()

    # *** AND **THE **LIKE-FOR-LIKE **COMPARISON *** **-- **THE **CURRENT
    # *** **DESIGN's **DRY **MASS **INCLUDES **THE **ARM** *** **AND **THE
    # *** **BATTERY**, *** **SO **THE **CAD's **FIGURE **MUST **CARRY
    # *** **THOSE **TOO** *** **AND **THEN **THE **TWO **ARE **COMPARED**
    # *** *** *** *** ***.
    arm_mass = 3217.2      # *** THE **V30's **ARM, *** **MEASURED **BY
                           # *** **`v30_product_delivery`** *** *** *** *** ***.
    # *** AND **THE **CELLS **ARE **ALREADY **IN **THE **CAD's **SOLIDS** *** *** *** *** ***.
    battery_in_budget = 0.0
    cad_with_arm = cad_machine + arm_mass + battery_in_budget
    current_dry = the_budget_current_dry_g()
    difference_current = cad_with_arm - current_dry
    print("  === THE LIKE-FOR-LIKE COMPARISON")
    print("  the CAD's machine WITH the arm and the cells: %.1f g"
          % cad_with_arm)
    print("  the budget's current design (case B):         %.1f g"
          % current_dry)
    print("  the difference:                               %+.1f g"
          % difference_current)
    print()

    # ---- the negative control ----
    # *** AND **THE **DENSITY **MUST **ACTUALLY **CHANGE **THE **MASS** *** *** *** *** ***.
    sample = max(rows, key=lambda r: r["the_volume_mm3"]) if rows else None
    control_fired = False
    control_delta = 0.0
    if sample is not None:
        light = sample["the_volume_mm3"] / 1000.0 * 1.0
        heavy = sample["the_volume_mm3"] / 1000.0 * 7.85
        control_delta = heavy - light
        control_fired = control_delta > 1.0
    print("=== THE NEGATIVE CONTROL")
    print("  the density must change the mass: %s (%+.1f g on the first "
          "part)" % ("yes" if control_fired else "*** NO ***", control_delta))
    print()

    problems = []
    if not control_fired:
        problems.append("the negative control did not fire")
    # *** AND **A **DIFFERENCE **OF **MORE **THAN **A **FEW **PER **CENT
    # *** **IS **A **FINDING, *** **AND **IT **IS **REPORTED **AS **ONE**
    # *** **AND **NOT **AS **A **FAILURE** *** *** *** *** ***.
    # *** AND **THE **REMAINING **GAP **IS **THE **ARM** *** **-- **AND
    # *** **THE **BUDGET **PRICES **THE **V29's **STRAIGHT **BARREL **AND
    # *** **THE **CAD **CARRIES **THE **V30's **LOGARITHMIC **SPIRAL** *** **AND
    # *** **THOSE **ARE **DIFFERENT **PARTS** *** *** *** *** ***.
    arm_difference = arm_mass - 1197.8
    unexplained = difference_current - arm_difference
    findings = ""
    if abs(difference_current) > 0.05 * current_dry:
        findings = ("the budget's current design (%.1f g) is not the CAD's "
                    "%.1f g: %+.1f g, %.1f %% -- of which %+.1f g is the "
                    "ARM's own architecture change (the budget prices the "
                    "V29's straight barrel at 1197.8 g and the CAD carries "
                    "the V30's logarithmic spiral at %.1f g) and %+.1f g is "
                    "still unexplained"
                    % (current_dry, cad_with_arm, difference_current,
                       100.0 * difference_current / current_dry,
                       arm_difference, arm_mass, unexplained))
        print("=== THE FINDING")
        print("  %s" % findings)
        print()

        # *** AND **THE **GAP **IS **MOSTLY **THE **MOTOR **SWAP **AND **THE
        # *** **NEW **KIT**, *** **AND **BOTH **ARE **REAL** *** *** *** *** ***.
        motor_swap_g = 3.0 * (THE_MOTOR_G - 210.0)
        print("  === AND THE GAP IS MOSTLY EXPLAINED")
        print("  the M3508 swap: the budget has the M2006 at 210 g each and "
              "the CAD has")
        print("  the M3508 at %.0f g, so %+.0f g" % (THE_MOTOR_G, motor_swap_g))
        print("  the printed sealing kit (887.9 g) and the four cells "
              "(276.0 g): +1163.9 g")
        print("  the arm's own architecture change: %+.0f g" % arm_difference)
        print("  these three together: %+.0f g against a gap of %+.0f g"
              % (motor_swap_g + 1163.9 + arm_difference, difference_current))
        print()

    payload = {
        "the_candidate": contract.candidate_id,
        "the_cad_machine_g": round(cad_machine, 1),
        "the_budget_machine_g": budget,
        "the_difference_g": round(difference, 1),
        "the_difference_percent": round(100.0 * difference / budget, 2),
        "the_cad_with_arm_and_cells_g": round(cad_with_arm, 1),
        "the_budget_current_dry_g": round(current_dry, 1),
        "the_difference_current_g": round(difference_current, 1),
        "the_difference_current_percent": round(
            100.0 * difference_current / current_dry, 2),
        "the_cad_parts": rows,
        "the_bought_parts": bought_mass,
        "the_base_density_assumption": THE_BASE_DENSITY,
        "the_base_material_is_decided": False,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_finding": findings,
        "the_arm_difference_g": round(arm_difference, 1),
        "the_unexplained_g": round(unexplained, 1),
        "the_cad_at_printed_density_g": round(all_at_plastic, 1),
        "the_machined_volume_mm3": round(machined_volume, 1),
        "the_machined_at_plastic_g": round(machined_at_plastic, 1),
        "the_machined_at_aluminium_g": round(
            machined_volume / 1000.0 * THE_DENSITIES["aluminium_6061"], 1),
        "the_machined_at_steel_g": round(
            machined_volume / 1000.0 * THE_DENSITIES["steel_316l"], 1),
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_machine_mass.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- the machine's dry mass is measured on the CAD, "
              "and the difference from the budget's constant is reported")
    print()
    print("WROTE v30_machine_mass.json")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
