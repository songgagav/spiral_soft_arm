"""THE CONTROL THAT MUST DISCRIMINATE: OVERLAP AGAINST SEPARATION.

The first control was two boxes with a known 4000 mm^3 overlap, and
SolidWorks reported ONE interference -- but every reported volume was
0.0000 mm^3 and the two parts listed had the SAME name, so the one
interference it found may have been a part compared with itself, not
the overlap that was built on purpose.

So the control now comes in PAIRS: the same two solids, overlapping
and separated.  A check that can discriminate reports MORE for the
overlapping pair than for the separated pair.  A check that reports the
same count for both is not measuring anything.

The interference's own members are listed as well, because the volume
is reported as zero and it has to be established whether the volume is
really zero or whether the property is being read wrongly.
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


def _the_compound(first_offset, second_offset):
    """Two 40 mm boxes, the second offset from the first."""
    first = cq.Workplane("XY").box(40, 40, 40).translate((0, 0, 0))
    second = cq.Workplane("XY").box(40, 40, 40).translate(second_offset)
    return cq.Compound.makeCompound([first.val(), second.val()])


def main() -> int:
    # ---- the overlapping pair: 20 x 20 x 40 mm of overlap = 16000 mm^3 ----
    overlap = _the_compound((0, 0, 0), (20, 20, 0))
    out_overlap = HERE / "sw_control_overlap.step"
    cq.exporters.export(overlap, str(out_overlap), exportType="STEP")
    print("THE OVERLAPPING PAIR: %s" % out_overlap)
    for i, solid in enumerate(overlap.Solids()):
        print("  solid[%d] the volume = %.3f mm3" % (i, solid.Volume()))
    print("  THE EXPECTED OVERLAP = %.3f mm3" % (20.0 * 20.0 * 40.0))

    # ---- the separated pair: the same two solids, 100 mm apart ----
    apart = _the_compound((0, 0, 0), (100, 100, 0))
    out_apart = HERE / "sw_control_separated.step"
    cq.exporters.export(apart, str(out_apart), exportType="STEP")
    print("THE SEPARATED PAIR: %s" % out_apart)
    for i, solid in enumerate(apart.Solids()):
        print("  solid[%d] the volume = %.3f mm3" % (i, solid.Volume()))
    print("  THE EXPECTED OVERLAP = 0.000 mm3")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
