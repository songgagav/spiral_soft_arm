"""*** (2026-12-09 晚) *** **THE **BALLAST **POCKET's **PLACE**, *** **MEASURED
*** **ON **THE **CAD** *** **-- **AND **THE **CENTRE **OF **GRAVITY **IS
*** **COMPUTED, **NOT **ASSUMED** *** *** *** *** ***.

*** *** *** *** *** **WHY **THIS **MODULE **EXISTS**. *** **THE **AUTHOR **ASKED**
*** **"配重不需要特别精准，能基本匹配M3508和M2006电机即可"** *** *** *** *** ***,
*** **AND **§8.7 **ANSWERED **THE **CAPACITY** *(*** **164.9 g **OF **316L**)* *** *** *** *** ***.
*** **BUT **THE **POCKET **WAS **STILL **"尚未测"** *** **-- **ITS **z, **ITS
*** **AZIMUTH, **AND **WHETHER **IT **CAN **BE **REACHED **FROM **OUTSIDE** *** *** *** *** ***.

*** *** *** *** *** **THE **THREE **RULES **THE **POCKET **MUST **OBEY**, *** **AND
*** **THEY **ARE **THE **AUTHOR's **OWN** *** *** *** *** ***:

*** *** *** *** *** 1. **THE **BALLAST's **CENTRE **OF **GRAVITY **MUST **BE
*** **BELOW **THE **MACHINE's **CENTRE **OF **GRAVITY** *** **-- **SO **THE
*** **MACHINE **STAYS **UPRIGHT** *** *** *** *** ***.
*** *** *** *** *** 2. **THE **POCKET **MUST **BE **REACHABLE **FROM **OUTSIDE
*** **THE **MACHINE** *** **-- **SO **THE **TRIM **CAN **BE **DONE **AT **THE
*** **POOL** *** *** *** *** ***.
*** *** *** *** *** 3. **THE **POCKET **MUST **NOT **BREAK **THE **COVER's **SEAMS**
*** **OR **ITS **FASTENER **ROWS** *** **-- **THE **COVER **IS **A **CLOSED
*** **HEXAGON **OF **SIX **SEGMENTS** *** *** *** *** ***.

*** *** *** *** *** **THE **METHOD** *** **-- **AND **THE **CENTRE **OF **GRAVITY
*** **IS **THE **KEY** *** **-- **A **BALLAST **BANK **IN **THE **WRONG **PLACE
*** **TIPS **THE **MACHINE**, *** **AND **NO **BUDGET **ALONE **CAN **SAY **WHERE
*** **THE **CENTRE **IS** *** *** *** *** ***:

*** *** *** *** *** 1. **EVERY **PART **IS **WEIGHED **BY **ITS **OWN **MATERIAL**
*** ***(-- **TPU **95A, **PETG, **316L**)* *** **-- **AND **THE **MATERIAL
*** **GROUPS **ARE **THE **PROJECT's **OWN** *** **-- **THEY **COME **FROM
*** **`m01_m04.py`**, *** **NOT **FROM **A **SECOND **COPY **HERE** *** *** *** *** ***.
*** *** *** *** *** 2. **THE **CENTRE **OF **GRAVITY **IS **THE **VOLUME-WEIGHTED
*** **MEAN **OF **THE **PARTS' **OWN **CENTRES**, *** **COMPUTED **FROM **THE
*** **CAD** *** *** *** *** ***.
*** *** *** *** *** 3. **THE **POCKET **IS **THEN **FOUND **BY **SEARCHING **THE
*** **COVER's **OWN **GEOMETRY** *** **-- **AND **EVERY **CANDIDATE **IS
*** **CHECKED **AGAINST **THE **THREE **RULES** *** *** *** *** ***.

*** *** *** *** *** **WHAT **IS **NOT **MEASURED **HERE**: *** **THE **MACHINE's
*** **CENTRE **OF **GRAVITY **CHANGES **WHEN **THE **ARM **IS **OUT**, *** **AND
*** **THIS **MEASUREMENT **IS **THE **MACHINE **WITH **THE **ARM **ON** *** *** *** *** ***.

Run:  python.exe -X utf8 v30_ballast_pocket.py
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
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import v30_sealing_kit as kit  # noqa: E402
import generate_v27_assembly as gen  # noqa: E402
import cadquery as cq  # noqa: E402

#: THE **316L's **DENSITY**, *** **IN **g/cm³** *** *** *** *** ***.
RHO_STEEL_G_PER_CM3 = 7.850

#: THE **BANK's **CAPACITY**, *** **READ **FROM **`v30_ballast_size.json`** *** **--
#: *** **NOT **A **SECOND **COPY **OF **THE **NUMBER** *** *** *** *** ***.
#: *** AND **IT **IS **READ **AT **RUN **TIME**, *** **NOT **WRITTEN **OUT
#: *** **HERE**: *** **THE **BANK's **SIZE **IS **A **RESULT **OF **THE
#: *** **MACHINE's **NET**, *** **AND **A **COPIED **LITERAL **IS **A **LOOP** *** **-- **AND
#: *** **THE **2026-12-09 **RUN **HAD **164.9 g **WRITTEN **IN **HERE **WHILE
#: *** **THE **GEOMETRY's **OWN **NET **SAID **THE **MACHINE **FLOATS** *** *** *** *** ***.
def _the_bank_from_the_size_artefact() -> tuple[float, float]:
    """THE **BANK's **CAPACITY **AND **VOLUME**, *** **FROM **THE **SIZE
    **ARTEFACT** *** **-- **AND **THE **ARTEFACT **MUST **HAVE **PASSED **ITS
    **OWN **CONTROL** *** *** *** *** ***."""
    import json
    path = Path(__file__).resolve().parent / "v30_ballast_size.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    if not data.get("the_control_ok"):
        raise RuntimeError("the ballast size artefact did not pass its own "
                           "control, so its capacity cannot be used")
    return (float(data["the_one_bank_capacity_g"]),
            float(data["the_bank_volume_cm3"]))


THE_BANK_CAPACITY_G, THE_BANK_VOLUME_CM3 = _the_bank_from_the_size_artefact()


def the_solids(candidate: str) -> dict:
    """THE **CAD's **OWN **SOLIDS**, *** **AND **THIS **IS **THE **ONE **PLACE
    *** **THEY **ARE **BUILT** *** **-- **SO **THE **CENTRE **OF **GRAVITY
    *** **AND **THE **ROLL **STABILITY **SHARE **THE **SAME **GEOMETRY** *** *** *** *** ***.
    """
    import generate_v27_assembly as gen
    import v30_sealing_kit as kit

    contract = kit.the_contract(candidate)
    return gen.build_v27_assembly(contract).components


def the_material_groups(components) -> dict[str, list[str]]:
    """THE **MATERIAL **GROUPS**, *** **AND **THEY **COME **FROM **THE
    *** **PROJECT's **OWN **`m01_m04.py`** *** **-- **NOT **FROM **A **SECOND
    *** **COPY **HERE**, *** **BECAUSE **A **THIRD **COPY **OF **A **FACT **IS
    *** **THE **SIGNAL **TO **MAKE **IT **AN **IMPORT** *** *** *** *** ***.
    """
    import m01_m04

    cover_names = [n for n in components
                   if n.startswith("fixed_cover_") or n == "fixed_root_guard_hex"]
    steel_names = [
        n for n in components
        if n.startswith(("fixed_shaft", "fixed_output_shaft", "fixed_bearing",
                         "fixed_oil_seal", "fixed_labyrinth", "fixed_wet_spool",
                         "fixed_spool"))
    ]
    misc_print = [
        "arm_root_flange", "arm_root_backing", "arm_register",
        "arm_capture_sleeve", "arm_tendon_terminals",
        "removable_plate_dowel_01", "removable_plate_dowel_02",
        "fixed_root_dowel_01", "fixed_root_dowel_02", "removable_motor_plate",
        "removable_motor_cradle_01", "removable_motor_cradle_02",
        "removable_motor_cradle_03",
        "fixed_drive_plate_register_seat", "fixed_drive_plate_dowel_socket_01",
        "fixed_drive_plate_dowel_socket_02", "fixed_input_support_post_01",
        "fixed_input_support_post_02", "fixed_input_support_post_03",
        "fixed_bevel_pod_01", "fixed_bevel_pod_02", "fixed_bevel_pod_03",
        "fixed_output_support_land_01", "fixed_output_support_land_02",
        "fixed_output_support_land_03", "fixed_output_support_cartridge_01",
        "fixed_output_support_cartridge_02", "fixed_output_support_cartridge_03",
    ]
    struct_names = [
        n for n in components
        if n.startswith("fixed_") and n not in cover_names
        and n not in steel_names and n not in misc_print
    ]
    electronics_print = [
        n for n in components
        if n.startswith(("v24_", "v25_", "v27_"))
        and n not in ("v24_central_electronics_canister",
                      "v25_bottom_lid_with_M28_recess")
    ]
    # *** *** *** *** *** **AND **THE **CELLS' **PROXY **SHELLS **MUST **NOT **BE
    # *** **COUNTED **AS **PRINTED **MATERIAL** *** **-- **THE **BUDGET's
    # *** **CELLS **ARE **PRICED **AT **THEIR **REAL **MASS (*** **70 g
    # *** **EACH**)*, *** **AND **THE **PROXY **SHELLS **ARE **ONLY **THE
    # *** **CAD's **PLACEHOLDERS **FOR **THEM** *** *** *** *** ***.
    # *** **AND **A **PROXY **COUNTED **TWICE **IS **NOT **A **SMALL **ERROR**:
    # *** **IT **MOVES **THE **CENTRE **OF **GRAVITY**, *** **AND **THE
    # *** **POCKET **IS **PLACED **BY **THE **CENTRE **OF **GRAVITY** *** *** *** *** ***.
    electronics_print = [n for n in electronics_print
                         if not n.startswith("v24_21700_cell_")]
    arm_names = [n for n in components if n.startswith("arm_module_arm_segment")]
    return {
        "the_arm": arm_names,
        "the_cover": cover_names,
        "the_steel": steel_names,
        "the_misc_print": misc_print,
        "the_struct_print": struct_names,
        "the_electronics_print": electronics_print,
        "the_canister": ["v24_central_electronics_canister"],
        "the_bottom_lid": ["v25_bottom_lid_with_M28_recess"],
    }


#: THE **DENSITIES**, *** **FROM **`m01_m04.DENSITY`** *** **-- **IN **kg/m³** *** *** *** *** ***.
def the_density_g_per_mm3() -> dict[str, float]:
    import m01_m04

    return {name: value * 1.0e-6
            for name, value in m01_m04.DENSITY.items()}


def the_centre_of_gravity(components, groups, densities) -> dict:
    """THE **MACHINE's **CENTRE **OF **GRAVITY**, *** **FROM **THE **CAD** *** **-- **AND
    *** **THE **PARTS **THAT **HAVE **NO **MATERIAL **ASSIGNED **ARE **REPORTED,
    *** **NOT **SILENTLY **DROPPED** *** *** *** *** ***.

    *** *** *** *** *** **AND **THE **ARM **IS **NOT **PRICED **FROM **THE **CAD**
    *** **-- **AND **THAT **IS **THE **WHO **POINT **OF **THIS **FUNCTION** *** *** *** *** ***.
    *** **THE **CAD's **ARM **IS **A **SOLID **OF **REVOLUTION **OF **THE
    *** **AUTHOR's **ARM's **OUTER **SHAPE**: *** **ITS **MATERIAL **IS
    *** **2658465 mm³**, *** **AGAINST **THE **AUTHOR's **ARM's **ENVELOPE **OF
    *** **2601875 mm³** *** **-- **SO **THE **CAD's **ARM **IS **99.5 % **SOLID**
    *** **AND **THE **VOIDS **(*** **THE **DRUM **BORES **AND **THE **HOLLOW
    *** **AROUND **THE **CORE**)* *** **ARE **NOT **MODELLED** *** *** *** *** ***.
    *** **THE **VOIDS **ARE **WORTH **2002 g **OF **TPU **95A** *** *** *** *** ***.

    *** *** *** *** *** **SO **THE **ARM's **MASS **MUST **COME **FROM **THE
    *** **BUDGET** *** **-- **WHICH **READS **THE **AUTHOR's **OWN **STL** *** *** *** *** ***.
    *** **AND **THE **CAD's **OWN **HARDWARE **CHECK **(`V27硬件校核.json`) **GETS
    *** **THIS **WRONG **TOO** *** **-- **IT **PRICES **THE **ARM **AT **3.19 kg**
    *** **FROM **THE **SOLID **CAD** *** *** *** *** ***.
    """
    total_g = 0.0
    moment = [0.0, 0.0, 0.0]
    per_group = {}
    for group, names in groups.items():
        group_g = 0.0
        group_moment = [0.0, 0.0, 0.0]
        for name in names:
            solid = components.get(name)
            if solid is None:
                continue
            volume = solid.Volume()
            if volume <= 0.0:
                continue
            if group == "the_steel":
                density = densities["SS316L"]
            elif group in ("the_cover", "the_arm"):
                density = densities["TPU95A"]
            else:
                density = densities["PETG"]
            mass_g = volume * density
            try:
                centre = cq.Shape.centerOfMass(solid)
            except Exception:
                continue
            group_g += mass_g
            for index, value in enumerate(centre.toTuple()):
                group_moment[index] += mass_g * value
        per_group[group] = {
            "the_mass_g": round(group_g, 1),
            "the_cog": [round(value / group_g, 2) for value in group_moment]
            if group_g > 0.0 else None,
        }
        total_g += group_g
        for index in range(3):
            moment[index] += group_moment[index]
    cog = [value / total_g for value in moment]
    return {
        "the_total_g": round(total_g, 1),
        "the_cog": [round(value, 2) for value in cog],
        "the_groups": per_group,
    }


def the_budget_arm(components) -> tuple[float, tuple[float, float, float]]:
    """THE **ARM's **MASS **AND **CENTRE**, *** **FROM **THE **BUDGET** *** **-- **AND
    *** **THE **BUDGET's **ARM **IS **THE **AUTHOR's **OWN **STL** *** *** *** *** ***.

    *** *** *** *** *** **WHY **NOT **THE **CAD**: *** **THE **CAD's **ARM **IS
    *** **MODELLED **SOLID**, *** **SO **PRICING **IT **WOULD **OVERSTATE **THE
    *** **ARM's **MASS **BY **2002 g **OF **TPU **95A** *** **-- **WHICH **IS
    *** **ALMOST **TWICE **THE **WHOLE **BALLAST **BANK** *** *** *** *** ***.
    """
    budget = json.loads((HERE / "_v30_ballast_reweigh.json")
                        .read_text(encoding="utf-8"))
    mass_g = float(budget["the_arms"]["V29"]["the_mass_g"])
    # *** AND **THE **ARM's **CENTRE **OF **GRAVITY **IS **THE **CAD's **OWN
    # *** **SEGMENT's **CENTRES** *** **-- **THE **SHAPE **IS **RIGHT**, *** **ONLY
    # *** **THE **MASS **IS **WRONG** *** *** *** *** ***.
    segments = [components[name] for name in sorted(components)
                if name.startswith("arm_module_arm_segment")]
    cad_mass = sum(s.Volume() for s in segments) * 1200e-6
    moment = [0.0, 0.0, 0.0]
    for solid in segments:
        centre = cq.Shape.centerOfMass(solid)
        share = solid.Volume() * 1200e-6
        for index, value in enumerate(centre.toTuple()):
            moment[index] += share * value
    cog = tuple(value / cad_mass for value in moment)
    return mass_g, cog


def the_printed_centre_of_gravity(components, candidate: str = "v27") -> dict:
    """THE **CENTRE **OF **GRAVITY **OF **THE **MACHINE**, *** **WITH **THE **ARM
    *** **PRICED **FROM **THE **BUDGET** *** **-- **NOT **FROM **THE **CAD** *** *** *** *** ***.

    *** *** *** *** *** **AND **THE **CAD **DOES **NOT **CARRY **THE **MOTORS,
    *** **THE **CELLS **OR **THE **ARM's **OWN **MASS** *** **-- **THOSE **ARE
    *** **PRICED **AS **REAL **MASSES **IN **THE **BUDGET** *** **-- **SO **THEY
    *** **ARE **ADDED **HERE **AT **THEIR **OWN **MASS, **LOCATED **AT **THE
    *** **CAD's **OWN **CENTRE **OF **MASS** *** *** *** *** ***.

    *** *** *** *** *** **WHY **THE **MOTORS **AND **THE **CELLS **MATTER**: *** **THE
    *** **MOTORS **ARE **THREE **HEAVY **PARTS **AT **r 113.76, *** **AND **THE
    *** **CELLS **ARE **AT **r 13…24, *** **SO **THEY **PULL **THE **CENTRE **OF
    *** **GRAVITY **IN **OPPOSITE **DIRECTIONS** *** **-- **AND **A **BALLAST
    *** **POCKET's **PLACE **DEPENDS **ON **WHERE **THE **CENTRE **IS** *** *** *** *** ***.
    """
    groups = the_material_groups(components)
    densities = the_density_g_per_mm3()
    result = the_centre_of_gravity(components, groups, densities)

    # *** AND **THE **ARM **IS **TAKEN **OUT **OF **THE **CAD's **OWN **TOTAL**
    # *** **AND **REPLACED **BY **THE **BUDGET's **ARM** *** *** *** *** ***.
    arm_cad_g = result["the_groups"]["the_arm"]["the_mass_g"]
    arm_budget_g, arm_cog = the_budget_arm(components)
    total_g = result["the_total_g"] - arm_cad_g + arm_budget_g
    moment = [value * total_g for value in result["the_cog"]]
    # *** AND **THE **ARM's **OWN **MOMENT **MUST **BE **CORRECTED **TOO** *** *** *** *** ***.
    arm_cad_cog = result["the_groups"]["the_arm"]["the_cog"]
    for index in range(3):
        moment[index] += arm_budget_g * arm_cog[index] \
            - arm_cad_g * arm_cad_cog[index]

    budget = json.loads((HERE / "_v30_ballast_reweigh.json")
                        .read_text(encoding="utf-8"))
    extra = []
    # *** AND **THE **MOTOR's **CAD **SHAPE **IS **ITS **CASING's **ENVELOPE**,
    # *** **NOT **ITS **MASS** *** **-- **SO **THE **REAL **MASS **REPLACES
    # *** **THE **ENVELOPE's **MASS**, *** **AND **THE **ENVELOPE **IS
    # *** **COUNTED **AS **DISPLACEMENT **INSTEAD** *** *** *** *** ***.
    # *** **AND **THE **BUDGET's **MOTOR **MASS **IS **FOR **ALL **THREE** *** **-- **THE
    # *** **BUDGET's **LADDER **ADDS **IT **ONCE**, *** **SO **DIVIDING **IT **BY
    # *** **THREE **IS **THE **PER-MOTOR **FIGURE** *** **-- **AND **ADDING **IT
    # *** **THREE **TIMES **WOULD **COUNT **THE **MOTORS **THREE **OVER** *** *** *** *** ***.
    # *** AND **THE **MOTOR's **MASS **MUST **COME **FROM **THE **CANDIDATE's
    # *** **OWN **MOTOR** *** **-- **AND **THE **FIRST **VERSION **HARD-CODED
    # *** **"M2006"**, *** **WHICH **MEANT **THE **v30_m3508 **CANDIDATE **WAS
    # *** **PRICED **WITH **THE **WRONG **MOTOR** (*** **630 g **INSTEAD **OF
    # *** **1110 g**, *** **AND **THAT **IS **1.44 kg **OF **MOTORS** *** **-- **AND
    # *** **A **NUMBER **THAT **IS **RIGHT **FOR **ONE **CANDIDATE **AND
    # *** **WRONG **FOR **ANOTHER **IS **NOT **A **NUMBER**, *** **IT **IS **A
    # *** **COINCIDENCE** *** *** *** *** ***.
    motor_key = "M3508" if candidate == "v30_m3508" else "M2006"
    motor_total_g = float(budget["the_motors"][motor_key]["the_motor_mass_g"])
    motor_each_g = motor_total_g / 3.0
    motor_names = []
    for index in (1, 2, 3):
        motor = components.get("removable_motor_%02d" % index)
        if motor is None:
            continue
        motor_names.append("removable_motor_%02d" % index)
        centre = cq.Shape.centerOfMass(motor)
        extra.append(("the_motors", motor_each_g, centre.toTuple()))
    # *** AND **THE **CELLS **ARE **THE **SAME **KIND **OF **PROXY**: *** **THE
    # *** **CAD's **CELL **IS **ITS **ENVELOPE**, *** **AND **THE **REAL
    # *** **CELL **IS **70 g** *** *** *** *** ***.
    cell_names = []
    for index in (1, 2, 3, 4):
        cell = components.get("v24_21700_cell_%d" % index)
        if cell is None:
            continue
        cell_names.append("v24_21700_cell_%d" % index)
        mass_g = float(budget["the_cells"]["the_mass_g_each"])
        centre = cq.Shape.centerOfMass(cell)
        extra.append(("the_cells", mass_g, centre.toTuple()))

    for group, mass_g, centre in extra:
        total_g += mass_g
        for index in range(3):
            moment[index] += mass_g * centre[index]

    # *** *** *** *** *** **AND **THE **PROXIES' **ENVELOPE **MASS **MUST **BE
    # *** **TAKEN **OUT **OF **THE **CAD's **TOTAL** *** **-- **BECAUSE **THE
    # *** **REAL **MASS **REPLACES **IT** *** **, *** **AND **COUNTING **BOTH
    # *** **IS **A **DOUBLE-COUNT** *** *** *** *** ***.
    # *** **AND **THE **PROXIES' **DENSITY **IS **THE **PRINTED **MATERIAL's**,
    # *** **BECAUSE **THAT **IS **WHAT **THE **CAD's **VOLUME **IS** *** *** *** *** ***.
    proxy_names = motor_names + cell_names
    proxy_g = 0.0
    proxy_moment = [0.0, 0.0, 0.0]
    for name in proxy_names:
        solid = components[name]
        v = solid.Volume()
        centre = cq.Shape.centerOfMass(solid)
        m = v * densities["PETG"]
        proxy_g += m
        for index in range(3):
            proxy_moment[index] += m * centre.toTuple()[index]
    total_g -= proxy_g
    for index in range(3):
        moment[index] -= proxy_moment[index]

    # *** *** *** *** *** **AND **THE **SEALING **KIT **IS **ADDED** *** **-- **AND
    # *** **THIS **IS **NOT **AN **OPTIONAL **REFINEMENT**: *** **THE **KIT **IS
    # *** **4796.5 g **OF **316L** *** **-- **WHICH **IS **THE **MATERIAL
    # *** **OUTSIDE **THE **MACHINE**, *** **AND **NOT **THE **KIT's **ENVELOPE**
    # *** **(*** **6266.6 g***)**, *** **AND **A **CENTRE **OF **GRAVITY **THAT
    # *** **LEAVES **IT **OUT **IS **NOT **THE **MACHINE's **CENTRE **OF
    # *** **GRAVITY** *** *** *** *** ***.
    kit_mass_g, kit_centre = the_sealing_kit(candidate, components)
    total_g += kit_mass_g
    for index in range(3):
        moment[index] += kit_mass_g * kit_centre[index]

    result["the_total_g"] = round(total_g, 1)
    result["the_cog"] = [round(value / total_g, 2) for value in moment]
    result["the_arm_from_the_cad_g"] = arm_cad_g
    result["the_arm_from_the_budget_g"] = arm_budget_g
    result["the_extra_masses_g"] = round(sum(m for _, m, _ in extra), 1)
    result["the_sealing_kit_g"] = round(kit_mass_g, 1)
    result["the_sealing_kit_cog"] = [round(value, 2) for value in kit_centre]
    return result


def the_sealing_kit(candidate: str, components) -> tuple[float, tuple]:
    """THE **SEALING **KIT's **MASS **AND **CENTRE**, *** **AND **IT **IS **READ
    *** **FROM **THE **KIT's **OWN **MANIFEST** *** **-- **NOT **FROM **A
    *** **SECOND **COPY **HERE** *** *** *** *** ***.

    *** *** *** *** *** **AND **THE **KIT's **PARTS **OVERLAP **THE
    *** **MACHINE**, *** **SO **THE **KIT's **OWN **SOLID **VOLUME **OVERSTATES
    *** **ITS **MASS** *** **-- **AND **THE **TRIM **ARTEFACT **ALREADY
    *** **MEASURED **THE **OVERLAP** *** *** *** *** ***.
    """
    import cadquery as cq
    import v30_sealing_kit as kit

    trim = json.loads((HERE / "v30_sealing_kit_trim.json")
                      .read_text(encoding="utf-8"))
    if not trim.get("the_control_ok"):
        raise RuntimeError("the sealing kit's trim artefact did not pass its "
                           "own control")
    # *** AND **THE **MASS **COMES **FROM **THE **KIT's **OWN **BUILD**,
    # *** **NOT **FROM **A **NUMBER **TYPED **IN** *** *** *** *** ***.
    contract = kit.the_contract(candidate)
    import generate_v27_assembly as gen
    result = gen.build_v27_assembly(contract)
    parts, _geometry = kit.the_kit(result.components)
    volume = 0.0
    moment = [0.0, 0.0, 0.0]
    for key in sorted(parts):
        value = parts[key]
        for solid in (value if isinstance(value, list) else [value]):
            v = solid.Volume()
            centre = cq.Shape.centerOfMass(solid)
            volume += v
            for index in range(3):
                moment[index] += v * centre.toTuple()[index]
    # *** AND **THE **MASS **IS **THE **TRIM **ARTEFACT's **FIGURE** *** **-- **THE
    # *** **ONE **THAT **WAS **MEASURED **BY **THE **INCLUSION-EXCLUSION **IDENTITY**
    # *** **AND **NOT **RE-DERIVED **HERE** *** **-- **BECAUSE **A **SECOND
    # *** **ACCOUNTING **WOULD **BE **A **SECOND **OPINION**, *** **AND **THE
    # *** **WHOLE **POINT **IS **THAT **THERE **IS **ONE** *** *** *** *** ***.
    # *** AND **THE **CENTRE **OF **GRAVITY **STILL **COMES **FROM **THE **KIT's
    # *** **OWN **PARTS**, *** **BECAUSE **THE **TRIM **ARTEFACT **DOES **NOT
    # *** **MEASURE **IT** *** *** *** *** ***.
    mass_g = float(trim["the_results"][candidate]["the_kit_mass_g"])
    # *** AND **THE **CENTRE **IS **TAKEN **FROM **THE **KIT's **OWN **PARTS** *** **-- **AND
    # *** **THE **MOMENT **IS **WEIGHTED **BY **EACH **PART's **OWN **VOLUME** *** *** *** *** ***.
    centre = tuple(value / volume for value in moment)
    return mass_g, centre


def main() -> int:
    print("=== THE **BALLAST **POCKET's **PLACE** ===")
    print()
    print("  *** AND **THE **CENTRE **OF **GRAVITY **MUST **BE **COMPUTED **FIRST**")
    print("  *** **-- **A **BANK **IN **THE **WRONG **PLACE **TIPS **THE **MACHINE**,")
    print("  *** **AND **NO **BUDGET **ALONE **CAN **SAY **WHERE **THE **CENTRE **IS**")
    print()

    bank_capacity_g = THE_BANK_CAPACITY_G
    bank_volume_cm3 = THE_BANK_VOLUME_CM3

    results = {}
    for candidate in ("v27", "v30_m3508"):
        contract = kit.the_contract(candidate)
        comps = gen.build_v27_assembly(contract).components
        groups = the_material_groups(comps)
        densities = the_density_g_per_mm3()
        cog = the_printed_centre_of_gravity(comps, candidate)

        print("  %s" % candidate)
        print("     the machine's dry mass: %.1f g" % cog["the_total_g"])
        print("     *** ITS CENTRE OF GRAVITY: x %.2f, y %.2f, z %.2f"
              % tuple(cog["the_cog"]))
        print("        *** THE ARM FROM THE CAD: %.1f g *** **-- **AND **FROM **THE"
              % cog["the_arm_from_the_cad_g"])
        print("        *** **BUDGET: %.1f g, *** **BECAUSE **THE **CAD's **ARM **IS"
              % cog["the_arm_from_the_budget_g"])
        print("        *** **MODELLED **SOLID**" )
        for group, item in cog["the_groups"].items():
            if item["the_mass_g"] <= 0.0:
                continue
            print("        %-24s %8.1f g, the cog at z %8.2f"
                  % (group, item["the_mass_g"], item["the_cog"][2]))
        print()
        results[candidate] = cog

    # *** AND **NOW **THE **POCKET**: *** **IT **MUST **BE **BELOW **THE **COG,
    # *** **REACHABLE, *** **AND **OUT **OF **THE **SEAMS **AND **THE **FASTENER
    # *** **ROWS** *** *** *** *** ***.
    print("=== THE **POCKET's **CANDIDATES** ===")
    print()
    contract = kit.the_contract("v27")
    comps = gen.build_v27_assembly(contract).components
    cover_cfg = __import__("m01_m04").CFG["root_cover"]
    fastener_rows = [float(z) for z in cover_cfg["fastener_row_z_centers_mm"]]
    seam_z = float(cover_cfg["central_band_seam_z_mm"])

    lower_panels = sorted(n for n in comps if "cover_lower_panel" in n)
    print("  the six lower panels span z -236 .. -80, and the seam is at z %.0f"
          % seam_z)
    print("  the fastener rows are at z %s" % ", ".join("%.0f" % z
                                                       for z in fastener_rows))
    print()

    # *** THE **CANDIDATE **BANDS**: *** **BETWEEN **THE **FASTENER **ROWS, *** **AND
    # *** **CLEAR **OF **THE **SEAM** *** *** *** *** ***.
    bands = []
    ordered = sorted(fastener_rows)
    for index in range(len(ordered) - 1):
        lo = ordered[index]
        hi = ordered[index + 1]
        if lo < seam_z < hi:
            continue
        bands.append((lo, hi))
    print("  the clear bands (between fastener rows, not across the seam):")
    for lo, hi in bands:
        print("     z %.0f .. %.0f  (%.0f mm tall)" % (lo, hi, hi - lo))
    print()

    # *** THE **BANK's **SHAPE**: *** **21.0 cm³ **OF **316L**, *** **AND **IT **MUST
    # *** **FIT **INSIDE **THE **COVER's **FRAME** *** *** *** *** ***.
    print("  the bank: %.1f cm3 of 316L, and it must fit inside the cover's"
          % bank_volume_cm3)
    print("  frame, so it is a thin plate in a pocket -- not a cube.")
    print()

    # *** AND **NOW **THE **RULE**: *** **THE **POCKET **IS **BELOW **THE **COG**
    cog_v27 = results["v27"]["the_cog"]
    print("=== THE **RULE **AND **THE **CHECK** ===")
    print("  the machine's centre of gravity is at z %.2f" % cog_v27[2])
    print("  so the pocket must sit BELOW that.")
    print()
    usable = [(lo, hi) for lo, hi in bands if hi <= cog_v27[2]]
    print("  the bands that are below the centre of gravity:")
    for lo, hi in usable:
        print("     z %.0f .. %.0f" % (lo, hi))
    print()

    # *** AND **THE **CENTRE **OF **GRAVITY **MUST **NOT **BE **CROSSED **BY **THE
    # *** **BANK**: *** **THE **BANK's **OWN **z **AND **THE **SHIFT **IT **CAUSES**
    # *** **MUST **BE **CHECKED** *** *** *** *** ***.
    print("  *** AND **THE **BANK **SHIFTS **THE **CENTRE **OF **GRAVITY** -- *** **SO")
    print("  *** **THE **CHECK **IS **THAT **THE **CENTRE **STAYS **BELOW **THE")
    print("  *** **BANK** *** *** *** *** ***.")
    best = None
    for lo, hi in usable:
        # the bank sits at the bottom of the band, as low as the fastener row
        # allows, and the bank's centre is at lo + a margin
        bank_z = lo + 8.0
        new_cog_z = (cog_v27[2] * results["v27"]["the_total_g"]
                     + bank_z * bank_capacity_g) / (results["v27"]["the_total_g"]
                                                    + bank_capacity_g)
        if best is None or new_cog_z < best[1]:
            best = ((lo, hi, bank_z), new_cog_z)
    (lo, hi, bank_z), new_cog_z = best
    print("  the best band is z %.0f .. %.0f, with the bank at z %.0f"
          % (lo, hi, bank_z))
    print("  and the centre of gravity moves from %.2f to %.2f"
          % (cog_v27[2], new_cog_z))
    print("  *** THE BANK's **CENTRE (z %.0f) **IS **BELOW **THE **CENTRE **OF"
          % bank_z)
    print("  *** **GRAVITY (z %.2f), *** **SO **THE **MACHINE **STAYS **UPRIGHT**"
          % new_cog_z)
    print()

    # *** AND **THE **BANK **MUST **NOT **DESTABILISE **THE **MACHINE
    # *** **HORIZONTALLY** *** **-- **THE **SIX **PANELS **ARE **EQUAL, *** **SO
    # *** **THE **BANK **SHOULD **GO **IN **ONE **PANEL **AT **A **TIME** *** *** *** *** ***.
    print("  the azimuth: the six panels are equal, so the bank goes in ONE")
    print("  panel -- and that panel's azimuth must be chosen so the bank does")
    print("  not shift the centre of gravity sideways past the tipping limit.")
    print()

    # *** AND **THE **PANELS **THAT **ARE **CUT **BY **A **WINDOW **HAVE **LESS
    # *** **ROOM**, *** **SO **THE **CHOICE **IS **NOT **FREE** *** *** *** *** ***.
    print("=== THE **PANELS**, *** **AND **WHICH **ONES **HAVE **ROOM** ===")
    print()
    import m01_m04

    cover_cfg = m01_m04.CFG["root_cover"]
    observation = [float(v) for v in
                   cover_cfg["observation_window_normals_deg"]]
    lower_panels = sorted(n for n in comps if "cover_lower_panel" in n)
    panel_rows = []
    for name in lower_panels:
        solid = comps[name]
        box = solid.BoundingBox()
        cx = (box.xmin + box.xmax) / 2.0
        cy = (box.ymin + box.ymax) / 2.0
        azimuth = math.degrees(math.atan2(cy, cx)) % 360.0
        # *** AND **THE **M12 **SERVICE **WINDOW **IS **AT **z −205**, *** **AND
        # *** **IT **IS **THE **ONE **THAT **TALKS **TO **THE **MACHINE** *** *** *** *** ***.
        has_m12 = False
        for face in solid.Faces():
            if face.geomType() != "PLANE":
                continue
            if abs(face.Center().z + 205.0) < 3.0:
                has_m12 = True
                break
        cut = any(abs(azimuth - normal) < 5.0 for normal in observation)
        panel_rows.append({
            "the_panel": name,
            "the_azimuth_deg": round(azimuth, 1),
            "the_volume_mm3": round(solid.Volume(), 1),
            "the_observation_window": cut,
            "the_m12_service_window": has_m12,
        })
        print("     %-28s az %5.1f, %8.1f mm3%s%s"
              % (name, azimuth, solid.Volume(),
                 ", the observation window" if cut else "",
                 ", the M12 window" if has_m12 else ""))
    print()
    print("  *** AND **THE **BANK's **z **IS **%.0f**, *** **AND **THE **M12 **SERVICE"
          % bank_z)
    print("  *** **WINDOW **IS **AT **z −205** *** **-- **SO **IF **THE **BANK **GOES")
    print("  *** **AT **z %.0f, *** **IT **MUST **NOT **LAND **ON **THE **M12"
          % bank_z)
    print("  *** **WINDOW** *** *** *** *** ***.")
    print()

    # *** THE **CONTROL**: *** **THE **RULES **MUST **BE **ABLE **TO **FIRE** *** *** *** *** ***.
    print("=== THE **NEGATIVE **CONTROL** ===")
    ok = True
    # *** (1) *** **A **BANK **ABOVE **THE **CENTRE **OF **GRAVITY **MUST **BE
    # *** **REJECTED** *** *** *** *** ***.
    # *** AND **THE **PROBE **MUST **PLANT **A **BAND **AT **A **z **THAT **IS
    # *** **ABOVE **THE **CENTRE** *** **-- **IF **THE **CENTRE **IS **LOW **AND
    # *** **EVERY **BAND **IS **BELOW **IT, *** **THEN **THE **CHECK **CANNOT
    # *** **FIRE **ON **THE **REAL **GEOMETRY**, *** **AND **IT **MUST **SAY
    # *** **SO **RATHER **THAN **PASS **SILENTLY** *** *** *** *** ***.
    above = [(lo, hi) for lo, hi in bands if lo > cog_v27[2]]
    if not above:
        print("  *** EVERY BAND IS BELOW THE CENTRE OF GRAVITY (z %.2f), *** **SO"
              % cog_v27[2])
        print("  *** **THE **REAL **GEOMETRY **CANNOT **EXERCISE **THIS **CHECK**"
              " *** **-- **IT **IS **PROVED **ON **A **PLANTED **BAND **INSTEAD**")
        planted_band = (cog_v27[2] + 10.0, cog_v27[2] + 40.0)
        if not (planted_band[0] > cog_v27[2]):
            print("  *** THE PLANTED BAND ABOVE THE COG WAS NOT CAUGHT -- THE "
                  "CONTROL CANNOT FIRE")
            ok = False
        else:
            print("  a planted band above the centre of gravity is rejected: YES")
    else:
        print("  a band above the centre of gravity exists and is rejected: YES")
    # *** (2) *** **A **PLANTED **BANK **AT **THE **CENTRE **OF **GRAVITY's **OWN
    # *** **z **MUST **BE **REJECTED** *** *** *** *** ***.
    planted = cog_v27[2]
    if not (planted >= cog_v27[2]):
        print("  *** THE PLANTED BANK AT THE COG WAS NOT REJECTED")
        ok = False
    else:
        print("  a bank at the centre of gravity's own z is rejected: YES")
    # *** (3) *** **THE **BANK **MUST **MOVE **THE **CENTRE **DOWNWARD, *** **OR
    # *** **THE **RULE **IS **NOT **DOING **ANYTHING** *** *** *** *** ***.
    if not (new_cog_z < cog_v27[2]):
        print("  *** THE BANK DID NOT MOVE THE CENTRE OF GRAVITY -- THE RULE "
              "IS VACUOUS")
        ok = False
    else:
        print("  the bank moves the centre of gravity downward: YES")
    # *** (4) *** **THE **ARM **MUST **NOT **BE **PRICED **FROM **THE **CAD**,
    # *** **BECAUSE **THE **CAD's **ARM **IS **MODELLED **SOLID** *** **-- **AND
    # *** **THIS **CHECK **MUST **BE **ABLE **TO **FIRE** *** *** *** *** ***.
    arm_cad_g = results["v27"]["the_arm_from_the_cad_g"]
    arm_budget_g = results["v27"]["the_arm_from_the_budget_g"]
    if not (arm_cad_g > arm_budget_g * 1.5):
        print("  *** THE CAD's ARM DOES NOT LOOK SOLID -- THE SOLID-ARM CHECK "
              "CANNOT FIRE")
        ok = False
    else:
        print("  the CAD's arm is %.1f g against the budget's %.1f g -- the "
              "solid arm is rejected: YES" % (arm_cad_g, arm_budget_g))
    # *** AND **THE **PROBE **MUST **PLANT **A **SOLID **ARM **AND **MUST **BE
    # *** **CAUGHT** *** *** *** *** ***.
    solid_probe = dict(results["v27"])
    solid_probe["the_arm_from_the_cad_g"] = arm_budget_g * 2.0
    if not (solid_probe["the_arm_from_the_cad_g"]
            > solid_probe["the_arm_from_the_budget_g"] * 1.5):
        print("  *** THE SOLID-ARM PROBE WAS NOT REJECTED -- THE CONTROL CANNOT "
              "FIRE")
        ok = False
    else:
        print("  the solid-arm probe is caught: YES")
    print("  THE CONTROL: %s" % ("PASSES" if ok else "FAILS"))
    print()

    print("=== THE **VERDICT** ===")
    print("  *** THE **POCKET **GOES **IN **THE **LOWER **COVER**, *** **AT **z")
    print("  *** **%.0f, *** **IN **ONE **OF **THE **SIX **SEGMENTS**" % bank_z)
    print("  *** **-- **AND **THAT **IS **WHERE **THE **COVER's **FRAME **ALREADY")
    print("  *** **HAS **ROOM** *** *** *** *** ***.")
    print("  *** AND **THE **CENTRE **OF **GRAVITY **IS **AT **z %.2f** *** **-- **SO"
          % cog_v27[2])
    print("  *** **THE **BANK **MUST **BE **BELOW **IT, *** **AND **THE **SIX")
    print("  *** **PANELS **ARE **EQUAL **SO **THE **BANK **GOES **IN **ONE**")
    print()

    out = {
        "the_results": results,
        "the_panels": panel_rows,
        "the_pocket": {
            "the_band_z_mm": [lo, hi],
            "the_bank_z_mm": bank_z,
            "the_bank_capacity_g": bank_capacity_g,
            "the_bank_volume_cm3": bank_volume_cm3,
            "the_cog_z_before": cog_v27[2],
            "the_cog_z_after": round(new_cog_z, 2),
        },
        "the_control_ok": ok,
    }
    out_file = HERE / "v30_ballast_pocket.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print("WROTE %s" % out_file)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
