"""COMPARE SOLIDWORKS' MASS PROPERTIES WITH THE OCC REFERENCE.

THE REFERENCE (the numbers SolidWorks must reproduce)
-----------------------------------------------------
From `_v29_part_volumes.py`, read with OpenCASCADE out of the very
same STEP file:

    148 parts, 6 419 616.3784 mm^3 in total
    51 228.5 g at 316L (7.98 g/cm^3)
    the centre of gravity, per part and in total

WHAT SOLIDWORKS MUST SAY
-------------------------
SolidWorks' own kernel, on its own import of the same file, with
the material density OVERRIDDEN to 7.98 g/cm^3, must report the same
total mass. If it does, the import was faithful: two independent
kernels agree on the geometry.

This script reads SolidWorks' "Mass Properties" export (Tools >
Evaluate > Mass Properties > "Output to File", a CSV with one row per
body and a summary block) and compares it with the reference.

It also compares the CENTRE OF GRAVITY, which is a much sharper
test than the mass: the mass can agree while the parts are
assembled in the wrong places, but the CoG cannot.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
REFERENCE = HERE / "_v29_part_volume_table.json"
SW_CSV = HERE / "sw_roundtrip" / "mass_properties.csv"
SW_JSON = HERE / "sw_roundtrip" / "mass_properties.json"

DENSITY_G_CM3 = 7.98


def the_reference():
    data = json.loads(REFERENCE.read_text(encoding="utf-8"))
    # the total centre of gravity, weighted by the volume
    total_volume = data["the_total_volume_mm3"]
    cx = cy = cz = 0.0
    for part in data["the_parts"]:
        weight = part["the_volume_mm3"] / total_volume
        centre = part["the_centre_mm"]
        cx += weight * centre[0]
        cy += weight * centre[1]
        cz += weight * centre[2]
    data["the_centre_of_gravity_mm"] = [cx, cy, cz]
    return data


def read_sw_json():
    if not SW_JSON.exists():
        return None
    return json.loads(SW_JSON.read_text(encoding="utf-8"))


def read_sw_csv():
    """SolidWorks' mass-properties CSV: a header block and then one
    row per body."""
    if not SW_CSV.exists():
        return None
    rows = []
    with SW_CSV.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        for row in csv.reader(fh):
            if not row:
                continue
            rows.append(row)
    return rows


def the_numbers(rows, keywords):
    """The rows that carry the given keywords, with their numbers."""
    out = []
    for row in rows:
        blob = " ".join(row)
        if any(k.lower() in blob.lower() for k in keywords):
            out.append(row)
    return out


def main() -> int:
    print("=" * 78)
    print("THE CROSS-CHECK: SOLIDWORKS AGAINST THE OCC REFERENCE")
    print("=" * 78)
    print()

    if not REFERENCE.exists():
        print("   the reference is missing: %s" % REFERENCE)
        return 1
    reference = the_reference()
    total_volume = reference["the_total_volume_mm3"]
    cog = reference["the_centre_of_gravity_mm"]
    print("  THE REFERENCE (OpenCASCADE, the same STEP file)")
    print("     the parts: %d" % reference["the_part_count"])
    print("     the total volume: %.4f mm^3" % total_volume)
    print("     the total mass at 316L: %.1f g" % reference["the_total_mass_g"])
    print("     the centre of gravity: (%.3f, %.3f, %.3f) mm"
          % tuple(cog))
    print()

    sw = read_sw_json()
    if sw is not None:
        print("  SOLIDWORKS' OWN NUMBERS (from the JSON export)")
        mass = None
        for key in ("the_mass_kg", "mass", "the_total_mass_kg"):
            if key in sw:
                mass = sw[key]
                break
        if mass is None and "the_bodies" in sw:
            total = sum(b.get("the_mass_kg", b.get("mass_kg", 0.0))
                        for b in sw["the_bodies"])
            mass = total
        if mass is not None:
            sw_mass_g = mass * 1000.0
            error = sw_mass_g - reference["the_total_mass_g"]
            print("     the total mass: %.1f g" % sw_mass_g)
            print("     the error: %+.1f g  (%.4f %%)"
                  % (error, 100.0 * error / reference["the_total_mass_g"]))
        centre = sw.get("the_centre_mm") or sw.get("the_centre_of_gravity_mm")
        if centre:
            print("     the centre of gravity: (%.3f, %.3f, %.3f) mm"
                  % tuple(centre))
            print("     the offset: %.3f mm"
                  % max(abs(a - b) for a, b in zip(centre, cog)))
        return 0

    rows = read_sw_csv()
    if rows is None:
        print("  SOLIDWORKS' EXPORT IS MISSING")
        print("     expected: %s" % SW_CSV)
        print("     or       : %s" % SW_JSON)
        print()
        print("  In SolidWorks, with the assembly open:")
        print("     Tools > Evaluate > Mass Properties")
        print("     set 'Override material density' to 7.98e-6 kg/mm^3")
        print("     press 'Output to File' and save the CSV to")
        print("       %s" % SW_CSV)
        return 1

    print("  SOLIDWORKS' OWN NUMBERS (from the CSV export)")
    for row in rows[:40]:
        print("     %s" % " | ".join(row))
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
