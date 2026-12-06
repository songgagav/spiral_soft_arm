"""Generate a minimal clean STEP file to test whether SolidWorks' STEP translator works at all."""
import sys
from pathlib import Path

out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "clean_box.step"

import cadquery as cq

# simple box with a hole - clean OCC export, ASCII names only
r = (cq.Workplane("XY").box(20, 30, 40)
     .faces(">Z").hole(6))
cq.exporters.export(r, str(out), exportType="STEP")
print("wrote", out, out.stat().st_size, "bytes")
