"""DOES THE NEW ASSEMBLY DIFFER FROM THE OLD ONE, SOLID BY SOLID?

The interference check returned the SAME 160 solids, the SAME 60 pairs
and the SAME volumes on the new assembly as on the stale one, even
though the file grew by six megabytes.  Either the change does not
touch the interference set -- which is possible, because the bosses
stand on the panels' inner faces and touch nothing -- or the two files
are not what their names say.

So the two are compared directly: every solid's volume in one against
every solid's volume in the other, matched on the centre of mass.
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
ROOT = HERE.parent

OLD = ROOT / "SpiRobs_v27_1m模块化总装.step"
NEW = ROOT / "SpiRobs_1000mm模块化总装.step"


def _the_solids(path: Path):
    shape = cq.importers.importStep(str(path))
    if hasattr(shape, "val"):
        shape = shape.val()
    out = []
    for solid in shape.Solids():
        try:
            centre = solid.Center()
            cx, cy, cz = centre.x, centre.y, centre.z
        except Exception:
            cx = cy = cz = 0.0
        out.append((round(cx, 2), round(cy, 2), round(cz, 2),
                    round(solid.Volume(), 3)))
    return out


def main() -> int:
    print("reading the old one ...")
    old = _the_solids(OLD)
    print("  the solid count = %d" % len(old))
    print("reading the new one ...")
    new = _the_solids(NEW)
    print("  the solid count = %d" % len(new))

    old_map = {}
    for cx, cy, cz, volume in old:
        old_map.setdefault((cx, cy, cz), []).append(volume)
    new_map = {}
    for cx, cy, cz, volume in new:
        new_map.setdefault((cx, cy, cz), []).append(volume)

    changed = 0
    added = 0
    removed = 0
    print()
    print("=== THE SOLIDS WHOSE VOLUME CHANGED ===")
    for key in sorted(set(old_map) | set(new_map)):
        old_volumes = sorted(old_map.get(key, []))
        new_volumes = sorted(new_map.get(key, []))
        if old_volumes == new_volumes:
            continue
        if not old_volumes:
            added += len(new_volumes)
            print("  ADDED   at %s  the volume = %s"
                  % (key, new_volumes))
            continue
        if not new_volumes:
            removed += len(old_volumes)
            print("  REMOVED at %s  the volume = %s"
                  % (key, old_volumes))
            continue
        changed += 1
        if changed <= 40:
            print("  CHANGED at %s  the old = %s  the new = %s"
                  % (key, old_volumes, new_volumes))
    print()
    print("the changed solids = %d" % changed)
    print("the added solids = %d" % added)
    print("the removed solids = %d" % removed)
    print("the identical solids = %d"
          % (len(old) - changed - removed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
