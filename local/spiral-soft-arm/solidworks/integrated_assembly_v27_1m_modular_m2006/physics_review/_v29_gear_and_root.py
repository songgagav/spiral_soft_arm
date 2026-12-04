"""Two measurements that decide where the shaft's seal can physically sit.

  1. THE BEVEL INPUT GEAR's radial profile about the shaft axis.
     The gear is a rotating solid around the shaft, so a static
     sleeve cannot occupy its space. The seal has to go where the gear
     is not — or be a labyrinth around it.
  2. THE ARM'S ROOT radius at z -8..-6, so the core chimney's cap can
     be sized.
"""
from __future__ import annotations
import json, math, pickle, sys
from pathlib import Path
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
import cadquery as cq

HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / "diag_assembly.pkl"
OUT = HERE / "_v29_gear_and_root.json"

SHAFT_AXES = {
    "fixed_shaft_01": (110.000, -29.000),
    "fixed_shaft_02": (-29.885, 109.763),
    "fixed_shaft_03": (-80.115, -80.763),
}
PHANTOMS = ("fixed_bevel_input_envelope_01", "fixed_bevel_input_envelope_02",
            "fixed_bevel_input_envelope_03", "fixed_bevel_output_envelope_01",
            "fixed_bevel_output_envelope_02", "fixed_bevel_output_envelope_03")


def cyl(radius, z0, z1, x=0.0, y=0.0):
    return cq.Solid.makeCylinder(float(radius), float(z1 - z0),
                                 cq.Vector(float(x), float(y), float(z0)))


def radial_profile(shape, x, y, z0, z1, step=1.0):
    """For each z, the inner and outer radius of `shape` about (x, y)."""
    rows = []
    z = z0
    while z <= z1 + 1e-9:
        slab = cq.Solid.makeBox(160.0, 160.0, 0.4,
                                cq.Vector(x - 80.0, y - 80.0, z - 0.2))
        try:
            s = shape.intersect(slab)
            s = s.clean()
        except Exception:
            s = None
        if s is None or s.Volume() < 0.05:
            rows.append((round(z, 2), None, None, 0.0))
        else:
            rs = [math.hypot(v.X - x, v.Y - y) for v in s.Vertices()]
            rows.append((round(z, 2), round(min(rs), 2), round(max(rs), 2),
                         round(s.Volume(), 1)))
        z += step
    return rows


def main():
    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]
    report = {}

    print("=" * 74)
    print("1. THE BEVEL INPUT GEAR's radial profile about the shaft axis")
    print("=" * 74)
    for shaft, (x, y) in SHAFT_AXES.items():
        env = comp["fixed_bevel_input_envelope_" + shaft[-2:]]
        rows = radial_profile(env, x, y, -16.0, 4.0, 1.0)
        print("   %s" % shaft)
        for z, rmin, rmax, vol in rows:
            if rmin is None:
                print("      z=%+6.2f   (no material)" % z)
            else:
                print("      z=%+6.2f   r %6.2f .. %6.2f   (%8.1f mm^3/slice)"
                      % (z, rmin, rmax, vol))
        report[shaft + "_gear"] = rows
    print()

    print("=" * 74)
    print("2. THE ARM'S ROOT radius at z -8..-6 (the chimney's cap)")
    print("=" * 74)
    arm = comp["arm_module_arm_segment_01"]
    rows = radial_profile(arm, 0.0, 0.0, -12.0, 4.0, 1.0)
    for z, rmin, rmax, vol in rows:
        if rmin is None:
            print("      z=%+6.2f   (no material)" % z)
        else:
            print("      z=%+6.2f   r %6.2f .. %6.2f   (%8.1f mm^3/slice)"
                  % (z, rmin, rmax, vol))
    report["the_arm_root"] = rows
    print()

    print("   THE ROOT RECEIVER's underside: its radial extent at z -8")
    recv = comp["fixed_root_receiver"]
    rows = radial_profile(recv, 0.0, 0.0, -9.0, 0.5, 0.5)
    for z, rmin, rmax, vol in rows:
        print("      z=%+6.2f   r %s .. %s   (%8.1f mm^3/slice)"
              % (z, rmin, rmax, vol))
    report["the_root_receiver"] = rows
    print()

    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    main()
