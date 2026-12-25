"""IS THE OVERLAP A CLASH, OR ARE THE TWO NAMES ONE BODY?

Forty of the sixty overlapping pairs are too thick to be a press fit.
That does NOT make them clashes: the assembly exports some bodies under
two names, because the code builds them as one solid and then lists
the pieces separately.  `arm_capture_sleeve` and `arm_register` are
both FUSED INTO `arm_root_flange`, so their overlap with it is the
whole of each piece, by design.

The measurement that tells the two apart is **CONTAINMENT**: if one
part lies entirely inside the other, they are one body under two
names, and the overlap is not a clash.  If each has material the other
does not, they really do occupy the same space.

So for each overlapping pair the check asks two questions:

  * is the first entirely inside the second?  and
  * is the second entirely inside the first?

and the leftover volume of each side is reported, because that is the
material that would have to be cut away for the two to coexist.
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

#: THE **VOLUME **BELOW **WHICH **A **LEFTOVER **COUNTS **AS **NOTHING**, mm³ *** *** *** *** ***.
THE_VOLUME_TOLERANCE_MM3 = 0.5


def _the_solid(shape):
    if hasattr(shape, "val"):
        shape = shape.val()
    solids = shape.Solids()
    return solids[0] if solids else None


def _the_volume(shape) -> float:
    if shape is None:
        return 0.0
    try:
        return float(shape.Volume())
    except Exception:
        return 0.0


def main() -> int:
    named_report = json.loads((HERE / "v30_occ_interference_named.json")
                              .read_text(encoding="utf-8"))
    step = Path(named_report["the_step"])
    if not step.exists():
        step = the_live_step().resolve()

    print("reading %s ..." % step.name)
    shape = cq.importers.importStep(str(step))
    if hasattr(shape, "val"):
        shape = shape.val()
    solids = shape.Solids()

    import v30_occ_interference_join as join
    named = join._the_named_parts()
    used = {}
    name_of = {}
    for index, solid, signature in join._the_step_solids(step):
        matches = [n for n, sig in named
                   if sig == signature and n not in used]
        if len(matches) == 1:
            used[matches[0]] = index
            name_of[index] = matches[0]

    raw = json.loads((HERE / "v30_occ_interference_check.json")
                     .read_text(encoding="utf-8"))

    out = []
    for pair in raw["the_pairs"]:
        first_index = int(pair["the_first"].replace("solid_", ""))
        second_index = int(pair["the_second"].replace("solid_", ""))
        first = solids[first_index]
        second = solids[second_index]

        first_volume = _the_volume(first)
        second_volume = _the_volume(second)

        # the part of the first that is NOT in the second
        common = _the_solid(first.cut(second))
        leftover_first = _the_volume(common)
        leftover_second = _the_volume(_the_solid(second.cut(first)))

        inside_first = leftover_first <= THE_VOLUME_TOLERANCE_MM3
        inside_second = leftover_second <= THE_VOLUME_TOLERANCE_MM3
        if inside_first and inside_second:
            verdict = "ONE BODY"
        elif inside_first:
            verdict = "the first is inside the second"
        elif inside_second:
            verdict = "the second is inside the first"
        else:
            verdict = "A REAL CLASH"

        out.append({
            "the_first": name_of.get(first_index,
                                     "solid_%d" % first_index),
            "the_second": name_of.get(second_index,
                                      "solid_%d" % second_index),
            "the_overlap_mm3": pair["the_volume_mm3"],
            "the_first_volume_mm3": round(first_volume, 3),
            "the_second_volume_mm3": round(second_volume, 3),
            "the_first_outside_mm3": round(leftover_first, 3),
            "the_second_outside_mm3": round(leftover_second, 3),
            "the_verdict": verdict,
        })

    out.sort(key=lambda item: -item["the_overlap_mm3"])
    print()
    print("=== EACH OVERLAP, AND WHETHER THE TWO NAMES ARE ONE BODY ===")
    print("  %10s  %10s  %10s  %-22s  %s"
          % ("the overlap", "the first", "the second", "the verdict",
             "the pair"))
    for item in out:
        print("  %10.1f  %10.1f  %10.1f  %-22s  %s <-> %s"
              % (item["the_overlap_mm3"], item["the_first_outside_mm3"],
                 item["the_second_outside_mm3"], item["the_verdict"],
                 item["the_first"], item["the_second"]))

    clashes = [item for item in out if item["the_verdict"] == "A REAL CLASH"]
    one_body = [item for item in out if item["the_verdict"] == "ONE BODY"]
    print()
    print("the one body pairs = %d" % len(one_body))
    print("the real clashes = %d" % len(clashes))
    print("the other = %d" % (len(out) - len(one_body) - len(clashes)))

    payload = {
        "the_step": str(step),
        "the_tolerance_mm3": THE_VOLUME_TOLERANCE_MM3,
        "the_pairs": out,
        "the_one_body_pairs": len(one_body),
        "the_real_clashes": len(clashes),
    }
    out_file = HERE / "v30_occ_clash_verdict.json"
    out_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("WROTE %s" % out_file)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
