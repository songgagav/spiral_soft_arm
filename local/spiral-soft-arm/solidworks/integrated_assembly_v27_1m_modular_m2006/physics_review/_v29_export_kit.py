"""EXPORT THE V29 SEALING KIT as STEP files.

Every new part of the kit is written as a STEP file, so the kit can
be machined or printed independently of the V27 assembly, and so the
delivery manifest can list real files with real volumes.

The parts are also written with their material allowance and the
seal's squeeze depth recorded, so nothing in the model is a mystery.
"""
from __future__ import annotations
import json, pickle, sys
from pathlib import Path
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
CACHE = HERE.parent / "diag_assembly.pkl"
OUT_DIR = HERE.parent / "sealing_kit_v29"
MANIFEST = OUT_DIR / "the_manifest.json"


def main() -> int:
    import _v29_sealing_design as design

    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]
    new_parts, cleared_log = design.build_all_parts(comp)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    entries = []
    for name, shape in sorted(new_parts.items()):
        try:
            volume = shape.Volume()
        except Exception:
            volume = 0.0
        if volume < 1.0:
            print("   %-30s EMPTY -- skipped" % name)
            continue
        path = OUT_DIR / ("%s.step" % name)
        try:
            cq.exporters.export(shape, str(path), exportType="STEP")
        except Exception as exc:
            print("   %-30s the export failed: %s" % (name, exc))
            continue
        box = shape.BoundingBox()
        entries.append({
            "the_part": name,
            "the_file": path.name,
            "the_volume_mm3": round(volume, 3),
            "the_mass_g_316L": round(volume * 7.98e-3, 3),
            "the_z_mm": [round(box.zmin, 3), round(box.zmax, 3)],
            "the_x_mm": [round(box.xmin, 3), round(box.xmax, 3)],
            "the_y_mm": [round(box.ymin, 3), round(box.ymax, 3)],
        })
        print("   %-30s %10.1f mm^3  %7.1f g  -> %s"
              % (name, volume, volume * 7.98e-3, path.name))

    print()
    print("THE KIT: %d parts, %.1f g of 316L"
          % (len(entries), sum(e["the_mass_g_316L"] for e in entries)))
    print()
    print("THE CLEARANCE CUTS that were applied:")
    for name, cleared in sorted(cleared_log.items()):
        print("   %-30s %s" % (name, ", ".join(cleared)))

    MANIFEST.write_text(json.dumps({
        "the_kit": entries,
        "the_total_mass_g_316L": round(
            sum(e["the_mass_g_316L"] for e in entries), 3),
        "the_material": "316L stainless, density 7.98 g/cm^3",
        "the_sealing_principle": (
            "every sealing joint is modelled with a deliberate "
            "interference (the squeeze of an O-ring or a press fit), "
            "because a line-to-line fit leaves a numerical gap that the "
            "boolean flood fill reads as a leak"),
        "the_clearance_cuts": cleared_log,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print()
    print("written: %s" % MANIFEST.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
