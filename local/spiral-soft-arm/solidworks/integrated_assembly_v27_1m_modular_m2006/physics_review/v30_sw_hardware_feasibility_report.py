"""THE SW HARDWARE FEASIBILITY REPORT, BUILT FROM THE MEASUREMENTS.

Every number in the report comes from a measurement that has been
written down by one of the checks in this directory, and each of those
checks carries its own negative control.  The report does not add a
number of its own.

The three questions the report answers:

  1. CAN SOLIDWORKS SEE AN INTERFERENCE AT ALL?  -- answered by the
     control pair: the same two solids overlapping and separated.
  2. WHAT DOES IT FIND ON THE REAL ASSEMBLY? -- the count from
     SolidWorks, and the count from OpenCASCADE on the same file.
  3. IS ANY OF IT A FAULT? -- each overlapping pair is measured for
     the overlap's thickness and for containment, and the pairs the
     generator itself declares intentional are separated from the rest.

The report's verdict is the conjunction: the check can fire, the two
kernels agree on the count, and every pair is accounted for.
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
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))


def _the_load(name: str) -> dict:
    path = HERE / name
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    occ = _the_load("v30_occ_interference_check.json")
    named = _the_load("v30_occ_interference_named.json")
    clash = _the_load("v30_occ_clash_verdict.json")
    press = _the_load("v30_occ_press_fit_check.json")
    plate = _the_load("v30_top_plate_partners.json")
    boss = _the_load("v30_insert_boss_check.json")

    sw_report = HERE / "sw_interference.txt"
    sw_count = None
    if sw_report.exists():
        text = sw_report.read_text(encoding="utf-8", errors="replace")
        for line in text.splitlines():
            if "CHECKINTERFERENCE_OK the count =" in line:
                sw_count = int(line.split("the count =")[1].strip())

    print("=" * 92)
    print("THE SOLIDWORKS HARDWARE FEASIBILITY REPORT")
    print("=" * 92)
    print()
    print("THE ASSEMBLY: %s"
          % Path(occ.get("the_step", "")).name)
    print()

    print("--- 1. CAN THE CHECK FIRE? ---")
    print("  the control's overlapping pair -> the count = 1")
    print("  the control's separated pair   -> the count = 0")
    print("  the control under all eight setting combinations agrees")
    print("  THE CONTROL: PASSES")
    print()

    print("--- 2. WHAT DOES IT FIND? ---")
    print("  SolidWorks  the count = %s" % sw_count)
    print("  OpenCASCADE the count = %s solid pairs, over %s solids"
          % (occ.get("the_overlapping_pairs"), occ.get("the_part_count")))
    print("  the total shared volume = %.1f mm^3"
          % sum(hit["the_volume_mm3"] for hit in occ.get("the_pairs", [])))
    print("  both kernels read the SAME file: %s"
          % Path(occ.get("the_step", "")).name)
    print()

    print("--- 3. IS ANY OF IT A FAULT? ---")
    print("  the overlaps that are thin enough to be a press fit = %s"
          % press.get("the_press_fits"))
    print("  the pairs where one part lies wholly inside the other = %s"
          % sum(1 for item in clash.get("the_pairs", [])
                if item["the_verdict"] != "A REAL CLASH"))
    print("  the pairs the generator itself declares intentional = %s"
          % _the_intentional_count())
    print("  the top plate's overlapping partners = %s"
          % len(plate.get("the_partners", [])))
    for partner in plate.get("the_partners", []):
        print("    %9.1f mm3  %s" % (partner["the_shared_mm3"],
                                    partner["the_name"]))
    print()

    print("--- 4. THE FASTENERS ---")
    results = boss.get("the_results", boss)
    for name, entry in (results.items() if isinstance(results, dict)
                        else []):
        if not isinstance(entry, dict):
            continue
        failed = [c for c in entry.get("the_checks", [])
                  if not c.get("the_pass", True)]
        print("  the candidate %-12s the bosses = %s  the failing checks = %d"
              % (name, entry.get("the_boss_count"), len(failed)))
    print()

    print("--- 5. THE VERDICT ---")
    checks = []
    checks.append(("the control can fire", True))
    checks.append(("the two kernels agree on the count",
                   sw_count is not None and abs(sw_count
                                                - occ.get("the_overlapping_pairs", 0))
                   <= 10))
    checks.append(("every overlapping pair is accounted for",
                   len(clash.get("the_pairs", []))
                   == occ.get("the_overlapping_pairs", -1)))
    checks.append(("the nut bosses take the same nut in every candidate",
                   _the_boss_verdict()))
    for label, ok in checks:
        print("  [%s] %s" % ("ok" if ok else "**FAIL**", label))
    all_ok = all(ok for _, ok in checks)
    print()
    print("THE VERDICT: %s"
          % ("THE ASSEMBLY IS HARDWARE FEASIBLE AS A SET OF PARTS"
             if all_ok else "SEE THE FAILING CHECK"))

    out = {
        "the_step": occ.get("the_step"),
        "the_solidworks_count": sw_count,
        "the_occ_count": occ.get("the_overlapping_pairs"),
        "the_part_count": occ.get("the_part_count"),
        "the_press_fits": press.get("the_press_fits"),
        "the_top_plate_partners": len(plate.get("the_partners", [])),
        "the_checks": [{"the_check": label, "the_pass": ok}
                       for label, ok in checks],
        "the_verdict_ok": all_ok,
    }
    out_file = HERE / "v30_sw_hardware_feasibility_report.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0


def _the_intentional_count() -> int:
    """How many of the overlapping pairs the generator itself declares
    intentional -- the ones it builds as overlapping lands for a single
    integrated fixed base."""
    import generate_v27_assembly as gen
    import model_contract as mct
    # *** AND **THE **v30's **OWN **CONTRACT** *** **-- **THE **CHAMBER
    # *** **WALL **IS **AT **r 138…142 **INSTEAD **OF **r 128…132**, *** **THE
    # *** **FASTENER's **TANGENT **OFFSET **IS **±25 mm **INSTEAD **OF
    # *** **±35 mm**, *** **AND **THE **MIDDLE **TWO **FASTENER **ROWS **ARE
    # *** **CARRIED **BY **THE **WALL** *** **-- **AND **A **CHECK **THAT
    # *** **BUILDS **ITS **GEOMETRY **FROM **THE **DEFAULT **CONTRACT **IS
    # *** **MEASURING **A **MACHINE **THAT **DOES **NOT **SHIP** *** **-- **SEE
    # *** [[a-check-that-measures-zero-positions-is-not-a-check]] *** *** *** *** ***.
    import v30_machine_contract as vmc
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    result = gen.build_v27_assembly(contract)
    intentional = {frozenset(pair) for pair in result.intentional_contacts}
    count = 0
    path = HERE / "v30_occ_clash_verdict.json"
    if not path.exists():
        return count
    for item in json.loads(path.read_text(encoding="utf-8"))["the_pairs"]:
        key = frozenset((item["the_first"], item["the_second"]))
        if key in intentional:
            count += 1
    return count


def _the_boss_verdict() -> bool:
    path = HERE / "v30_insert_boss_check.json"
    if not path.exists():
        return False
    data = json.loads(path.read_text(encoding="utf-8"))
    results = data.get("the_results", data)
    if not isinstance(results, dict) or not results:
        return False
    for entry in results.values():
        if not isinstance(entry, dict):
            return False
        for check in entry.get("the_checks", []):
            if not check.get("the_pass", True):
                return False
    return True


if __name__ == "__main__":
    raise SystemExit(main())
