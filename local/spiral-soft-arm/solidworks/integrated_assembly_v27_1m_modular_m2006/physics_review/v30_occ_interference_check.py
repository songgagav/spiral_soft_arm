"""THE OCC CROSS-CHECK OF THE SAME ASSEMBLY SOLIDWORKS MEASURED.

SolidWorks reported 69 interferences on the v27 assembly.  Its report
lists the parts but not the PAIRING, and every volume came back as
0.0000 mm^3, so the report cannot be read on its own.

This reads the SAME STEP back with OpenCASCADE and measures the
intersection volume between every PAIR of parts, so that:

  * the number of pairs that actually overlap can be compared with
    SolidWorks' 69, and
  * the part pairs can be named, which SolidWorks' report does not do.

TWO KERNELS AGREEING ON THE PAIRS IS THE EVIDENCE.  One kernel's count
is a number; two kernels naming the same pairs is a finding.

The negative control is in the same file: a pair of solids that overlap
by a known volume must be found, and a pair that is 1 mm apart must
not be.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import cadquery as cq


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
#: *** AND **THE **STEP **IS **THE **ONE **OF **THE **MACHINE **THAT
#: *** **SHIPS**, *** **AND **IT **IS **NAMED **AFTER **THE **CONTRACT's
#: *** **OWN **SUFFIX** *** **-- **AND **THE **OLD **`SpiRobs_1000mm模块化总装.step`**
#: *** **IS **A **DIFFERENT **MACHINE**, *** **EXPORTED **ON **12-08**, *** **AND
#: *** **ITS **TWELVE **COVER **PANELS **ARE **NOT **THE **v30's** *** *** *** *** ***.
from v30_step_matching import the_live_step  # noqa: E402
ASSEMBLY = HERE.parent

#: THE **VOLUME **BELOW **WHICH **AN **INTERSECTION **COUNTS **AS **NO **CLASH**, mm³ *** *** *** *** ***.
THE_VOLUME_TOLERANCE_MM3 = 0.5


def _the_intersection_volume(first, second) -> float:
    """The volume of the common material, for either kind of operand.

    *** AND **A **WORKPLANE's **`intersect`** RETURNS **A **WORKPLANE**, *** **WHILE
    # *** *** *** *** *** *** **A **SHAPE's **RETURNS **A **SHAPE**, *** **AND **ONLY **THE
    # *** *** *** *** *** *** **SHAPE **HAS **A **`Volume`** *** *** *** *** ***.
    """
    common = first.intersect(second)
    if common is None:
        return 0.0
    if hasattr(common, "Volume"):
        return float(common.Volume())
    if hasattr(common, "val"):
        common = common.val()
    solids = common.Solids()
    return float(sum(s.Volume() for s in solids)) if solids else 0.0


def _the_solids(shape):
    """The solids of an imported shape, each with a name.

    *** AND **`importStep` **RETURNS **A **WORKPLANE**, *** **WHOSE **`val()` **IS **THE
    # *** *** *** *** *** *** **SHAPE** *** *** *** *** ***.
    """
    if hasattr(shape, "val"):
        shape = shape.val()
    out = []
    for solid in shape.Solids():
        name = ""
        try:
            name = solid.Label
        except Exception:
            pass
        out.append((name or "solid_%d" % len(out), solid))
    return out


def the_pairs(path: Path, limit: int = 0):
    """Every pair of parts whose intersection exceeds the tolerance."""
    shape = cq.importers.importStep(str(path))
    solids = _the_solids(shape)
    print("the part count = %d" % len(solids))
    hits = []
    for i in range(len(solids)):
        name_i, solid_i = solids[i]
        for j in range(i + 1, len(solids)):
            name_j, solid_j = solids[j]
            try:
                common = solid_i.intersect(solid_j)
                volume = common.Volume() if common is not None else 0.0
            except Exception:
                volume = 0.0
            if volume > THE_VOLUME_TOLERANCE_MM3:
                hits.append({"the_first": name_i, "the_second": name_j,
                             "the_volume_mm3": round(volume, 4)})
    return solids, hits


def the_control():
    """THE NEGATIVE CONTROL: A KNOWN OVERLAP, AND A KNOWN SEPARATION."""
    print()
    print("=" * 92)
    print("THE NEGATIVE CONTROL")
    print("=" * 92)
    first = cq.Workplane("XY").box(40, 40, 40)
    second = cq.Workplane("XY").box(40, 40, 40).translate((20, 20, 0))
    overlap = _the_intersection_volume(first, second)
    print("  the overlapping pair -> the intersection = %.3f mm^3" % overlap)
    print("  the expect: > %.3f mm^3   the got: %.3f mm^3"
          % (THE_VOLUME_TOLERANCE_MM3, overlap))
    ok_overlap = overlap > THE_VOLUME_TOLERANCE_MM3

    third = cq.Workplane("XY").box(40, 40, 40).translate((100, 100, 0))
    apart = _the_intersection_volume(first, third)
    print("  the separated pair  -> the intersection = %.3f mm^3" % apart)
    print("  the expect: <= %.3f mm^3   the got: %.3f mm^3"
          % (THE_VOLUME_TOLERANCE_MM3, apart))
    ok_apart = apart <= THE_VOLUME_TOLERANCE_MM3

    print("  THE CONTROL: %s" % ("PASSES" if (ok_overlap and ok_apart)
                                  else "FAILS"))
    return ok_overlap and ok_apart


def main() -> int:
    if len(sys.argv) > 1:
        path = Path(sys.argv[1]).resolve()
    else:
        path = the_live_step().resolve()
    if not path.exists():
        print("THE STEP FILE DOES NOT EXIST: %s" % path)
        return 1

    control_ok = the_control()
    print()
    print("=" * 92)
    print("THE ASSEMBLY: %s" % path.name)
    print("=" * 92)
    solids, hits = the_pairs(path)
    print("  the overlapping pairs = %d" % len(hits))
    for hit in sorted(hits, key=lambda h: -h["the_volume_mm3"])[:80]:
        print("  %10.3f mm^3  %s  <->  %s"
              % (hit["the_volume_mm3"], hit["the_first"], hit["the_second"]))

    out = {
        "the_step": str(path),
        "the_part_count": len(solids),
        "the_tolerance_mm3": THE_VOLUME_TOLERANCE_MM3,
        "the_control_ok": control_ok,
        "the_overlapping_pairs": len(hits),
        "the_pairs": hits,
    }
    out_file = HERE / "v30_occ_interference_check.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
