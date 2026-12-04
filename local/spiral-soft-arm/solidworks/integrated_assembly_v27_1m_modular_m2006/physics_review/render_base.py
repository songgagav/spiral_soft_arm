"""Render a closeup of the drive/spool base area of the full assembly.

The assembly spans Z from -316.5 mm (drive/spool base) to +1000 mm (tip).
This renders the lower part (base + first arm segment) so the drive/spool
area is legible.
"""
import json
import sys
from pathlib import Path

import step_report as sr
from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone

HERE = Path(__file__).parent
OUT = HERE / "occ_out"

PALETTE = [
    (0.20, 0.45, 0.75), (0.85, 0.40, 0.20), (0.30, 0.65, 0.35),
    (0.75, 0.30, 0.55), (0.90, 0.70, 0.20), (0.45, 0.40, 0.70),
    (0.25, 0.65, 0.70), (0.65, 0.55, 0.40), (0.55, 0.55, 0.55),
]


def main():
    src = HERE / "ascii_2.step"
    r = STEPControl_Reader()
    if r.ReadFile(str(src)) != IFSelect_RetDone:
        print("read failed")
        return 1
    r.TransferRoots()
    shape = r.OneShape()
    solids = sr.collect_solids(shape)
    stats = [sr.solid_stats(s) for s in solids]
    bb = [min(s["bbox"][0] for s in stats), min(s["bbox"][1] for s in stats),
          min(s["bbox"][2] for s in stats), max(s["bbox"][3] for s in stats),
          max(s["bbox"][4] for s in stats), max(s["bbox"][5] for s in stats)]
    print("bbox", [round(v, 2) for v in bb])

    # Base / drive / spool closeup: keep only the solids that live in the
    # lower part of the assembly (the drive/base/spool region).  Rendering
    # only those gives a genuine closeup - a camera zoom cannot, because
    # ResetCamera() always refits the whole scene.
    z_lo, z_hi = bb[2], bb[5]
    cut = 64.0   # the fixed base / drive / spool sub-assembly region (Z <= 64 mm)

    sel = [i for i, st in enumerate(stats) if st["bbox"][5] <= cut]
    print(f"base solids: {len(sel)} of {len(solids)} (z <= {cut:.1f} mm)")

    sub = [solids[i] for i in sel]
    sub_stats = [stats[i] for i in sel]
    sbb = [min(s["bbox"][0] for s in sub_stats), min(s["bbox"][1] for s in sub_stats),
           min(s["bbox"][2] for s in sub_stats), max(s["bbox"][3] for s in sub_stats),
           max(s["bbox"][4] for s in sub_stats), max(s["bbox"][5] for s in sub_stats)]
    print("base bbox", [round(v, 2) for v in sbb])

    parts = sr.build_vtk(sub, PALETTE)
    print("rendered actors:", len(parts))

    focal = ((sbb[0] + sbb[3]) / 2.0, (sbb[1] + sbb[4]) / 2.0, (sbb[2] + sbb[5]) / 2.0)

    p1 = OUT / "ascii_2_base_drive_closeup.png"
    sr.render(parts, p1, camera_dir=(-1.0, -1.0, -0.45), focal=focal,
              zoom=1.0, width=1800, height=1400)
    print("wrote", p1)

    p2 = OUT / "ascii_2_base_drive_topview.png"
    sr.render(parts, p2, camera_dir=(0.0, 0.0, -1.0), focal=focal,
              zoom=1.0, width=1600, height=1600)
    print("wrote", p2)

    info = {
        "source": str(src),
        "bbox_mm": bb,
        "base_closeup_z_range_mm": [z_lo, cut],
        "base_solid_count": len(sel),
        "png": str(p1),
        "topview_png": str(p2),
        "note": "Rendered with OpenCASCADE tessellation + VTK offscreen. "
                "NOT a SolidWorks screenshot - SolidWorks cannot import this STEP "
                "on this machine.",
    }
    (OUT / "base_closeup_info.json").write_text(
        json.dumps(info, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
