"""The reference's cross-section reshaping cut: what it really does.

`_build_cable3_cut_solid` is the operation that turns the revolved
polygon into the barrel with a bore. If it is a CONE (a frustum's
complement), then the whole mechanism is explained:

    the revolved polygon  -  the cut cone  =  the measured barrel

and the "bore" is simply the cone's hollow, which is where the elastic
core goes. That would also explain why the core's radius (2.71 mm at the
STL's x=0) and the unit's outer radius (2.00 mm) have a ratio of 0.74,
i.e. the bore is 74 % of the outer radius - the bore is NOT a thin
annulus around a slender core, it is the inside of a conical shell.

This script extracts the reference's function and evaluates it.
"""
import sys
import math
import re
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SRC = Path(r"E:/Spiral_Robots/.worktrees/spiral-soft-arm-v27/design-tool/"
           r"DesignTool.py")
text = SRC.read_text(encoding="utf-8", errors="replace")


def extract(name):
    m = re.search(r"^def %s\(.*?(?=\n^def |\n^class |\Z)" % re.escape(name),
                  text, re.S | re.M)
    if not m:
        return None
    return m.group(0)


for fn in ("_build_cable3_cut_solid", "_build_cable3_cone_cut_solid",
           "_build_cable3_extrude_cut_solid", "_build_frustum_solid",
           "_build_cad_parts"):
    src = extract(fn)
    print()
    print("=" * 78)
    print("def %s" % fn)
    print("=" * 78)
    if src is None:
        print("  NOT FOUND")
        continue
    if fn == "_build_cad_parts":
        # only the 3-cable branch
        i = src.find("not two_cable")
        print(src[max(0, i - 300):i + 2600])
    else:
        print(src)
