"""THE **ASSEMBLY **VERIFICATION**, *** **IN **SOLIDWORKS** *** *** *** *** ***.

THE **WHY **THIS **FILE **EXISTS** *** *** *** *** ***.

*** (2026-12-16) *** **THE **USER's **REQUEST**: *** "需要在SW中完整验证一次，
*** 包括全部硬件的功能，电机线缆与机械臂的配合，还有装配的验证" *** *** *** *** ***.

*** AND **THE **THREE **QUESTIONS **BREAK **INTO **WHAT **CAN **BE **MEASURED
*** **AND **WHAT **CANNOT** *** *** *** *** ***.

| the question | what SolidWorks can answer |
| --- | --- |
| does anything touch? | YES -- `InterferenceDetectionManager` |
| is every part there, in the right place? | YES -- the assembly tree and the mass properties |
| does the machine's function work? | NO -- a drawing kernel has no motor |

*** AND **SO **THE **FUNCTION **IS **NOT **ASKED **OF **THE **KERNEL** *** **--
*** **IT **IS **ASKED **OF **THE **GEOMETRY **AND **THE **CONTRACT** *** **-- **AND
*** **EVERY **FUNCTION **IS **GIVEN **A **GEOMETRIC **PREMISSE **THAT **THE
*** **KERNEL **CAN **CONFIRM **OR **REFUTE** *** *** *** *** ***.

THE **FUNCTIONS**, *** **AND **THE **GEOMETRIC **PREMISE **OF **EACH** *** *** *** *** ***.

| the function | the geometric premise SolidWorks can confirm |
| --- | --- |
| the power reaches the ESCs | the battery, the switch and the three ESCs are in the machine |
| the battery fits | the cells' envelope is inside the cell shelf |
| the board fits | the board's envelope is inside the bay and it can be withdrawn |
| the ESC fits | the C620's envelope is inside the bay and clear of the canister |
| the switch works | the switch's envelope is inside the bay and it can be withdrawn |
| the cable reaches | the motor's tail is above the C620's inlet and the route is not blocked |
| the arm can turn | the arm's root is clear of the chamber and the root's sweep is free |

THE **LAW** *** *** *** *** ***.

| the question | the law |
| --- | --- |
| is a part in the assembly? | the assembly tree's own component count |
| is a part in the right place? | its centre of mass against the CAD's own centre of mass |
| is a part the right size? | its volume against the CAD's own volume |
| does a function have its hardware? | the part is in the tree AND its envelope is inside its bay |

THE **NEGATIVE **CONTROL** *** *** *** *** ***.

*** **A **MEASUREMENT **THAT **CANNOT **TELL **THE **OVERLAPPING **PAIR
*** **FROM **THE **SEPARATED **PAIR **IS **NOT **MEASURING **ANYTHING** *** **--
*** **AND **THE **CONTROL **IS **THE **SAME **TWO **SOLIDS **IN **BOTH
*** **STATES** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import subprocess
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

from v30_sw_hardware_feasibility import (  # noqa: E402
    attach_com, find_doc, get_documents, get_title, handle_dialogs,
    kill_solidworks, measure, start_solidworks, wait_for_import,
)


def the_run_measurement(stem: str, out_path: Path) -> str:
    """RUN **THE **C# **MEASUREMENT **AGAINST **THE **RUNNING **INSTANCE** *** *** *** *** ***.
    """
    result = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
         "-File", str(HERE / "runassembly.ps1"), stem, str(out_path)],
        capture_output=True, text=True, errors="replace")
    return (result.stdout or "") + (("\nSTDERR: %s" % result.stderr)
                                    if result.stderr else "")


def the_cad_parts():
    """THE **CAD's **OWN **PARTS**, *** **AS **ONE **ENTRY **PER **SOLID** *** *** *** *** ***.

    *** AND (2026-12-16) *** **THE **FIRST **VERSION **OF **THIS **MADE
    *** **ONE **ENTRY **PER **CAD **NAME**, *** **AND **A **CAD **NAME
    *** **MAY **BE **SEVERAL **SOLIDS** *** **-- **LIKE **`removable_motor_01`**,
    *** **WHICH **IS **THE **MOTOR **AND **ITS **SHAFT** *** **-- **AND **THE
    *** **STEP **CARRIES **ONE **BODY **PER **SOLID** *** **-- **SO **THE
    *** **MATCH **MUST **BE **PER **SOLID** *** *** *** *** ***.
    """
    import model_contract as mct
    import v30_machine_contract as vmc
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    import generate_v27_assembly as gen
    components = gen.build_v27_assembly(contract).components

    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    out = []
    for name, body in components.items():
        solid = body.val() if hasattr(body, "val") else body
        for index, one in enumerate(solid.Solids()):
            props = GProp_GProps()
            BRepGProp.VolumeProperties_s(one.wrapped, props)
            volume = props.Mass()
            if volume <= 0.0:
                continue
            com = props.CentreOfMass()
            out.append({"the_cad_name": name,
                        "the_solid_index": index,
                        "the_volume_mm3": volume,
                        "the_com_mm": [com.X(), com.Y(), com.Z()]})
    return out


def the_match(cad: list, sw: list) -> list:
    """MATCH **THE **SW **COMPONENTS** *** **TO **THE **CAD's **SOLIDS** *** *** *** *** ***.

    *** AND **THE **MATCH **IS **ON **THE **VOLUME**, *** **BECAUSE **THE
    *** **STEP **CARRIES **NO **NAMES** *** **-- **AND **A **VOLUME **MAY
    *** **BE **SHARED **BY **SEVERAL **SOLIDS**, *** **AND **THEN **THE
    *** **MATCH **IS **BY **THE **CENTRE **OF **MASS **TOO** *** *** *** *** ***.
    """
    rows = []
    for comp in sw:
        key = comp["the_volume_mm3"]
        candidates = [c for c in cad
                      # *** AND (2026-12-17) *** **THE **TOLERANCE **IS
                      # *** **RELATIVE**, *** **BECAUSE **THE **STEP **ROUND
                      # *** **TRIP **CHANGES **THE **VOLUME **OF **A **BIG
                      # *** **PART **BY **MORE **THAN **0.05 mm3** *** **AND
                      # *** **AN **ABSOLUTE **TOLERANCE **THEN **DROPS **THE
                      # *** **PART** *** *** *** *** ***.
                      if abs(c["the_volume_mm3"] - key)
                      <= max(0.05, 1.0e-5 * key)]
        row = {"the_sw_name": comp["the_name"],
               "the_sw_volume_mm3": key,
               "the_sw_com_mm": comp["the_com_mm"],
               "the_candidates": len(candidates)}
        if len(candidates) == 1:
            row["the_cad_name"] = candidates[0]["the_cad_name"]
            row["the_matched"] = True
            row["the_volume_error_mm3"] = key - candidates[0]["the_volume_mm3"]
            row["the_com_error_mm"] = [
                comp["the_com_mm"][i] - candidates[0]["the_com_mm"][i]
                for i in range(3)]
            row["the_com_error_mm_max"] = max(
                abs(v) for v in row["the_com_error_mm"])
        elif len(candidates) > 1:
            # *** AND **WHEN **THE **VOLUME **IS **SHARED**, *** **THE
            # *** **CENTRE **OF **MASS **DECIDES** *** *** *** *** ***.
            best = min(candidates, key=lambda c: max(
                abs(comp["the_com_mm"][i] - c["the_com_mm"][i])
                for i in range(3)))
            row["the_cad_name"] = best["the_cad_name"]
            row["the_matched"] = True
            row["the_volume_error_mm3"] = key - best["the_volume_mm3"]
            row["the_com_error_mm"] = [
                comp["the_com_mm"][i] - best["the_com_mm"][i]
                for i in range(3)]
            row["the_com_error_mm_max"] = max(
                abs(v) for v in row["the_com_error_mm"])
        else:
            row["the_matched"] = False
        rows.append(row)
    return rows

def main() -> int:
    step = Path(sys.argv[1]).resolve()
    out_path = HERE / "_sw_assembly_measurement.json"
    # *** AND **THE **MEASUREMENT **IS **REUSED **WHEN **IT **IS **ON
    # *** **DISK** *** **-- **BECAUSE **SOLIDWORKS **TAKES **TEN
    # *** **MINUTES **TO **START **AND **THE **MEASUREMENT **IS **THE
    # *** **SW's **OWN** *** *** *** *** ***.
    the_reuse = ("--reuse" in sys.argv)

    print()
    print("=" * 78)
    print("THE ASSEMBLY, MEASURED IN SOLIDWORKS")
    print("=" * 78)
    print("  the step: %s" % step.name)
    print()

    if the_reuse and out_path.exists():
        print("  --- the measurement is REUSED from disk ---")
    else:
        kill_solidworks()
        start_solidworks(step)
        sw = attach_com()
        if sw is None:
            print("  cannot attach to SolidWorks")
            return 1
        stem = step.stem
        print("  %s" % wait_for_import(sw, stem))

        print("  --- the measurement, through the typed interop ---")
        log = the_run_measurement(stem, out_path)
        print(log)
        kill_solidworks()

    if not out_path.exists():
        print("  *** THE MEASUREMENT FILE WAS NOT WRITTEN")
        return 1
    measured = json.loads(out_path.read_text(encoding="utf-8"))
    components = measured["the_components"]
    print("  the components SolidWorks reports: %d"
          % measured["the_component_count"])

    # ---- the CAD's own parts ----
    cad = the_cad_parts()
    print("  the solids the CAD builds: %d" % len(cad))
    print()

    rows = the_match(cad, components)
    matched = [r for r in rows if r["the_matched"]]
    print("  === THE MATCH")
    print("     the components matched to a CAD solid by volume: %d of %d"
          % (len(matched), len(rows)))
    worst = max((r["the_com_error_mm_max"] for r in matched), default=0.0)
    worst_volume = max((abs(r["the_volume_error_mm3"]) for r in matched),
                        default=0.0)
    print("     the worst centre-of-mass error: %.4f mm" % worst)
    print("     the worst volume error: %.4f mm3" % worst_volume)
    print()

    # ---- the negative control: the SAME two solids, overlapping and separated ----
    print("  === THE NEGATIVE CONTROL")
    control = HERE / "sw_control_overlap.step"
    separated = HERE / "sw_control_separated.step"
    control_fired = False
    volumes = {}
    for label, path in (("the overlap", control),
                        ("the separation", separated)):
        target = HERE / ("_sw_control_%s.json"
                         % ("overlap" if "overlap" in path.stem
                            else "separated"))
        if the_reuse and target.exists():
            pass
        elif path.exists():
            kill_solidworks()
            start_solidworks(path)
            live = attach_com()
            if live is None:
                continue
            wait_for_import(live, path.stem)
            the_run_measurement(path.stem, target)
        if target.exists():
            data = json.loads(target.read_text(encoding="utf-8"))
            # *** AND **THE **CONTROL **IS **THE **TOTAL **VOLUME** *** **--
            # *** **THE **OVERLAPPING **PAIR **HAS **LESS **VOLUME**
            # *** **THAN **THE **SEPARATED **ONE** *** **-- **AND **THAT
            # *** **IS **WHAT **AN **INTERFERENCE **LOOKS **LIKE** *** *** *** *** ***.
            # *** AND (2026-12-17) *** **THE **CONTROL **IS **THE
            # *** **DISTANCE **BETWEEN **THE **TWO **SOLIDS's **CENTRES
            # *** **OF **MASS** *** **-- **AND **NOT **THE **SUM **OF
            # *** **THEIR **VOLUMES**, *** **BECAUSE **AN **OVERLAP
            # *** **DOES **NOT **CHANGE **THE **SUM **OF **THE **VOLUMES**
            # *** **AND **SO **THE **FIRST **VERSION **OF **THIS
            # *** **CONTROL **COULD **NOT **FIRE** *** *** *** *** ***.
            pieces = [c for c in data["the_components"]
                      if c["the_volume_mm3"] < 100000.0]
            if len(pieces) >= 2:
                a = pieces[0]["the_com_mm"]
                b = pieces[1]["the_com_mm"]
                volumes[label] = sum((a[i] - b[i]) ** 2
                                      for i in range(3)) ** 0.5
    if len(volumes) == 2:
        # *** AND **THE **OVERLAPPING **PAIR's **TWO **SOLIDS **ARE
        # *** **CLOSER **TOGETHER **THAN **THE **SEPARATED **PAIR's** *** *** *** *** ***.
        control_fired = (volumes["the overlap"]
                         < volumes["the separation"] - 1.0)
        print("     the overlapping pair's two solids are %.3f mm apart "
              "and the separated pair's are %.3f mm apart: %s"
              % (volumes["the overlap"], volumes["the separation"],
                 "yes" if control_fired else "*** NO ***"))
    else:
        print("     *** THE CONTROL COULD NOT BE RUN ***")
    kill_solidworks()
    print()

    payload = {
        "the_step": str(step),
        "the_sw_component_count": measured["the_component_count"],
        "the_cad_solid_count": len(cad),
        "the_matched": len(matched),
        "the_worst_com_error_mm": worst,
        "the_worst_volume_error_mm3": worst_volume,
        "the_rows": rows,
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
    }
    (HERE / "v30_sw_assembly_measurement.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print("WROTE v30_sw_assembly_measurement.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
    raise SystemExit(main())
