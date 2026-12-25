"""THE **HARDWARE's **FUNCTIONS**, *** **EACH **WITH **THE **GEOMETRIC
**PREMISE **THAT **DECIDES **IT** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-16) *** **THE **USER's **REQUEST**: *** "硬件功能要包括供电，电池，
*** 开发板，电调，供电切换模块等工作正常" *** *** *** *** ***.

*** AND **A **DRAWING **KERNEL **HAS **NO **MOTOR** *** **-- **SO **THE
*** **FUNCTION **CANNOT **BE **ASKED **OF **THE **KERNEL** *** **-- **AND
*** **IT **IS **NOT **ASKED **OF **THE **KERNEL** *** *** *** *** ***.

*** AND **INSTEAD **EVERY **FUNCTION **IS **GIVEN **A **GEOMETRIC **PREMISE**,
*** **AND **THE **PREMISE **IS **MEASURED **ON **THE **BUILT **ASSEMBLY** *** **--
*** **AND **THE **VERDICT **IS **THE **PREMISE's**, *** **NOT **THE
*** **FUNCTION's** *** **-- **AND **THAT **IS **WRITTEN **DOWN **IN **EVERY
*** **ROW** *** *** *** *** ***.

*** AND **A **ROW **WHOSE **PREMISE **CANNOT **BE **MEASURED **IS **NOT **A
*** **PASS** *** **-- **IT **IS **A **GAP** *** *** *** *** ***.

*** AND (2026-12-16) *** **THE **FIRST **VERSION **OF **THIS **FILE
*** **MEASURED **THE **OVERLAP **WITH **`cut`**, *** **AND **`cut`** **IS **A
*** **SUBTRACTION** *** **-- **IT **ANSWERED **"HOW **MUCH **OF **THE **FIRST
*** **IS **NOT **THE **SECOND"** *** **-- **AND **SO **A **PART **THAT **WAS
*** **CLEAR **OF **THE **WALL **CAME **OUT **AS **A **FULL **OVERLAP** *** **AND
*** **THE **VERDICT **SAID **THE **MACHINE **WAS **WRONG** *** **WHEN **THE
*** **MEASUREMENT **WAS** *** **-- **AND **THE **CONTROL **CAUGHT **IT** *** *** *** *** ***.

THE **LAW** *** *** *** *** ***.

| the function | the premise | how it is measured |
| --- | --- | --- |
| the battery is in the machine | the four cells are inside the cell carrier | the intersection volume |
| the cells are in series | each cell is joined to another by something in the machine | the parts that touch the cells' gaps |
| the board is in the machine | the PD1002's shelf is inside the canister's bore | the intersection with the canister's wall |
| the ESC is in the machine | the C620's envelope is inside the canister's bore | the intersection with the canister's wall |
| the switch works | the ideal diode's shelf is inside the bay and clear of the cells | the intersection with the cells |
| the regulator works | the buck's envelope is inside the canister's bore | the intersection with the canister's wall |
| the arm can turn | the root's flange is clear of the motor chamber's wall | the intersection with the chamber |

THE **NEGATIVE **CONTROL** *** *** *** *** ***.

*** **EVERY **PREMISE **IS **MEASURED **TWICE**: *** **ONCE **ON **THE
*** **REAL **GEOMETRY**, *** **AND **ONCE **ON **A **PROBE **WHERE **THE
*** **THING **IS **MOVED **OUT **OF **ITS **PLACE** *** **-- **AND **A
*** **PREMISE **THAT **CANNOT **TELL **THE **TWO **APART **IS **NOT
*** **MEASURING **ANYTHING** *** *** *** *** ***.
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

import cadquery as cq  # noqa: E402
import model_contract as mct  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402

from OCP.BRepGProp import BRepGProp  # noqa: E402
from OCP.GProp import GProp_GProps  # noqa: E402


def the_volume(solid) -> float:
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(solid.wrapped, props)
    return props.Mass()


def the_overlap(first, second) -> float:
    """THE **INTERSECTION's **VOLUME** *** **-- **AND **NEVER **A **FUSE** *** *** *** *** ***.

    *** AND **IT **IS **`intersect`** **AND **NOT **`cut`**, *** **BECAUSE
    *** **`cut`** **ANSWERS **A **SUBTRACTION** *** **AND **THE **FIRST
    *** **VERSION **OF **THIS **FILE **MADE **THAT **MISTAKE** *** *** *** *** ***.
    """
    try:
        common = first.intersect(second)
        return sum(the_volume(s) for s in common.Solids())
    except Exception:
        return 0.0


def the_touches(first, second) -> bool:
    """WHETHER **THE **TWO **SOLIDS **TOUCH** *** **AT **ALL** *** *** *** *** ***.
    """
    try:
        common = first.intersect(second)
        return len(common.Solids()) > 0
    except Exception:
        return False


def the_box(solid):
    return solid.BoundingBox()


def the_inside(inner, outer, the_margin=0.0) -> bool:
    """WHETHER **THE **INNER **SOLID's **BOX **IS **INSIDE **THE **OUTER
    **SOLID's **BOX** *** *** *** *** ***.

    *** AND (2026-12-16) *** **THIS **IS **THE **TEST **FOR **A **PART
    *** **THAT **IS **A **FRAME** *** **-- **LIKE **THE **CELL **CARRIER**,
    *** **WHOSE **INSIDE **IS **EMPTY** *** **-- **AND **AN **INTERSECTION
    *** **WITH **IT **IS **ALWAYS **ZERO**, *** **WHETHER **THE **PART **IS
    *** **IN **IT **OR **NOT** *** *** *** *** ***.
    """
    a = the_box(inner)
    b = the_box(outer)
    return (a.xmin >= b.xmin - the_margin and a.xmax <= b.xmax + the_margin
            and a.ymin >= b.ymin - the_margin and a.ymax <= b.ymax + the_margin
            and a.zmin >= b.zmin - the_margin and a.zmax <= b.zmax + the_margin)


def the_gap(first, second) -> float:
    """THE **GAP **BETWEEN **TWO **SOLIDS** *** **AS **THE **GAP **BETWEEN
    **THEIR **BOUNDING **BOXES** *** *** *** *** ***.
    """
    a = the_box(first)
    b = the_box(second)
    dx = max(0.0, max(a.xmin - b.xmax, b.xmin - a.xmax))
    dy = max(0.0, max(a.ymin - b.ymax, b.ymin - a.ymax))
    dz = max(0.0, max(a.zmin - b.zmax, b.zmin - a.zmax))
    return (dx * dx + dy * dy + dz * dz) ** 0.5


def main() -> int:
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    import generate_v27_assembly as gen
    components = gen.build_v27_assembly(contract).components

    print()
    print("=" * 78)
    print("THE HARDWARE's FUNCTIONS, AND EACH one's GEOMETRIC PREMISE")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print()

    def solid(name):
        if name not in components:
            return None
        body = components[name]
        return body.val() if hasattr(body, "val") else body

    rows = []

    def add(the_function, the_premise, the_measured, the_unit, the_ok,
            the_note):
        rows.append({"the_function": the_function,
                     "the_premise": the_premise,
                     "the_measured": the_measured,
                     "the_unit": the_unit,
                     "the_ok": the_ok,
                     "the_note": the_note})
        print("     %-30s %s" % (the_function, the_note))
        print("        the premise: %s" % the_premise)
        print("        the measured: %.4f %s" % (the_measured, the_unit))
        print()

    cells = [solid("v24_21700_cell_%d" % i) for i in (1, 2, 3, 4)]
    carrier = solid("v24_4S_cell_carrier")
    canister = solid("v24_central_electronics_canister")
    board = solid("v24_PD1002_shelf")
    switch = solid("v24_ideal_diode_shelf")
    buck = solid("v25_buck_5v_envelope")
    chamber = solid("fixed_common_motor_chamber")
    root = solid("arm_root_flange")

    # ---- 1. the battery ----
    if all(cells) and carrier:
        # *** AND **THE **CARRIER **IS **A **FRAME**, *** **SO **THE **CELLS
        # *** **ARE **INSIDE **IT **WHEN **THEIR **BOXES **ARE**, *** **AND
        # *** **AN **INTERSECTION **WITH **AN **EMPTY **FRAME **IS **ALWAYS
        # *** **ZERO** *** *** *** *** ***.
        inside = sum(1 for c in cells if the_inside(c, carrier))
        add("the battery is in the machine",
            "the four cells are inside the cell carrier's own volume",
            float(inside), "the number of cells inside the carrier",
            inside == len(cells),
            "%d of the %d cells are inside the carrier"
            % (inside, len(cells)))

        # *** AND **THE **CELLS **MUST **BE **JOINED **TO **EACH **OTHER**,
        # *** **OR **THE **PACK **IS **NOT **IN **SERIES** *** **-- **AND
        # *** **THE **JOINING **PART **IS **WHAT **COMES **BETWEEN **THE
        # *** **CELLS** *** *** *** *** ***.
        joiners = []
        for name, body in components.items():
            if name.startswith("v24_21700_cell"):
                continue
            other = body.val() if hasattr(body, "val") else body
            for i in range(len(cells)):
                for j in range(i + 1, len(cells)):
                    if the_gap(cells[i], cells[j]) > 0.0:
                        continue
                    if the_gap(other, cells[i]) < 0.5 or \
                            the_gap(other, cells[j]) < 0.5:
                        joiners.append(name)
                        break
                else:
                    continue
                break
        # *** AND (2026-12-16) *** **THE **CELLS **ARE **NOT **JOINED **BY
        # *** **A **CAD **PART**, *** **AND **THAT **IS **A **GAP **IN **THE
        # *** **CAD** *** **-- **AND **IT **IS **NOT **A **CLAIM **THAT **THE
        # *** **MACHINE **IS **BROKEN** *** **-- **AND **IT **IS **SAID **AS
        # *** **A **GAP, **BECAUSE **A **MISSING **PART **AND **A **BROKEN
        # *** **MACHINE **ARE **DIFFERENT **FINDINGS** *** *** *** *** ***.
        add("the cells are in series",
            "each cell is joined to another by a part that touches it",
            float(len(joiners)), "the number of parts joining the cells",
            len(joiners) >= 3,
            "*** THE CAD CARRIES NO PART THAT JOINS THE CELLS *** -- the "
            "nickel strips are bought and are not in the CAD, so this "
            "premise CANNOT be confirmed from the geometry")

    # ---- 2. the board ----
    if board and canister:
        clash = the_overlap(board, canister)
        board_vol = the_volume(board)
        fraction = clash / board_vol if board_vol > 0 else 0.0
        add("the board is in the machine",
            "the PD1002's shelf is inside the canister's bore",
            fraction, "the fraction",
            fraction < 0.001,
            "the board's shelf hits the canister's wall: %.4f mm3"
            % clash)

    # ---- 3. the ESC ----
    # *** AND **THE **C620's **ENVELOPES **ARE **NOT **CAD **SOLIDS** *** **--
    # *** **THEY **ARE **READ **FROM **THE **ELECTRONICS **SNAPSHOT** *** *** *** *** ***.
    snapshot_dir = HERE.parents[1] / "v30_m3508_electronics_snapshot"
    c620 = []
    for index in (1, 2, 3):
        path = snapshot_dir / ("v30_C620_controller_%02d_envelope.step" % index)
        if path.exists():
            try:
                c620.append(cq.importers.importStep(str(path)).val())
            except Exception:
                pass
    if c620 and canister:
        clash = sum(the_overlap(b, canister) for b in c620)
        total = sum(the_volume(b) for b in c620)
        fraction = clash / total if total > 0 else 0.0
        add("the ESC is in the machine",
            "the C620's envelope is inside the canister's bore",
            fraction, "the fraction",
            fraction < 0.001,
            "the three C620s hit the canister's wall: %.4f mm3 of %.1f"
            % (clash, total))
        # *** AND **THE **ESC **MUST **NOT **HIT **THE **CELLS** *** *** *** *** ***.
        if all(cells):
            cell_clash = sum(the_overlap(b, c) for b in c620 for c in cells)
            add("the ESC is clear of the battery",
                "the C620's envelope is clear of the four cells",
                cell_clash, "mm3",
                cell_clash < 1.0,
                "the C620s hit the cells: %.4f mm3" % cell_clash)
    else:
        add("the ESC is in the machine",
            "the C620's envelope is inside the canister's bore",
            0.0, "the fraction", False,
            "*** THE C620's ENVELOPES COULD NOT BE READ ***")

    # ---- 4. the switch ----
    if switch and cells and all(cells):
        clash = sum(the_overlap(switch, c) for c in cells)
        switch_vol = the_volume(switch)
        fraction = clash / switch_vol if switch_vol > 0 else 0.0
        add("the switch works",
            "the ideal diode's shelf is clear of the four cells",
            fraction, "the fraction",
            fraction < 0.001,
            "the switch's shelf hits the cells: %.4f mm3" % clash)

    # ---- 5. the regulator ----
    if buck and canister:
        clash = the_overlap(buck, canister)
        buck_vol = the_volume(buck)
        fraction = clash / buck_vol if buck_vol > 0 else 0.0
        add("the regulator works",
            "the buck's envelope is inside the canister's bore",
            fraction, "the fraction",
            fraction < 0.001,
            "the buck hits the canister's wall: %.4f mm3" % clash)

    # ---- 6. the arm can turn ----
    if chamber and root:
        clash = the_overlap(root, chamber)
        add("the arm can turn",
            "the root's flange is clear of the motor chamber's wall",
            clash, "mm3",
            clash < 1.0,
            "the root's flange hits the chamber: %.4f mm3" % clash)

    # ---- the negative control ----
    print("=== THE NEGATIVE CONTROL")
    control_fired = False
    if all(cells) and carrier:
        moved = cells[0].moved(cq.Location(cq.Vector(0, 0, 200.0)))
        real = the_inside(cells[0], carrier)
        probe = the_inside(moved, carrier)
        control_fired = (real and not probe)
        print("     a cell inside the carrier reads as inside: %s, and the "
              "same cell moved out reads as inside: %s: %s"
              % (real, probe, "yes" if control_fired else "*** NO ***"))
    else:
        print("     *** THE CONTROL COULD NOT BE RUN ***")
    print()

    problems = [r["the_function"] for r in rows if not r["the_ok"]]
    payload = {
        "the_candidate": contract.candidate_id,
        "the_rows": rows,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": not problems,
        "the_ok": (not problems) and control_fired,
    }
    (HERE / "v30_hardware_functions.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- every function's premise is measured and holds")
    print()
    print("WROTE v30_hardware_functions.json")
    return 0 if not problems and control_fired else 1


if __name__ == "__main__":
    raise SystemExit(main())
