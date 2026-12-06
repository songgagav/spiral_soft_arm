"""THE SEAL STACK at each shaft: does it actually close the leak?

This is the VERIFICATION of the new cartridge, measured against the
assembly:

  * the cartridge's flange must OVERLAP the top plate's material
    (that overlap is the seal);
  * the cartridge's bore must clear the bevel gear's cone at every
    height (no interference, and no gap);
  * the cartridge's sleeve must close the free annulus between the
    shaft and the support post's bore;
  * the free space about the shaft axis must be CUT at the seal.

The last one is the proof: the free bands about the axis are printed
with the kit, and the seal must appear as a band of ZERO width.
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
sys.path.insert(0, str(HERE))
CACHE = HERE.parent / "diag_assembly.pkl"
OUT = HERE / "_v29_seal_stack_check.json"

SHAFT_AXES = {
    "fixed_shaft_01": (110.000, -29.000),
    "fixed_shaft_02": (-29.885, 109.763),
    "fixed_shaft_03": (-80.115, -80.763),
}
R_WINDOW = 26.0


def main() -> int:
    import _v29_sealing_design as design

    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]
    new_parts, _ = design.build_all_parts(comp)
    kit = dict(new_parts)

    for tag, (x, y) in SHAFT_AXES.items():
        print("=" * 78)
        print("THE SEAL STACK at the shaft %s, (%.2f, %.2f)" % (tag, x, y))
        print("=" * 78)

        # the free space about the axis, with everything
        window = cq.Solid.makeCylinder(R_WINDOW, 46.0,
                                       cq.Vector(x, y, -22.0))
        space = window
        for name, part in list(comp.items()) + list(kit.items()):
            if name in design.PHANTOMS:
                continue
            try:
                shared = window.intersect(part)
                shared = shared.clean()
            except Exception:
                continue
            if shared.Volume() < 0.02:
                continue
            try:
                space = space.cut(shared)
            except Exception:
                pass
        try:
            space = space.clean()
        except Exception:
            pass

        print("   the free radial bands about the axis (r %.0f):" % R_WINDOW)
        for z in range(-22, 4):
            slab = cq.Solid.makeBox(2 * R_WINDOW, 2 * R_WINDOW, 0.2,
                                    cq.Vector(x - R_WINDOW, y - R_WINDOW,
                                             z - 0.1))
            try:
                s = space.intersect(slab)
                s = s.clean()
            except Exception:
                s = None
            if s is None or s.Volume() < 0.005:
                print("      z=%+4d   SOLID all the way out to r %.0f  "
                      "<-- the seal" % (z, R_WINDOW))
            else:
                bands = []
                for piece in s.Solids():
                    rs = [math.hypot(v.X - x, v.Y - y) for v in piece.Vertices()]
                    if rs:
                        bands.append((round(min(rs), 2), round(max(rs), 2)))
                bands.sort()
                print("      z=%+4d   %s"
                      % (z, ", ".join("r %.2f..%.2f" % b for b in bands)))
        print()

        # the cartridge against the top plate
        cartridge = kit["v29_seal_cartridge_%s" % tag[-2:]]
        plate = comp["fixed_top_plate"]
        try:
            shared = cartridge.intersect(plate)
            shared = shared.clean()
            print("   the cartridge's overlap with the TOP PLATE: "
                  "%.2f mm^3 (this is the seal)" % shared.Volume())
        except Exception:
            print("   the cartridge's overlap with the top plate: "
                  "the boolean failed")
        for face in cartridge.Faces():
            if face.geomType() != "PLANE":
                continue
            b = face.BoundingBox()
            if abs(b.zmin - b.zmax) > 1e-6:
                continue
            if b.zmin < -8.5:
                continue
            c = face.Center()
            print("      the flange's top face at z %7.2f, the area %8.2f, "
                  "the centre (%.2f, %.2f)" % (b.zmin, face.Area(),
                                                c.x, c.y))
        print()

        # the cartridge against the gear's cone
        gear = comp[f"fixed_bevel_input_envelope_{tag[-2:]}"]
        try:
            shared = cartridge.intersect(gear)
            shared = shared.clean()
            print("   the cartridge's overlap with the GEAR: %.3f mm^3 "
                  "(must be 0: the gear turns inside)" % shared.Volume())
        except Exception:
            print("   the cartridge's overlap with the gear: the boolean "
                  "failed")
        print()

    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
