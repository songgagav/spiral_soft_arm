"""RE-MEASURE WHAT SOLIDWORKS EXPORTED — THE TWO-KERNEL CROSS-CHECK.

This is the independent verification. The original geometry was built
with OpenCASCADE; SolidWorks imported it and exported it back; OCC
now reads SolidWorks' own output and measures it. If the volume
matches, SolidWorks' import was faithful.

The comparison is per-part where the file has parts, and in total
for the assembly. The total is the meaningful number: the assembly
is 140 parts, and a single bad import would show up as a volume
difference even if the part count were right.
"""
from __future__ import annotations
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import cadquery as cq

HERE = Path(__file__).resolve().parent
ASSEMBLY = HERE.parent
OUT = HERE / "sw_roundtrip"


def load(path):
    return cq.importers.importStep(str(path))


def the_solids(shape):
    out = []
    try:
        out = list(shape.Solids())
    except Exception:
        try:
            out = [shape]
        except Exception:
            out = []
    return out


def measure(path):
    """The volume, the solid count and the bounding box of a STEP."""
    shape = load(path)
    solids = the_solids(shape)
    total = 0.0
    for s in solids:
        try:
            total += s.Volume()
        except Exception:
            pass
    try:
        bb = shape.val().BoundingBox()
        bbox = (bb.xlen, bb.ylen, bb.zlen)
        centre = (bb.center.x, bb.center.y, bb.center.z)
    except Exception:
        bbox = None
        centre = None
    return len(solids), total, bbox, centre, shape


def main() -> int:
    print("=" * 78)
    print("THE TWO-KERNEL CROSS-CHECK")
    print("=" * 78)
    if not OUT.exists():
        print("   no exported files in %s" % OUT)
        return 1

    pairs = [
        ("the sealing kit's cartridge",
         ASSEMBLY / "sealing_kit_v29" / "v29_seal_cartridge_01.step",
         OUT / "v29_seal_cartridge_01_from_sw.step"),
        ("a print segment (STL)",
         ASSEMBLY / "SpiRobs_v27_打印段01_单元01-05.step",
         OUT / "SpiRobs_v27_打印段01_单元01-05_from_sw.step"),
        ("the drive base",
         ASSEMBLY / "SpiRobs_v27_固定传动密封基座.step",
         OUT / "SpiRobs_v27_固定传动密封基座_from_sw.step"),
        ("the whole V27 assembly",
         ASSEMBLY / "SpiRobs_v27_1m模块化总装.step",
         OUT / "SpiRobs_v27_1m模块化总装_from_sw.step"),
    ]

    print()
    print("%-26s %14s %14s %10s" % ("", "the original", "from SolidWorks",
                                   "the error"))
    print("-" * 78)
    for label, original, exported in pairs:
        if not exported.exists():
            print("   %-26s (not exported)" % label)
            continue
        try:
            n0, v0, b0, c0, _ = measure(original)
        except Exception as exc:
            v0 = None
            n0 = "?"
            print("   %-26s the original raised: %s" % (label, exc))
        try:
            n1, v1, b1, c1, _ = measure(exported)
        except Exception as exc:
            print("   %-26s the export raised: %s" % (label, exc))
            continue
        if v0 is None:
            print("   %-26s %d solids %14.3f mm^3   (no original)"
                  % (label, n1, v1))
            continue
        err = v1 - v0
        print("   %-26s %3d solids %14.3f   %3d solids %14.3f   %+9.4f"
              % (label, n0, v0, n1, v1, err))
        if b0 and b1:
            print("        the bounding box  %8.2f x %8.2f x %8.2f  ->  "
                  "%8.2f x %8.2f x %8.2f"
                  % (b0[0], b0[1], b0[2], b1[0], b1[1], b1[2]))
            print("        the centre         (%8.2f, %8.2f, %8.2f) -> "
                  "(%8.2f, %8.2f, %8.2f)"
                  % (c0[0], c0[1], c0[2], c1[0], c1[1], c1[2]))
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
