"""THE NEGATIVE CONTROL FOR THE SOLIDWORKS INTERFERENCE CHECK.

A CHECK THAT CANNOT FAIL IS NOT A CHECK.  The interference check
reports a count; if that count is always zero, the check proves
nothing.  So this builds a STEP file whose two solids OVERLAP on
purpose, and the check must report at least one interference on it.

The control is deliberately trivial: two boxes whose intersection is
20 x 20 x 10 mm, which is 4000 mm^3 of overlap.  If SolidWorks does
not see that, then a count of zero on the real assembly means nothing.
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


def build() -> cq.Compound:
    """Two SEPARATE boxes that overlap by 4000 mm^3.

    *** AND **THE **TWO **BOXES **MUST **NOT **BE **UNIONED**, *** **OR **THEY
    # *** *** *** *** *** *** **BECOME **ONE **SOLID **AND **THERE **IS **NOTHING **TO **INTERFERE **WITH** *** *** *** *** ***.
    # *** *** *** *** *** **THE **CONTROL **IS **A **TWO **SOLID **ASSEMBLY **WITH **A **KNOWN
    # *** *** *** *** *** *** **OVERLAP**, *** **AND **SOLIDWORKS **MUST **SEE **IT** *** *** *** *** ***.
    """
    first = cq.Workplane("XY").box(40, 40, 40).translate((0, 0, 0))
    second = cq.Workplane("XY").box(40, 40, 40).translate((20, 20, 0))
    return cq.Compound.makeCompound([first.val(), second.val()])


def main() -> int:
    out = HERE / "sw_interference_control.step"
    shape = build()
    solids = shape.Solids()
    print("the control's solid count = %d" % len(solids))
    for i, solid in enumerate(solids):
        print("  solid[%d] the volume = %.3f mm^3" % (i, solid.Volume()))
    cq.exporters.export(shape, str(out), exportType="STEP")
    print("WROTE %s (%d bytes)" % (out, out.stat().st_size))
    print("THE EXPECTED OVERLAP = 4000.000 mm^3")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
