"""Are the electronics bay and the motor chamber ONE dry volume?

Both read TRAPPED, which means neither reaches the sea. But if they
are the same pocket, then water in one gets into the other, and the
glands (G1) are not separating the two. This reports whether the two
probes are in the same free-space component, and if not, where the
two meet.
"""
from __future__ import annotations
import math, pickle, sys
from pathlib import Path
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
CACHE = HERE.parent / "diag_assembly.pkl"


def main() -> int:
    import _v29_sealing_design as design

    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]
    new_parts, _ = design.build_all_parts(comp)

    space = cq.Solid.makeCylinder(250.0, 340.0, cq.Vector(0, 0, -260.0))
    for name, solid in list(comp.items()) + list(new_parts.items()):
        if name in design.PHANTOMS:
            continue
        try:
            space = space.cut(solid)
        except Exception:
            continue
    try:
        space = space.clean()
    except Exception:
        pass
    pockets = list(space.Solids())
    print("the free space has %d pockets" % len(pockets))

    index = {}
    for i, pocket in enumerate(pockets):
        for label, point in (("the bay", design.BAY_PROBE),
                             ("the chamber", design.CHAMBER_PROBE)):
            try:
                if pocket.isInside(cq.Vector(*point)):
                    index[label] = i
            except Exception:
                continue
    print("   the bay is in pocket %s" % index.get("the bay"))
    print("   the chamber is in pocket %s" % index.get("the chamber"))
    if index.get("the bay") == index.get("the chamber"):
        print("   -> THEY ARE THE SAME VOLUME")
    else:
        print("   -> they are separate volumes")

    for label, i in index.items():
        b = pockets[i].BoundingBox()
        print("   %s: %8.3f L  z %8.2f..%8.2f"
              % (label, pockets[i].Volume() / 1e6, b.zmin, b.zmax))

    # where do they come closest? the minimum distance between the two
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    if len(index) == 2 and index["the bay"] != index["the chamber"]:
        solver = BRepExtrema_DistShapeShape(
            pockets[index["the bay"]].wrapped,
            pockets[index["the chamber"]].wrapped)
        solver.Perform()
        print("   the minimum distance between the two: %.4f mm"
              % solver.Value())
    return 0


if __name__ == "__main__":
    sys.exit(main())
