"""THE JOIN: THE OCC SOLIDS BACK TO THE PART NAMES.

OpenCASCADE's STEP reader gives no names, so the solid indices cannot be
compared with SolidWorks' report directly.  The join is done on the
GEOMETRY: every solid's volume and centre of mass are matched against
the same quantities read off the assembly the generator builds, and a
part is assigned only when the match is unique.

A join that matches several parts to one solid would make the
cross-check meaningless, so the number of unmatched and ambiguous
solids is reported rather than hidden.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
#: *** AND **THE **STEP **IS **THE **ONE **OF **THE **MACHINE **THAT
#: *** **SHIPS**, *** **AND **IT **IS **NAMED **AFTER **THE **CONTRACT's
#: *** **OWN **SUFFIX** *** **-- **AND **THE **OLD **`SpiRobs_1000mm模块化总装.step`**
#: *** **IS **A **DIFFERENT **MACHINE**, *** **EXPORTED **ON **12-08**, *** **AND
#: *** **ITS **TWELVE **COVER **PANELS **ARE **NOT **THE **v30's** *** *** *** *** ***.
from v30_step_matching import the_live_step  # noqa: E402

import cadquery as cq  # noqa: E402



def _the_signature(shape):
    """The volume and the centre of mass, which together identify a part."""
    volume = 0.0
    for solid in shape.Solids():
        volume += solid.Volume()
    try:
        centre = shape.Center()
        cx, cy, cz = centre.x, centre.y, centre.z
    except Exception:
        cx = cy = cz = 0.0
    return (round(volume, 2), round(cx, 2), round(cy, 2), round(cz, 2))


def _the_step_solids(path: Path):
    shape = cq.importers.importStep(str(path))
    if hasattr(shape, "val"):
        shape = shape.val()
    out = []
    for index, solid in enumerate(shape.Solids()):
        out.append((index, solid, _the_signature(solid)))
    return out


def _the_named_parts():
    """The parts the generator builds, with their signatures."""
    import model_contract as mct
    import v30_machine_contract as vmc
    import generate_v27_assembly as gen
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
#: *** AND **THIS **CHECK **BUILDS **THE **WHOLE **ASSEMBLY**, *** **SO
#: *** **IT **MUST **BUILD **THE **MACHINE **THAT **SHIPS** *** **-- **AND
#: *** **THE **v27's **IS **NOT **IT** *** *** *** *** ***.
    components = gen.build_v27_assembly(contract).components
    out = []
    for name in sorted(components):
        out.append((name, _the_signature(components[name])))
    return out


def _the_named_solids():
    """EVERY **SOLID **OF **EVERY **PART**, *** **WITH **ITS **OWN
    *** **SIGNATURE** *** *** *** *** ***.

    *** AND **A **PART **MAY **BE **A **COMPOUND **OF **SEVERAL **SOLIDS**, ***
    *** **AND **THE **SIGNATURE **OF **THE **WHOLE **PART **THEN **DESCRIBES
    *** **NONE **OF **THE **SOLIDS **IN **THE **STEP** *** **-- **SO **THE
    *** **PER-SOLID **SIGNATURES **ARE **WHAT **A **MATCH **NEEDS** *** *** *** *** ***.
    """
    import model_contract as mct
    import v30_machine_contract as vmc
    import generate_v27_assembly as gen
    contract = mct.load_contract(overlay=vmc.the_v30_machine_contract())
    components = gen.build_v27_assembly(contract).components
    out = []
    for name in sorted(components):
        body = components[name]
        body = body.val() if hasattr(body, "val") else body
        solids = body.Solids() if hasattr(body, "Solids") else [body]
        for index, one in enumerate(solids):
            out.append((name if len(solids) == 1
                        else "%s_%02d" % (name, index + 1),
                        _the_signature(one)))
    return out


def main() -> int:
    step = the_live_step().resolve()
    if not step.exists():
        print("THE STEP FILE DOES NOT EXIST: %s" % step)
        return 1

    print("reading the STEP ...")
    solids = _the_step_solids(step)
    print("the solid count = %d" % len(solids))
    print("building the assembly to name the parts ...")
    named = _the_named_parts()
    print("the named part count = %d" % len(named))

    # the join: a solid is named when exactly one part has the same
    # signature, and the part is used only once.
    used = {}
    joined = {}
    ambiguous = 0
    for index, solid, signature in solids:
        matches = [name for name, sig in named
                   if sig == signature and name not in used]
        if len(matches) == 1:
            used[matches[0]] = index
            joined[index] = matches[0]
        elif len(matches) > 1:
            ambiguous += 1

    print("the joined solids = %d" % len(joined))
    print("the ambiguous solids = %d" % ambiguous)
    print("the unmatched solids = %d"
          % (len(solids) - len(joined) - ambiguous))

    report = json.loads((HERE / "v30_occ_interference_check.json")
                        .read_text(encoding="utf-8"))
    named_pairs = []
    for hit in report["the_pairs"]:
        first = hit["the_first"].replace("solid_", "")
        second = hit["the_second"].replace("solid_", "")
        try:
            first_index = int(first)
            second_index = int(second)
        except ValueError:
            continue
        named_pairs.append({
            "the_first": joined.get(first_index, "solid_%d" % first_index),
            "the_second": joined.get(second_index, "solid_%d" % second_index),
            "the_volume_mm3": hit["the_volume_mm3"],
        })

    # the distinct part PAIRS, which is the thing SolidWorks can be
    # compared against
    pairset = {}
    for pair in named_pairs:
        key = tuple(sorted((pair["the_first"], pair["the_second"])))
        pairset[key] = pairset.get(key, 0) + 1
    print("the distinct part pairs = %d" % len(pairset))

    out = {
        "the_step": str(step),
        "the_solid_count": len(solids),
        "the_joined_count": len(joined),
        "the_ambiguous_count": ambiguous,
        "the_control_ok": report["the_control_ok"],
        "the_tolerance_mm3": report["the_tolerance_mm3"],
        "the_overlapping_solid_pairs": len(named_pairs),
        "the_distinct_part_pairs": len(pairset),
        "the_pairs": named_pairs,
        "the_pair_summary": [{"the_first": k[0], "the_second": k[1],
                               "the_count": v}
                              for k, v in sorted(pairset.items(),
                                                 key=lambda kv: -kv[1])],
    }
    out_file = HERE / "v30_occ_interference_named.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print()
    print("=== THE DISTINCT PART PAIRS ===")
    for entry in out["the_pair_summary"]:
        print("  %3d  %s  <->  %s" % (entry["the_count"], entry["the_first"],
                                      entry["the_second"]))
    print()
    print("WROTE %s" % out_file)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
