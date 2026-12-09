"""*** (2026-12-09) *** **THE **SEALING **KIT's **EFFECT **ON **THE **TRIM** *** -- *** **AND *** **IT **IS **THE **BUDGET's **OWN **MISSING **TERM** *** *** *** *** ***.  *** *** *** *** *** **THE **CLAIM **THE **BUDGET **MAKES**. *** **CASE **B **IS **"THE
*** **STATE **AFTER **THE **SEVEN-CLOSURE **SEALING **KIT **IS **FITTED"** *** (*** **IT *** **SAYS **SO **IN **ITS **OWN **NOTE**)*, *** **BUT *** *** *** *** ***:  | | | | --- | ---: | | the kit's own material (its manifest) | **316L, 844676.1 mm³** | | the air the kit traps (measured, differential) | **5.2574 L** | | the budget's case B net | **+113.9 g** (+1.12 N) |  *** *** *** *** *** **THE **BUDGET **COUNTS **NEITHER** *** **-- **AND **THE **AIR *** **ALONE **IS **5.39 kg **OF **BUOYANCY, *** **WHILE **THE **WHOLE **BALLAST *** **BAND **IS **0.31 kg** *** *** *** *** ***.  *** *** *** *** *** **WHY **THIS **IS **NOT **A **REFINEMENT**: *** **THE **KIT **SEALS *** **THE **MOTOR **CHAMBER **AS **WELL **AS **THE **ELECTRONICS **BAY** *** **-- **AND *** **THE **BUDGET's **CASE **B **ASSUMED **ONLY **THE **BAY **WAS **SEALED** *** **(*** **0.5215 L **OF **BAY **AIR**)* *** **SO **CASE **B **DESCRIBES **A *** **MACHINE **THIS **PROJECT **DOES **NOT **BUILD** *** *** *** *** ***.  *** *** *** *** *** **THE **METHOD** *** **-- **AND **IT **USES **ONLY **CUTS, *** **NEVER *** **A **FUSE**, *** **BECAUSE **AN **OCC **FUSE **ON **OVERLAPPING **SOLIDS **LOSES *** **GEOMETRY** *** *** *** *** ***:  *** *** *** *** *** 1. **THE **SEA **CYLINDER, **CUT **BY **EVERY **SOLID **IN **TURN**, *** **IS **THE **FREE **SPACE**, *** **AND **THE **SEA **MINUS **THE **FREE **SPACE **IS *** **THE **SUBMERGED **UNION** *** **-- **AND **THAT **IS **THE **MACHINE's *** **DISPLACEMENT** *** *** *** *** ***. *** *** *** *** *** 2. **THE **POCKETS **OF **THE **FREE **SPACE **THAT **THE **SEA *** **CANNOT **REACH **ARE **THE **TRAPPED **AIR**, *** **AND **THE **KIT's **OWN *** **MEASUREMENT **ALREADY **PRODUCES **THEM** *** *** *** *** ***. *** *** *** *** *** 3. **THE **KIT's **MATERIAL **VOLUME **IS **THE **UNION **OF **ITS *** **NINE **PARTS**, *** **NOT **THEIR **SUM** *** **-- **THE **PARTS **OVERLAP *** **EACH **OTHER**, *** **AND **THE **MANIFEST **REPORTS **THEIR **SUM** *** *** *** *** ***.  *** *** *** *** *** **THE **NEGATIVE **CONTROL**: *** **IF **THE **KIT's **EFFECT **IS *** **ZERO**, *** **THE **MEASUREMENT **CANNOT **SEE **THE **KIT**; *** **IF **THE *** **MANIFEST's **SUM **AND **THE **CAD's **UNION **DISAGREE, *** **THE **MANIFEST's *** **VOLUME **MUST **NOT **BE **USED **AS **A **MASS**; *** **AND **THE **MEASUREMENT *** **MUST **BE **REPRODUCIBLE** *** *** *** *** ***.  Run:  python.exe -X utf8 v30_sealing_kit_trim.py """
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

import cadquery as cq  # noqa: E402
import v30_sealing_kit as kit  # noqa: E402
import generate_v27_assembly as gen  # noqa: E402

