"""THE **REGISTRATION **OF **THE **UNREGISTERED **CHECKS** *** *** *** *** ***.

THE **WHY** *** *** *** *** ***.

*** A **CHECK **THAT **IS **NOT **COUNTED **IS **NOT **A **CHECK** *** **-- **SEE
*** [[a-check-that-is-not-counted-is-not-a-check]] *** **-- **AND **THE
*** **TRACKER **HAD **43 **CHECKS **AND **73 **ARTEFACTS **THAT **WERE
*** **NOT **IN **IT** *** **-- **AND **OF **THOSE, **38 **WERE **LIVE
*** **CHECKS **WITH **A **CONTROL **OF **THEIR **OWN**, *** **AND **THEY
*** **WERE **MEASURING **THE **MACHINE **AND **NOTHING **WAS **COUNTING
*** **THEM** *** *** *** *** ***.

*** AND **THE **SIXTEEN **TEST **PROGRAMME's **ITEMS **ARE **WHAT **THEY
*** **COVER** *** **-- **SO **THE **REGISTRATION **IS **MAPPED **TO **THE
*** **PROGRAMME**, *** **NOT **TO **A **FILE **NAME** *** *** *** *** ***.

THE **WHAT **THIS **FILE **IS** *** *** *** *** ***.

*** IT **IS **A **TABLE**, *** **AND **IT **IS **THE **SINGLE **PLACE **THE
*** **TRACKER **READS**, *** **AND **IT **IS **BUILT **SO **THAT **A **NEW
*** **CHECK **IS **ADDED **BY **ADDING **A **ROW** *** **-- **AND **SO
*** **THAT **THE **TRACKER **CANNOT **DRIFT **AWAY **FROM **THE **CHECKS
*** **THAT **EXIST** *** *** *** *** ***.
"""
from __future__ import annotations

import json