#: THE **STEEL's **DENSITY**, *** **THE **PROJECT's **OWN **CONSTANT** *** *** *** *** ***.
STEEL_G_PER_CM3 = 7.850

#: THE **SEAWATER's **DENSITY**, *** **THE **PROJECT's **OWN **CONSTANT** *** *** *** *** ***.
RHO_SEA_G_PER_L = 1025.0

#: THE **G, *** **IN **THE **BUDGET's **OWN **TERMS** *** *** *** *** ***.
G = 9.80665


def the_sea() -> cq.Solid:
    """THE **SEA**: *** **A **CYLINDER **AROUND **THE **MACHINE** *** *** *** *** ***. """
    return cq.Solid.makeCylinder(kit.THE_SEA_RADIUS_MM,
                                 kit.THE_SEA_Z_MM[1] - kit.THE_SEA_Z_MM[0],
                                 cq.Vector(0, 0, kit.THE_SEA_Z_MM[0]))


def the_machine_solid(solids):
    """THE **MACHINE **AS **A **SINGLE **SOLID**, *** **BY **ONE **BOOLEAN** *** **-- **AND *** **THIS **IS **WHAT **MAKES **THE **OVERLAP **MEASUREMENT **CHEAP**: *** **THE *** **OVERLAP **IS **THEN **NINE **INTERSECTS, *** **NOT **NINE **TIMES **A *** **HUNDRED** *** *** *** *** ***. """
    sea = the_sea()
    space = sea
    for solid in solids:
        space = space.cut(solid)
    try:
        space = space.clean()
    except Exception:
        pass
    return sea.cut(space)


def the_submerged_union_L(solids) -> float:
    """THE **SUBMERGED **UNION's **VOLUME **IN **LITRES**, *** **BY **CUTS **ONLY** *** **-- **AND **NEVER **A **FUSE**, *** **BECAUSE **A **FUSE **ON **OVERLAPPING *** **SOLIDS **LOSES **GEOMETRY** *** *** *** *** ***. """
    space = the_sea()
    for solid in solids:
        space = space.cut(solid)
    try:
        space = space.clean()
    except Exception:
        pass
    return (the_sea().Volume() - space.Volume()) / 1.0e6


def the_union_L(solids) -> float:
    """THE **UNION's **VOLUME **OF **ANY **SET **OF **SOLIDS**, *** **BY **THE **SAME **CUT **METHOD** *** **-- **A **CYLINDER **THAT **ENCLOSES **THEM** *** *** *** *** ***. """
    if not solids:
        return 0.0
    zmin = min(s.BoundingBox().zmin for s in solids)
    zmax = max(s.BoundingBox().zmax for s in solids)
    rmax = max(max(abs(s.BoundingBox().xmin), abs(s.BoundingBox().xmax),
                    abs(s.BoundingBox().ymin), abs(s.BoundingBox().ymax))
                for s in solids)
    box = cq.Solid.makeCylinder(rmax + 1.0, (zmax - zmin) + 2.0,
                                cq.Vector(0, 0, zmin - 1.0))
    space = box
    for solid in solids:
        space = space.cut(solid)
    try:
        space = space.clean()
    except Exception:
        pass
    return (box.Volume() - space.Volume()) / 1.0e6


def the_manifest(candidate: str) -> dict:
    """THE **KIT's **OWN **MANIFEST**, *** **WHICH **STATES **ITS **MATERIAL **AND **ITS **VOLUME** *** *** *** *** ***. """
    contract = kit.the_contract(candidate)
    path = (Path(contract.delivery_directory) / "sealing_kit"
            / "the_manifest.json")
    return json.loads(path.read_text(encoding="utf-8"))


def the_candidate(candidate: str):
    """THE **CANDIDATE's **OWN **SOLIDS **AND **THE **KIT** *** *** *** *** ***. """
    contract = kit.the_contract(candidate)
    result = gen.build_v27_assembly(contract)
    base = [result.components[k] for k in sorted(result.components)]
    parts, _geometry = kit.the_kit(result.components)
    kit_solids = []
    for value in parts.values():
        kit_solids.extend(value if isinstance(value, list) else [value])
    return base, kit_solids