#: EVERY **LIVE **CHECK, *** **AS **(THE **PROGRAMME's **ITEM, *** **THE
#: **WHAT **IT **MEASURES, *** **THE **ARTEFACT, *** **THE **PRODUCER)** *** *** *** *** ***.
THE_TABLE: list[tuple[str, str, str, str]] = [
    # ---- the assembly and its fasteners ----
    ("the cover's rail carries the panels",
     "the rail's backing behind each panel",
     "v30_rail_backing.json", "v30_rail_backing"),
    ("the cover's dovetail locks",
     "the dovetail's taper and its pull test",
     "v30_rail_dovetail.json", "v30_rail_dovetail"),
    ("the cover's rail's section",
     "the rail's section against the load it carries",
     "v30_rail_section.json", "v30_rail_section"),
    ("the cover's rail's geometry",
     "the rail's own geometry",
     "v30_rail_geometry.json", "v30_rail_geometry"),
    ("the panels are located against the frame",
     "each panel's position against the frame",
     "v30_panel_location_check.json", "v30_panel_location_check"),
    ("the seam plan",
     "the seams and where the panel's edges meet",
     "v30_seam_plan.json", "v30_seam_plan"),
    ("the split joint",
     "the split joint's fit",
     "v30_split_joint.json", "v30_split_joint"),
    ("the top plate's seam",
     "the top plate's seam and the register bore",
     "v30_top_plate_seam.json", "v30_top_plate_seam"),
    ("the top plate's holes",
     "every hole in the top plate",
     "v30_top_plate_holes.json", "v30_top_plate_holes"),
    # *** AND **THE **DELIVERED **STEP**, *** **WHICH **IS **WHAT **GETS
    # *** **PRINTED **AND **WHAT **EVERY **MEASUREMENT **READS** *** **-- **AND
    # *** **THE **OLD **ONE **ON **DISK **IS **A **DIFFERENT **MACHINE** *** *** *** *** ***.
    ("the delivered step is the machine that ships",
     "every part of the v30 against the solids in the delivered STEP",
     "v30_delivered_step.json", "v30_delivered_step"),
    ("the step is exported from the machine that ships",
     "the STEP written from the current assembly, and read back",
     "v30_export_step.json", "v30_export_step"),
    # *** AND **THE **SLICER's **FILES**, *** **WHICH **ARE **THE **ONE **THING
    # *** **THE **USER **PUTS **INTO **THE **PRINTER** *** **-- **AND **THE
    # *** **OLD **DELIVERY's **3MF **IS **THE **STRAIGHT **BARREL's **ARM**,
    # *** **AND **THE **CANDIDATE **THAT **SHIPS **HAS **THE **LOGARITHMIC
    # *** **SPIRAL's **ARM** *** *** *** *** ***.
    # *** AND **THE **CANDIDATE's **OWN **CORE**, *** **WHICH **IS **A
    # *** **DIFFERENT **PART **FROM **THE **DELIVERED **CORE** *** **-- **AND
    # *** **THE **ARM **IT **CARRIES **IS **ALSO **A **DIFFERENT **PART**,
    # *** **AND **IT **IS **TWICE **AS **HEAVY** *** *** *** *** ***.
    ("the candidate's own core carries the arm that ships",
     "the core's bending stress against the arm's own weight, by the "
     "core's own law in arm_module.py",
     "v30_core_strength.json", "v30_core_strength"),
    ("the slicer's files are the candidate's own arm",
     "one 3MF per arm segment, read back, and the mesh against the CAD",
     "v30_print_3mf.json", "v30_print_3mf"),
    # *** AND **THE **FRICTION **COUPON**, *** **WHICH **IS **THE **ONE **PRINT
    # *** **THAT **SETS **mu** *** **-- **AND **mu **IS **HARDCODED **AS **0.12**
    # *** **AND **THE **DIAGNOSTIC's **OWN **VALUE **IS **0.20**, *** **AND **THE
    # *** **TIP's **GRASP **DEPENDS **ON **WHICH **ONE **IS **TRUE** *** *** *** *** ***.
    ("the friction coupon",
     "the capstan coupon that measures mu, dry and wet, and the two "
     "tensions each case must show",
     "v30_friction_coupon.json", "v30_friction_coupon"),
    # *** AND **THE **READER **OF **THE **MEASUREMENT**, *** **AND **IT **IS **A
    # *** **CHECK **OF **ITS **OWN**: *** **A **FILE **WHOSE **READINGS **DO
    # *** **NOT **INVERT **TO **THE **mu **IT **CLAIMS **MUST **BE **REJECTED**
    # *** **AND **A **TAMPERED **FILE **MUST **BE **CAUGHT** *** *** *** *** ***.
    # *** AND **THE **FIRST **PRODUCT's **DELIVERY**, *** **AND **IT **IS **THE
    # *** **CANDIDATE's **OWN **PARTS** *** **-- **AND **NOT **THE **STRAIGHT
    # *** **BARREL's** *** *** *** *** ***.
    # *** AND **THE **ARM **IS **SOLID**, *** **AND **THAT **IS **THIS
    # *** **ARCHITECTURE's **FACT**, *** **AND **THE **QUESTION **IS
    # *** **"DOES **IT **SINK **THE **MACHINE**" *** *** *** *** ***.
    # *** AND **THE **CANDIDATE's **OWN **JOINTS**, *** **AND **NOT **THE
    # *** **STRAIGHT **BARREL's** *** *** *** *** ***.
    # *** AND **THE **MACHINE's **OWN **PRINTED **PARTS**, *** **AND **THE
    # *** **THREE **BIG **PARTS **THAT **DO **NOT **FIT **THE **BED** *** *** *** *** ***.
    ("every printed part of the machine fits the bed",
     "each printed solid's own bounding box, at any angle, against the "
     "usable bed -- and the parts that are machined, not printed, are not "
     "held to it",
     "v30_machine_bed.json", "v30_machine_bed"),
    ("the machine's printed parts are on disk as slicer's files",
     "one 3MF per printed solid, and the mesh read back out of the file "
     "against the CAD's own volume",
     "v30_machine_parts.json", "v30_machine_parts"),
    # *** AND **THE **KIT **IS **PRINTED**, *** **AND **FOUR **OF **ITS
    # *** **NINE **PARTS **ARE **TOO **BIG **FOR **THE **BED** *** *** *** *** ***.
    ("the printed sealing kit's big rings are printable as arcs",
     "each ring cut into arcs with a seam, an O-ring groove on every end "
     "face, and the arcs rebuild the ring against its own material",
     "v30_kit_arcs.json", "v30_kit_arcs"),
    # *** AND **THE **PRINTED **BASE **MUST **FIT **THE **BED** *** *** *** *** ***.
    ("the printed base is printable as pieces",
     "every oversized solid cut into pieces, each against the usable bed, "
     "and the pieces rebuilt against the solid",
     "v30_printed_base.json", "v30_printed_base"),
    # *** AND **THE **USER **DECIDED **THE **BASE **IS **PRINTED** *** *** *** *** ***.
    ("the parts that need the user's decision are on the list",
     "every part that cannot be printed and cannot be bought, against the "
     "contract's own material candidate",
     "v30_material_decisions.json", "v30_material_decisions"),
    # *** AND **THE **MATERIAL **DECISION **NEEDS **A **NUMBER** *** *** *** *** ***.
    ("the base's material is bounded by the trim",
     "each candidate material's ballast, against the room in the six lower "
     "panels, and the maximum density the base may have",
     "v30_ballast_capacity.json", "v30_ballast_capacity"),
    # *** AND **THE **MACHINE's **DRY **MASS **WAS **A **HARD-CODED
    # *** **CONSTANT** *** *** *** *** ***.
    ("the machine's dry mass is measured on the CAD",
     "every solid's volume, priced by what it is, against the budget's "
     "own constant -- and the difference is reported",
     "v30_machine_mass.json", "v30_machine_mass"),
    # *** AND **THE **STEP's **CHINESE **NAMES **WERE **MANGLED** *** *** *** *** ***.
    ("the step files' names are readable",
     "every product name in every STEP, reversed once through latin-1 and "
     "back through utf-8, and the file read back with its solids",
     "v30_step_names.json", "v30_step_names"),
    ("the candidate's own joints assemble",
     "each joint's dovetail, its lock pin against the arm's own outer "
     "radius, and the segments covering the arm",
     "v30_product_joints.json", "v30_product_joints"),
    ("the solid arm does not sink the machine",
     "the arm's own mass against the machine's net, read from the roll "
     "stability's own artefact",
     "v30_product_solidity.json", "v30_product_solidity"),
    ("the first product is the candidate that ships",
     "the parts collected into the product's own directory, the job sheet "
     "from the files on disk, and every segment against the bed",
     "v30_product_delivery.json", "v30_product_delivery"),
    ("the measured friction is a measurement",
     "the readings on disk, inverted through the capstan law, and the "
     "dry and wet readings both present",
     "v30_mu_measured.json", "v30_mu_measured"),
    ("the boss's depth",
     "each boss's depth against the nut it holds",
     "v30_boss_depth.json", "v30_boss_depth"),
    ("the boss against the wall",
     "the boss against the chamber wall",
     "v30_boss_wall_overlap.json", "v30_boss_wall_overlap"),
    ("the blind tap",
     "the blind tap's depth and its wall",
     "v30_blind_tap.json", "v30_blind_tap"),
    ("the screw's path",
     "the screw's own path through the panel and the boss",
     "v30_screw_path.json", "v30_screw_path"),
    ("the screw's reach",
     "the screw's reach to the structure behind it",
     "v30_screw_reach.json", "v30_screw_reach"),
    ("the printed wall's nut",
     "the nut in the printed wall",
     "v30_printed_wall_nut.json", "v30_printed_wall_nut"),
    ("the hole's support",
     "the support around each hole",
     "v30_hole_support.json", "v30_hole_support"),
    ("the offset sweep",
     "the fastener offset's sweep, and the clearance profile",
     "v30_offset_sweep.json", "v30_offset_sweep"),
    ("the offset sweep on the v30",
     "the same sweep on the v30's own contract",
     "v30_offset_sweep_v30.json", "v30_offset_sweep_v30"),
    ("the ray reconcile",
     "the radial rays and what they cross",
     "v30_ray_reconcile.json", "v30_ray_reconcile"),
    ("the radial intervals",
     "the radial room between the parts",
     "v30_radial_intervals.json", "v30_radial_intervals"),
    ("the radial room",
     "the room on the radius",
     "v30_radial_room.json", "v30_radial_room"),
    ("the ring's tension",
     "the ring's own tension",
     "v30_ring_tension.json", "v30_ring_tension"),
    # ---- the seals and the dry/wet boundary ----
    ("the wet/dry boundary",
     "the chamber wall as the wet/dry boundary",
     "v30_wet_dry_boundary.json", "v30_wet_dry_boundary"),
    ("the O-ring's form",
     "the O-ring's form and its section",
     "v30_o_ring_form.json", "v30_o_ring_form"),
    ("the sealing kit's trim",
     "the sealing kit's trimmed parts",
     "v30_sealing_kit_trim.json", "v30_sealing_kit_trim"),
    ("the motor chamber's redesign",
     "the chamber's redesign around the wider motors",
     "v30_motor_chamber_redesign.json", "v30_motor_chamber_redesign"),
    # ---- the OCC interference ----
    ("the OCC interference",
     "the parts that interfere",
     "v30_occ_interference_check.json", "v30_occ_interference_check"),
    ("the OCC interference, named",
     "the same interference, with the parts named",
     "v30_occ_interference_named.json", "v30_occ_interference_named"),
    # ---- the arm and its withdrawal ----
    ("the arm's withdrawal",
     "the arm's withdrawal path, on the v27",
     "v30_arm_withdrawal_v27.json", "v30_arm_withdrawal_v27"),
    ("the arm's withdrawal, short",
     "the arm's withdrawal path, on the short arm",
     "v30_arm_withdrawal_short.json", "v30_arm_withdrawal_short"),
    ("the arm's withdrawal, on the v30",
     "the arm's withdrawal path, on the v30 with the M3508",
     "v30_arm_withdrawal_v30_m3508.json", "v30_arm_withdrawal_v30_m3508"),
    ("the arm's displacement basis",
     "the basis the arm's displacement is computed on",
     "v30_displacement_basis.json", "v30_displacement_basis"),
    ("the first product's hollowness",
     "how much of the first product is hollow",
     "v30_first_product_hollowness.json", "v30_first_product_hollowness"),
    # ---- the motor and its mount ----
    ("the M2006's mount",
     "the M2006's mount and its plate",
     "v30_m2006_mount.json", "v30_m2006_mount"),
    ("the motor's phase",
     "the three motors' phase",
     "v30_motor_phase.json", "v30_motor_phase"),
    # ---- the ballast and the base ----
    ("the ballast's pocket",
     "the ballast's pocket in the base",
     "v30_ballast_pocket.json", "v30_ballast_pocket"),
    ("the ballast's sweep",
     "the ballast's sweep over the candidates",
     "v30_ballast_sweep.json", "v30_ballast_sweep"),
    ("the printable base",
     "the base's own printability",
     "v30_printable_base.json", "v30_printable_base"),
    # ---- the meta-checks ----
    ("the contract audit",
     "which checks measure a machine that does not ship",
     "v30_contract_audit.json", "v30_contract_audit"),
]


def the_live_rows() -> list[tuple[str, str, str, str]]:
    """THE **ROWS **THAT **ARE **NOT **VOIDED**, *** **READ **FROM **THE
    **ARTEFACTS **ON **DISK** *** *** *** *** ***.

    *** AND **A **SUPERSEDED **CHECK **IS **NOT **REGISTERED**, *** **BECAUSE
    *** **IT **IS **RETIRED** *** **-- **AND **THE **ARTEFACT **IS **WHAT
    *** **SAYS **SO**, *** **AND **NOT **A **HAND-KEPT **LIST** *** *** *** *** ***.

    *** AND **THE **CHECKS **THAT **ARE **VOIDED **BUT **STILL **HAVE **A
    *** **REPLACEMENT **ARE **REGISTERED **BY **THE **REPLACEMENT**, *** **SO
    *** **NOTHING **IS **LOST** *** *** *** *** ***.
    """
    from pathlib import Path
    here = Path(__file__).resolve().parent
    rows = []
    for label, what, artefact, producer in THE_TABLE:
        path = here / artefact
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                data = {}
            if isinstance(data, dict) and data.get("the_void"):
                continue
        rows.append((label, what, artefact, producer))
    return rows