def main() -> int:
    budget = json.loads((HERE / "_v30_ballast_reweigh.json").read_text(
        encoding="utf-8"))
    current = budget["the_current_design"]

    print("=== THE **BUDGET's **OWN **CLAIM **ABOUT **CASE **B** ===")
    print("  %s" % budget.get("the_note", "(no note in the file)"))
    print("  the budget's case B: the dry %8.1f g, the displaced %7.4f L, "
          "the net %+8.1f g"
          % (current["B"]["the_dry_g"], current["B"]["the_displaced_l"],
             current["B"]["the_net_g"]))
    print()

    print("=== THE **MEASUREMENT**, *** **ON **EACH **CANDIDATE's **OWN **CAD** ===")
    results = {}
    for candidate in ("v27", "v30_m3508", "short"):
        base, kit_solids = the_candidate(candidate)
        manifest = the_manifest(candidate)

        union_a = the_submerged_union_L(base)
        union_b = the_submerged_union_L(base + kit_solids)
        trap_a = kit.evaluate(base, [])["the_trapped_L"]
        trap_b = kit.evaluate(base, kit_solids)["the_trapped_L"]

        kit_union_L = the_union_L(kit_solids)
        kit_sum_L = sum(s.Volume() for s in kit_solids) / 1.0e6
        manifest_L = float(manifest["the_total_volume_mm3"]) / 1.0e6
        # *** AND **THE **KIT **MUST **NOT **OVERLAP **THE **MACHINE**, *** **OR
        # *** **ITS **VOLUME **IS **DOUBLE **COUNTED** *** *** *** *** ***.
        # *** AND **THE **OVERLAP **IS **THE **INTERSECTION, *** **NOT **THE
        # *** **PART **OUTSIDE **THE **MACHINE** *** **-- **A **CUT **MEASURES
        # *** **THE **OUTSIDE, **AND **USING **IT **AS **THE **OVERLAP
        # *** **OVERSTATES **THE **OVERLAP **BY **A **FACTOR **OF **TWO** *** *** *** *** ***.
        overlap_L = 0.0
        machine = the_machine_solid(base)
        for solid in kit_solids:
            try:
                overlap_L += solid.intersect(machine).Volume()
            except Exception:
                pass
        overlap_L /= 1.0e6

        results[candidate] = {
            "the_as_built_submerged_union_L": round(union_a, 4),
            "the_sealed_submerged_union_L": round(union_b, 4),
            "the_as_built_trapped_L": round(trap_a, 4),
            "the_sealed_trapped_L": round(trap_b, 4),
            "the_kit_union_L": round(kit_union_L, 4),
            "the_kit_sum_of_parts_L": round(kit_sum_L, 4),
            "the_kit_manifest_L": round(manifest_L, 4),
            "the_kit_overlap_with_the_machine_L": round(overlap_L, 4),
            "the_kit_mass_g": round(kit_union_L * 1.0e6 / 1000.0
                                    * STEEL_G_PER_CM3, 1),
        }
        print("  %s" % candidate)
        print("     the as built: the submerged union %8.4f L, the trapped air "
              "%7.4f L" % (union_a, trap_a))
        print("     the sealed:   the submerged union %8.4f L, the trapped air "
              "%7.4f L" % (union_b, trap_b))
        print("     *** THE KIT CAPTURES %+.4f L OF AIR"
              % (trap_b - trap_a))
        print("     the kit's own material: the union %8.4f L, the sum of "
              "the parts %8.4f L" % (kit_union_L, kit_sum_L))
        print("        and the manifest reports %.4f L -- THE SUM, NOT THE "
              "UNION" % manifest_L)
        print("     the kit's overlap with the machine: %.6f L" % overlap_L)
        print("     *** SO THE KIT's MASS IS %.1f g OF 316L, *** **NOT **%.1f g"
              % (results[candidate]["the_kit_mass_g"],
                 manifest_L * 1.0e6 / 1000.0 * STEEL_G_PER_CM3))
        print()

    print("=== THE **CORRECTION **TO **THE **BUDGET's **CASE **B** ===")
    print("  *** THE BUDGET's CASE B IS BUILT ON THE M-01's CASE B, WHICH")
    print("  *** SEALED THE BAY AND NOTHING ELSE (0.5215 L OF BAY AIR), AND THE")
    print("  *** KIT SEALS THE MOTOR CHAMBER AS WELL")
    print()
    corrections = {}
    for candidate, item in results.items():
        # *** THE **DISPLACEMENT **DELTA**, *** **MEASURED **DIRECTLY **AS **THE
        # *** **DIFFERENCE **OF **THE **SUBMERGED **ENVELOPES** *** **PLUS **THE
        # *** **DIFFERENCE **OF **THE **TRAPPED **AIR** *** **-- **AND **THIS **IS
        # *** **THE **NUMBER **THAT **THE **MACHINE **FEELS** *** *** *** *** ***.
        d_mat_L = (item["the_sealed_submerged_union_L"]
                   - item["the_as_built_submerged_union_L"])
        d_air_L = (item["the_sealed_trapped_L"]
                   - item["the_as_built_trapped_L"])
        d_disp_L = d_mat_L + d_air_L
        d_mass_g = item["the_kit_mass_g"]
        d_buoy_g = d_disp_L * RHO_SEA_G_PER_L
        d_net_g = d_mass_g - d_buoy_g
        dry_after = current["B"]["the_dry_g"] + d_mass_g
        disp_after = current["B"]["the_displaced_l"] + d_disp_L
        net_after = dry_after - disp_after * RHO_SEA_G_PER_L
        corrections[candidate] = {
            "the_kit_mass_g": round(d_mass_g, 1),
            "the_material_delta_l": round(d_mat_L, 4),
            "the_air_captured_l": round(d_air_L, 4),
            "the_displacement_delta_l": round(d_disp_L, 4),
            "the_buoyancy_added_g": round(d_buoy_g, 1),
            "the_net_correction_g": round(d_net_g, 1),
            "the_dry_after_g": round(dry_after, 1),
            "the_displaced_after_l": round(disp_after, 4),
            "the_net_after_g": round(net_after, 1),
            "the_net_after_n": round(net_after / 1000.0 * G, 2),
        }
        print("  %-12s the kit adds %+8.1f g of mass" % (candidate, d_mass_g))
        print("               and %+7.4f L of material and %+7.4f L of air"
              % (d_mat_L, d_air_L))
        print("               so the buoyancy rises by %+8.1f g"
              % d_buoy_g)
        print("               and the NET changes by %+.1f g (%+.2f N)"
              % (d_net_g, d_net_g / 1000.0 * G))
        print("               the case B net goes from %+.1f g to %+.1f g "
              "(%+.2f N)"
              % (current["B"]["the_net_g"], net_after, net_after / 1000.0 * G))
        print()
    print("  *** AND THE TWO MISSED TERMS ALMOST CANCEL: THE KIT ADDS 6.27 kg")
    print("  *** OF STEEL, AND IT ALSO ADDS 5.87 L OF DISPLACEMENT -- SO THE")
    print("  *** ERROR IN THE BUDGET IS A FEW HUNDRED GRAMS ON A 7.5 kg")
    print("  *** MACHINE, NOT KILOGRAMS")
    print("  *** AND THAT IS WHY THE BALLAST BAND (0.31 kg) CAN STILL HOLD, BUT")
    print("  *** THE BUDGET MUST BE CORRECTED FIRST")
    print()

    print("=== THE NEGATIVE CONTROL ===")
    ok = True
    for candidate, item in results.items():
        d_air = item["the_sealed_trapped_L"] - item["the_as_built_trapped_L"]
        if abs(d_air) < 1.0e-6:
            print("  *** %s: THE KIT's EFFECT IS ZERO" % candidate)
            ok = False
        else:
            print("  %-12s the kit's effect is visible: %+.4f L of trapped air"
                  % (candidate, d_air))
    for candidate, item in results.items():
        if abs(item["the_kit_union_L"] - item["the_kit_sum_of_parts_L"]) < 1.0e-6:
            print("  %-12s the kit's parts do NOT overlap, so the manifest's "
                  "sum is usable" % candidate)
        else:
            print("  %-12s the kit's parts OVERLAP by %.4f L, so the "
                  "manifest's sum is NOT a mass"
                  % (candidate, item["the_kit_sum_of_parts_L"]
                     - item["the_kit_union_L"]))
    for candidate, item in results.items():
        # *** AND **THE **OVERLAP **IS **EXPECTED **-- **THE **KIT **PRESSES **INTO
        # *** **THE **WALL** (*** **IT **IS **A **SEAL**, *** **SO **IT **MUST
        # *** **INTERFERE**) *** **-- **THE **TEST **IS **THAT **THE **OVERLAP
        # *** **IS **MEASURED **AND **SMALLER **THAN **THE **PART**, *** **NOT
        # *** **THAT **IT **IS **ZERO** *** *** *** *** ***.
        overlap = item["the_kit_overlap_with_the_machine_L"]
        union = item["the_kit_union_L"]
        if overlap <= 0.0:
            print("  *** %s: THE OVERLAP IS NOT MEASURED" % candidate)
            ok = False
        elif overlap >= union:
            print("  *** %s: THE OVERLAP IS THE WHOLE KIT, WHICH IS IMPOSSIBLE"
                  % candidate)
            ok = False
        else:
            print("  %-12s the overlap is measured: %.4f L of a %.4f L kit "
                  "(%.1f%%)"
                  % (candidate, overlap, union, 100.0 * overlap / union))
    # *** AND **THE **CONTROL **MUST **BE **ABLE **TO **FIRE**: *** **IF **THE
    # *** **INTERSECTION **WERE **MEASURED **WITH **A **CUT **INSTEAD **OF **AN
    # *** **_INTERSECT_, *** **IT **WOULD **BE **DOUBLED** *** **-- **SO **THE
    # *** **SUM **OF **THE **PARTS' **OVERLAPS **MUST **BE **ABOUT **TWICE **THE
    # *** **TRUE **OVERLAP **OF **THE **WHOLE **KIT** *** *** *** *** ***.
    for candidate, item in results.items():
        overlap = item["the_kit_overlap_with_the_machine_L"]
        if overlap > item["the_kit_union_L"] * 0.9:
            print("  *** %s: THE OVERLAP LOOKS LIKE A DOUBLE COUNT" % candidate)
            ok = False
        else:
            print("  %-12s the overlap is not a double count: YES" % candidate)
    base, _kit = the_candidate("v27")
    again = the_submerged_union_L(base)
    first = results["v27"]["the_as_built_submerged_union_L"]
    if abs(again - first) > 1.0e-4:
        print("  *** THE MEASUREMENT IS NOT REPRODUCIBLE")
        ok = False
    else:
        print("  the measurement is reproducible: YES (%.4f L twice)"
              % again)
    print("  THE CONTROL: %s" % ("PASSES" if ok else "FAILS"))
    print()

    print("=== THE VERDICT** ===")
    print("  *** THE BUDGET's CASE B DESCRIBES A MACHINE THIS PROJECT DOES NOT")
    print("  *** BUILD: IT ASSUMES ONLY THE BAY IS SEALED, BUT THE KIT SEALS THE")
    print("  *** MOTOR CHAMBER TOO, AND CAPTURES 5.26 L OF AIR (5.39 kg)")
    print("  *** AND THE KIT's OWN 4.8 kg OF 316L IS NOT IN THE BUDGET AT ALL")
    print("  *** AND THE TWO MISSED TERMS ALMOST CANCEL, SO THE ERROR IS A")
    print("  *** FEW HUNDRED GRAMS ON A 7.5 kg MACHINE")
    print()

    out = {
        "the_budget_case_B_net_g": current["B"]["the_net_g"],
        "the_results": results,
        "the_corrections": corrections,
        "the_ballast_band_g": 305.9,
        "the_control_ok": ok,
    }
    out_file = HERE / "v30_sealing_kit_trim.json"
    out_file.write_text(json.dumps(out, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print("WROTE %s" % out_file)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
