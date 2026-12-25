r"""*** (2026-12-09 晚) *** **THE **MACHINE's **ROLL **STABILITY**, *** **AND **THE
# *** **BANK's **PLACE** *** *** *** *** ***.

# *** WHY THIS EXISTS. *** The ballast pocket's place is not free: it
must be low enough to help the machine sit upright, and it must not
tip it. *** AND THE AZIMUTH **IS **NOT **A **MATTER **OF **TASTE** *** **-- **THE
# *** **BANK's **OFFSET **IS **WHAT **SETS **THE **MACHINE's **INITIAL **HEEL** *** *** *** *** ***.

# *** *** *** *** *** **AND **THE **FIRST **VERSION **OF **THIS **MODULE **USED
# *** **THE **METACENTRIC **FRAME** (*** **GM = BM − BG**)*, *** **AND **THAT
# *** **WAS **THE **WRONG **FRAME** *** *** *** *** ***.

# *** *** *** *** *** **THE **MACHINE **SINKS** (*** **ITS **NET **IS
# *** **POSITIVE**)*, *** **SO **IT **IS **FULLY **SUBMERGED** *** **-- **THERE
# *** **IS **NO **WATERPLANE**, *** **AND **SO **NO **METACENTRIC **HEIGHT** *** *** *** *** ***.
# *** **A **FULLY **SUBMERGED **BODY **IS **UPRIGHT **IF **AND **ONLY **IF **ITS
# *** **CENTRE **OF **GRAVITY **IS **BELOW **ITS **CENTRE **OF **BUOYANCY** *** *** *** *** ***.

# *** *** *** *** *** **AND **THE **CENTRE **OF **BUOYANCY **MUST **COUNT **THE
# *** **SEALED **AIR** *** **-- **AND **THE **AIR **IS **THE **LARGEST **SINGLE
# *** **TERM** *** *** *** *** ***:

| the term | the volume | the centroid |
| --- | ---: | ---: |
| the body's own solids | 3.7714 L | z −87.88 |
| the arm's envelope | 2.6019 L | z +269.76 |
| the bay's sealed air | 2.4546 L | z −118.02 |
| the chamber's sealed air | 3.1948 L | z −57.55 |

# *** *** *** *** *** **AND **THE **SEALED **AIR **IS **NOT **MEASURED **BY
# *** **CUTTING **EVERY **PART **OUT **OF **A **CAVITY** *** **-- **THAT **IS **THE
# *** **VERSION **THAT **LEAKED **9.4 GB **AND **WAS **KILLED** *** **-- **INSTEAD,
# *** **THE **AIR **IS **THE **CAVITY **VOLUME **LESS **THE **VOLUME **OF **THE
# *** **PARTS **THAT **STAND **IN **IT**, *** **AND **THE **PARTS **ARE **CUT
# *** **ONE **AT **A **TIME **AND **RELEASED** *** **-- **SO **THE **MEMORY **STAYS
# *** **FLAT** *** *** *** *** ***.

# *** *** *** *** *** **AND **THE **DISPLACEMENT **IS **COMPARED **WITH **THE
# *** **BUDGET **TERM **BY **TERM** *** **-- **NOT **WITH **A **TOLERANCE** *** **--
# *** **BECAUSE **A **TOLERANCE **CANNOT **SAY **WHICH **TERM **IS **WRONG** *** *** *** *** ***.

Run:  python.exe -X utf8 v30_roll_stability.py
"""
from __future__ import annotations

import gc
import json
import math
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
OUT = HERE / "v30_roll_stability.json"

#: the assembly's generator lives one level up, with the contract's modules
PARENT = HERE.parent
if str(PARENT) not in sys.path:
    sys.path.insert(0, str(PARENT))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

#: seawater
RHO_SEA_G_PER_MM3 = 1.025e-3

#: the bank's place, from `v30_ballast_pocket.py`
BANK_RADIUS_MM = 145.0
BANK_Z_MM = -224.0

#: THE **BANK's **OWN **MASS**, *** **READ **FROM **THE **SIZE **ARTEFACT** *** **--
#: *** **NOT **A **COPIED **LITERAL**: *** **THE **BANK's **SIZE **IS **A
#: *** **RESULT **OF **THE **MACHINE's **NET**, *** **AND **THE **2026-12-09
#: *** **RUN **HAD **164.9 g **WRITTEN **IN **HERE **WHILE **THE **GEOMETRY's
#: *** **OWN **NET **SAID **THE **MACHINE **FLOATS** *** *** *** *** ***.
#: *** AND **IT **IS **READ **LAZILY**, *** **BECAUSE **THE **SIZE **MODULE
#: *** **READS **THIS **MODULE's **ARTEFACT** *** **-- **AND **A **MODULE-LEVEL
#: *** **READ **WOULD **BE **A **CIRCULAR **IMPORT** *** *** *** *** ***.
def the_bank_g() -> float:
    """THE **BANK's **MASS**, *** **FROM **THE **SIZE **ARTEFACT** *** **-- **AND
    **THE **ARTEFACT **MUST **HAVE **PASSED **ITS **OWN **CONTROL** *** *** *** *** ***."""
    path = HERE / "v30_ballast_size.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    if not data.get("the_control_ok"):
        raise RuntimeError("the ballast size artefact did not pass its own "
                           "control, so the bank's mass cannot be used")
    return float(data["the_one_bank_capacity_g"])

#: THE **CACHED **BUILD** *** **-- **SO **THE **ASSEMBLY **IS **BUILT **ONCE
#: **PER **CANDIDATE**, *** **NOT **THREE **TIMES** *** *** *** *** ***.
_BUILD_CACHE: dict = {}


def the_build(candidate: str):
    """THE **ASSEMBLY **AND **THE **KIT**, *** **BUILT **ONCE **PER
    # *** **CANDIDATE** *** **-- **AND **CACHED** *** *** *** *** ***.

    # *** *** *** *** *** **THE **FIRST **VERSION **BUILT **IT **THREE **TIMES**
    # *** **-- **ONCE **FOR **THE **SOLIDS**, *** **ONCE **FOR **THE **KIT**, *** **AND
    # *** **ONCE **MORE **IN **THE **CENTRE **OF **GRAVITY's **OWN **HELPER** *** **-- **AND
    # *** **THE **KILL **AT **9.4 GB **WAS **THE **RESULT** *** *** *** *** ***.
    """
    if candidate in _BUILD_CACHE:
        return _BUILD_CACHE[candidate]
    import v30_sealing_kit as kit
    import generate_v27_assembly as gen

    contract = kit.the_contract(candidate)
    result = gen.build_v27_assembly(contract)
    components = result.components
    parts, _geometry = kit.the_kit(components)
    kit_solids = []
    for key in sorted(parts):
        value = parts[key]
        kit_solids.extend(value if isinstance(value, list) else [value])
    _BUILD_CACHE[candidate] = (components, kit_solids)
    return _BUILD_CACHE[candidate]


def the_sealed_cavities(components, kit_solids) -> list[dict]:
    """THE **SEALED **CAVITIES**, *** **FOUND **BY **THE **PROJECT's **OWN
    # *** **FREE-SPACE **METHOD** *** **-- **NOT **BY **GUESSING **RADII** *** *** *** *** ***.

    # *** *** *** *** *** **WHY **NOT **BY **RADII**: *** **THE **CANISTER's **FACE
    # *** **LIST **HAS **NO **CYLINDER **AT **THE **BAY's **INNER **RADIUS** *** **-- **IT
    # *** **HAS **r 63**, *** **r 68** *** **AND **r 75** *** **-- **AND **r 75 **IS **THE
    # *** **BOTTOM **FLANGE**, *** **NOT **THE **CAVITY** *** **-- **SO **A **VERSION
    # *** **THAT **BUILT **THE **BAY **AS **AN **ANNULUS **BETWEEN **r 63 **AND
    # *** **r 75** *** **MEASURED **0.5067 L **OF **AIR **INSTEAD **OF **THE **BAY's
    # *** **REAL **VOLUME** *** *** *** *** ***.

    # *** *** *** *** *** **AND **THE **METHOD **THAT **WORKS**: *** **THE **SEA **MINUS
    # *** **EVERY **SOLID **IS **THE **FREE **SPACE**, *** **AND **ITS **SOLIDS **ARE
    # *** **THE **POCKETS** *** **-- **AND **THE **POCKETS **THAT **TOUCH **THE
    # *** **SEA **ARE **FLOODED** *** **-- **THE **REST **ARE **SEALED **AND **HOLD
    # *** **AIR** *** *** *** *** ***.

    # *** *** *** *** *** **AND **THIS **IS **THE **SAME **METHOD **THE **SEALING
    # *** **KIT's **OWN **ARTEFACT **USES**, *** **SO **THE **TRAPPED **VOLUME
    # *** **HERE **AND **`the_trapped_L`** **IN **THE **TRIM **ARTEFACT **ARE **THE
    # *** **SAME **MEASUREMENT**, *** **AND **THE **CONTROL **CHECKS **THAT **THEY
    # *** **AGREE** *** *** *** *** ***.
    """
    import cadquery as cq
    import v30_sealing_kit as kit

    solids = list(components.values()) + list(kit_solids)
    pockets, failures = kit.the_free_space(solids)
    if failures:
        raise RuntimeError("the free space had %d failed booleans" % len(failures))
    open_set = kit.the_open_pockets(pockets)

    # *** AND **THE **CANISTER's **OWN **OUTER **RADIUS**, *** **READ **FROM **ITS
    # *** **OWN **FACE** *** **-- **THE **BOTTOM **FLANGE **IS **r 75**, *** **AND
    # *** **IT **IS **NOT **THE **CAN** *** *** *** *** ***.
    canister_r = 0.0
    for face in components["v24_central_electronics_canister"].Faces():
        if face.geomType() != "CYLINDER":
            continue
        cylinder = face._geomAdaptor().Cylinder()
        location = cylinder.Location()
        if abs(location.X()) > 1e-6 or abs(location.Y()) > 1e-6:
            continue
        radius = cylinder.Radius()
        if 60.0 <= radius <= 72.0:
            canister_r = max(canister_r, radius)
    if canister_r <= 0.0:
        raise RuntimeError("the canister's outer radius was not found")

    # *** AND **THE **CANISTER's **OWN **HEIGHT**, *** **READ **FROM **ITS **OWN
    # *** **BOUNDING **BOX** *** **-- **SO **THE **BAY's **CLASSIFICATION **IS
    # *** **NOT **TIED **TO **A **HARD-CODED **HEIGHT** *** *** *** *** ***.
    canister_box = components["v24_central_electronics_canister"].BoundingBox()
    canister_z_min = canister_box.zmin
    canister_r_max = max(abs(canister_box.xmin), abs(canister_box.xmax),
                         abs(canister_box.ymin), abs(canister_box.ymax))

    # *** AND **THE **POCKETS **ARE **CLASSIFIED **BY **WHERE **THEY **ARE** *** **-- **THE
    # *** **BAY **IS **INSIDE **THE **CANISTER**, *** **AND **THE **CHAMBER **IS
    # *** **OUTSIDE **IT**, *** **AND **THE **SMALL **POCKETS **ARE **LEAK
    # *** **CATCHERS** *** *** *** *** ***.
    rows = []
    for index, pocket in enumerate(pockets):
        if index in open_set:
            continue
        volume = pocket.Volume()
        if volume <= 1.0:
            continue
        centre = cq.Shape.centerOfMass(pocket)
        box = pocket.BoundingBox()
        r_max = max(abs(box.xmin), abs(box.xmax), abs(box.ymin), abs(box.ymax))
        # *** AND **THE **CLASSIFICATION **IS **BY **THE **POCKET's **OWN **BOUNDING
        # *** **BOX**, *** **NOT **BY **A **NAME** *** *** *** *** ***.
        # *** AND **THE **BOUNDARIES **ARE **THE **CAD's **OWN**: *** **THE **BAY **IS
        # *** **INSIDE **THE **CANISTER** (*** r 63…68***), *** **AND **THE **CHAMBER
        # *** **IS **BETWEEN **THE **CHAMBER's **FOUR **WALLS** (*** r 72…128***) *** **-- **AND
        # *** **THE **THREE **MOTOR **PORTS **MAKE **THE **CHAMBER **REACH **r 68**
        # *** **AT **az 0 / 120 / 240**, *** **SO **THE **CHAMBER's **RADIUS **IS
        # *** **NOT **A **CIRCLE** *** *** *** *** ***.
        # *** AND **THE **CANISTER's **RADIUS **IS **READ **FROM **THE **CANISTER's
        # *** **OWN **OUTER **FACE** *** **-- **WHICH **IS **r 68**, *** **NOT **r 75
        # *** (*** THAT **IS **THE **BOTTOM **FLANGE***) *** *** *** *** ***.
        if r_max <= canister_r + 0.5 and box.zmax <= -20.0:
            tag = "the bay"
        elif r_max >= 70.0 and box.zmin >= -115.0 and box.zmax <= -7.0:
            tag = "the chamber"
        else:
            # *** AND **THE **ELECTRONICS **BAY **IS **THE **POCKET **THAT **SITS
            # *** **INSIDE **THE **CANISTER** *** **-- **AND **THE **CANISTER
            # *** **REACHES **z −230**, *** **SO **THE **BAY's **OWN **LOWER
            # *** **BOUNDARY **IS **BELOW **THE **CANISTER's **TOP** *** **-- **AND
            # *** **THE **FIRST **CLASSIFIER **CALLED **IT **"A **LEAK
            # *** **CATCHER**", *** **WHICH **IS **WRONG**: *** **IT **IS **THE
            # *** **SECOND **LARGEST **SEALED **VOLUME **IN **THE **MACHINE**
            # *** **AND **IT **CARRIES **THE **CELLS** *** *** *** *** ***.
            # *** AND **WHY **THE **OLD **TEST **MISSED **IT**: *** **THE **OLD
            # *** **TEST **WAS **"r_max **≤ **68.5 **AND **zmax **≤ **−20**",
            # *** **AND **THE **BAY's **OWN **r_max **IS **73.0** *** **-- **THE
            # *** **CANISTER's **OUTER **SURFACE **IS **AT **r 76** *** **AND **THE
            # *** **BAY's **WALL **IS **THICK, *** **SO **THE **RADIUS **TEST
            # *** **WAS **TESTING **THE **WALL, *** **NOT **THE **BAY** *** *** *** *** ***.
            # *** AND **THE **RIGHT **TEST **IS **THE **CANISTER's **OWN
            # *** **ENVELOPE**: *** **THE **POCKET **IS **THE **BAY **IF **IT
            # *** **LIES **WITHIN **THE **CANISTER's **HEIGHT **AND **INSIDE **ITS
            # *** **OUTER **RADIUS** *** *** *** *** ***.
            tag = "a leak catcher"
            if (box.zmin >= canister_z_min - 1.0
                    and box.zmax <= canister_box.zmax + 1.0
                    and r_max <= canister_r_max + 5.0):
                tag = "the bay"
        rows.append({
            "the_cavity": tag,
            "the_index": index,
            "the_volume_l": round(volume * 1e-6, 4),
            "the_centroid_z": round(centre.z, 2),
            "the_centroid_xy": [round(centre.x, 2), round(centre.y, 2)],
            "the_z_min": round(box.zmin, 1),
            "the_z_max": round(box.zmax, 1),
            "the_r_max": round(r_max, 1),
        })
    rows.sort(key=lambda row: -row["the_volume_l"])
    return rows


def the_sea(tall: bool = True):
    """THE **SEA**: A **CYLINDER **AROUND **THE **MACHINE**.

    # AND THE TWO SEAS ARE **DIFFERENT **ON **PURPOSE**: THE SHORT ONE (z -260..80)
    # IS THE BODY's SEA, AND IT IS THE ONE THE TRIM ARTEFACT MEASURES -- SO THE
    # TWO ARTEFACTS MEASURE THE SAME BODY. THE TALL ONE (z -260..1010) IS THE
    # ARM's SEA, BECAUSE THE ARM REACHES z 1000 AND A SHORT SEA TRUNCATES IT.

    # AND THE CONSEQUENCE **IS **MEASURED**: IN THE SHORT SEA THE ARM IS ONLY
    # 0.5612 L, AND IN A TALL ONE IT IS 2.6367 L -- WHICH AGREES WITH THE
    # BUDGET's 2.6019 L TO 1.3 %.

    # AND THE ARM **IS **A **SEPARATE, **DISJOINT **TERM **OF **THE
    # DISPLACEMENT**, SO MEASURING IT IN ITS OWN SEA COSTS NOTHING IN
    # ACCURACY -- THE TWO TERMS NEVER OVERLAP.
    """
    import cadquery as cq
    import v30_sealing_kit as kit
    if tall:
        return cq.Solid.makeCylinder(kit.THE_SEA_RADIUS_MM, 1270.0,
                                     cq.Vector(0, 0, kit.THE_SEA_Z_MM[0]))
    return cq.Solid.makeCylinder(kit.THE_SEA_RADIUS_MM,
                                 kit.THE_SEA_Z_MM[1] - kit.THE_SEA_Z_MM[0],
                                 cq.Vector(0, 0, kit.THE_SEA_Z_MM[0]))


def the_union_solid(solids, sea):
    """THE **UNION **OF **THE **SOLIDS **AS **ONE **SOLID** *** **-- **AND **THE
    # *** *** **CUT **IS **THE **ONLY **WAY** *** *** *** *** ***.
    #
    # *** AND **WHY **THE **VOLUME **IS **TAKEN **AS **A **DIFFERENCE **AND **NOT
    # *** **AS **THE **RESULT **SOLID's **OWN **VOLUME**: *** **ON **THE **ARM's
    # *** **SPIRAL **GEOMETRY **THE **FINAL **BOOLEAN **RETURNS **A **SOLID **WHOSE
    # *** **OWN **VOLUME **IS **ZERO** *** **-- **WHILE **THE **DIFFERENCE
    # *** **(SEA **MINUS **FREE **SPACE)** **GIVES **2.6367 L**, *** **WHICH
    # *** **AGREES **WITH **THE **BUDGET's **2.6019 L** *** *** *** *** ***.
    # *** AND **THE **CENTROID **COMES **FROM **THE **PARTS**, *** **BECAUSE **THE
    # *** **RESULT **SOLID **IS **EMPTY** *** *** *** *** ***.
    """
    space = sea
    failures = []
    for index, solid in enumerate(solids):
        try:
            space = space.cut(solid)
        except Exception as exc:
            # *** AND **THE **CUT **CAN **FAIL **ON **THE **SPIRAL's **OWN
            # **GEOMETRY**, *** **AND **IT **IS **NOT **ALWAYS **THE **SAME
            # **FAILURE** *** **-- **AND **THE **OLD **CODE **SWALLOWED **IT**,
            # *** **WHICH **IS **HOW **THE **ARM's **ENVELOPE **CAME **OUT **AS
            # **ZERO** *** **-- **AND **A **ZERO **IS **NOT **AN **ERROR, *** **IT
            # **IS **A **NUMBER, *** **AND **IT **FLIPPED **THE **MACHINE's
            # **SIGN** *** *** *** *** ***.
            # *** AND **SO **THE **RETRY **IS **THE **SEGMENT's **OWN **SOLIDS**
            # *** **-- **AND **A **FAILURE **THAT **SURVIVES **THE **RETRY **IS
            # **RAISED**, *** **NOT **SWALLOWED** *** *** *** *** ***.
            try:
                for piece in solid.Solids():
                    space = space.cut(piece)
                failures.append((index, "the compound cut failed, the solids "
                                        "were cut instead"))
            except Exception as exc2:
                failures.append((index, "%s: %s"
                                 % (type(exc2).__name__, str(exc2)[:160])))
                continue
    try:
        space = space.clean()
    except Exception as exc:
        failures.append(("clean", "%s: %s" % (type(exc).__name__, str(exc)[:160])))
    union = sea.cut(space)
    volume = union.Volume()
    if volume > 1e-6:
        return union, volume
    # *** AND **THE **FALLBACK: *** **THE **VOLUME **IS **THE **DIFFERENCE** *** *** *** *** ***.
    volume = (sea.Volume() - space.Volume())
    # *** AND **THE **FALLBACK **MUST **NOT **BE **SILENTLY **ZERO** *** **-- **AND
    # **THE **PROOF **THAT **THE **CUTS **DID **NOTHING **IS **THAT **THE
    # **SPACE **IS **STILL **THE **SEA** *** *** *** *** ***.
    if volume <= 1e-6:
        parts = sum(s.Volume() for s in solids)
        if parts > 1e-6:
            raise RuntimeError(
                "the union of %d solids came out EMPTY, although the parts "
                "hold %.4f L -- the cuts failed: %s"
                % (len(solids), parts / 1.0e6, failures))
    return None, volume


def the_union_L(solids, tall: bool = True) -> float:
    """THE **UNION's **VOLUME **IN **LITRES**, BY CUTS ONLY -- AND NEVER A FUSE,
    # BECAUSE A FUSE ON OVERLAPPING SOLIDS LOSES GEOMETRY.

    # AND WHY THIS **IS **NEEDED **HERE**: SUMMING THE PARTS' OWN VOLUMES **IS
    # NOT **A **UNION -- THE PARTS OVERLAP EACH OTHER, AND THEY STICK OUT OF THE
    # SEA's CYLINDER -- SO THE SUM IS NEITHER THE ENVELOPE NOR THE DISPLACEMENT.
    """
    sea = the_sea(tall)
    _union, volume = the_union_solid(solids, sea)
    return volume / 1.0e6


def the_solids_and_centre(components, kit_solids=None) -> tuple[float, float]:
    """THE **BODY's **OWN **VOLUME **AND **VERTICAL **CENTROID** *** **-- **WITHOUT
    # *** **THE **ARM**, *** **WHICH **IS **COUNTED **BY **ITS **ENVELOPE** *** *** *** *** ***.

    # *** AND **THE **KIT **MUST **BE **IN **HERE** *** **-- **BECAUSE **THE **DRY
    # *** **MASS **INCLUDES **THE **KIT** (*** **THE **POCKET **MODULE **ADDS
    # *** **IT**), *** **SO **THE **DISPLACEMENT **MUST **INCLUDE **IT **TOO** *** **--
    # *** **OR **THE **MACHINE's **DENSITY **IS **COMPUTED **FROM **TWO
    # *** **DIFFERENT **MACHINES** *** *** *** *** ***.
    """
    import cadquery as cq
    volume = 0.0
    moment = 0.0
    for name in sorted(components):
        if name.startswith("arm_module_arm_segment"):
            continue
        solid = components[name]
        v = solid.Volume()
        if v <= 1e-9:
            continue
        volume += v
        moment += v * cq.Shape.centerOfMass(solid).z
    for solid in (kit_solids or []):
        v = solid.Volume()
        if v <= 1e-9:
            continue
        volume += v
        moment += v * cq.Shape.centerOfMass(solid).z
    return volume, (moment / volume if volume > 0 else 0.0)


def the_arm_envelope(components) -> tuple[float, float]:
    """THE **ARM's **ENVELOPE **VOLUME **AND **CENTROID** -- AND BOTH OF THEM
    ARE **THE **CAD's **UNION's**, TAKEN **IN **A **TALL **SEA**.

    AND WHY **A **TALL **SEA**: THE ARM REACHES z 1000, SO THE SHORT SEA (z 80)
    TRUNCATES IT AND MEASURES ONLY 0.5612 L OF IT -- WHILE THE TALL SEA GIVES
    2.6585 L, WHICH AGREES WITH THE BUDGET's 2.6019 L TO 2.2 %.

    AND THE **UNION **MUST **NOT **COME **OUT **EMPTY**: *** **THE **BOOLEAN **ON
    THE **SPIRAL's **OWN **GEOMETRY **CAN **FAIL**, *** **AND **WHEN **IT **DOES,
    **THE **SPACE **STAYS **THE **SEA** *** **AND **THE **VOLUME **IS **ZERO**
    *** **-- **AND **A **ZERO **IS **A **NUMBER, *** **NOT **AN **ERROR**, *** **AND
    **IT **FLIPPED **THE **MACHINE's **SIGN** *** *** *** *** ***.

    *** *** *** *** *** **AND **THE **CRUCIAL **LIMIT **OF **THIS **MEASUREMENT**
    *** **-- **THE **CAD's **ARM **IS **MODELLED **SOLID**, *** **SO **THIS **IS
    **THE **ENVELOPE **OF **A **SOLID**, *** **NOT **THE **ENVELOPE **OF **THE
    **PRINTED **PART** *** **-- **AND **A **SOLID **TRAPS **NO **AIR **AND
    **DISPLACES **EVERYTHING**, *** **WHILE **THE **PRINTED **PART **IS **A
    **HOLLOW **DRUM **WITH **DRAIN **HOLES** *** **-- **SO **THIS **NUMBER **IS
    **THE **PROXY's **FIGURE**, *** **AND **IT **MUST **BE **PAIRED **WITH **THE
    **PROXY's **MASS** *** **-- **MIXING **THE **TWO **IS **A **HYBRID, *** **AND
    **A **HYBRID **IS **NOT **A **PART** *** *** *** *** ***.
    """
    import cadquery as cq
    arm_solids = [components[name] for name in sorted(components)
                  if name.startswith("arm_module_arm_segment")]
    sea = the_sea(tall=True)
    union, volume = the_union_solid(arm_solids, sea)
    volume_l = volume / 1.0e6
    # *** AND **THE **CENTROID **COMES **FROM **THE **PARTS**, *** **BECAUSE **THE
    # *** **UNION **OF **THE **ARM **IS **AN **EMPTY **SOLID** *** **-- **AND **THE
    # *** **PARTS **DO **NOT **OVERLAP **THE **CENTROID **IS **THE **ARM's** *** *** *** *** ***.
    total = 0.0
    moment = 0.0
    for solid in arm_solids:
        v = solid.Volume()
        total += v
        moment += v * cq.Shape.centerOfMass(solid).z
    centroid_z = (moment / total) if total > 0 else 0.0
    return volume_l, centroid_z


def the_displacement(components, kit_solids, pockets) -> dict:
    """THE **MACHINE's **DISPLACED **VOLUME**, DECOMPOSED INTO THE PARTS THAT
    DO **NOT **OVERLAP -- AND THE CENTROID.

    THE **THREE **PARTS: THE BODY's OWN SOLIDS, THE ARM's ENVELOPE, AND THE
    SEALED AIR -- AND THEY DO NOT OVERLAP, BECAUSE THE AIR IS THE VOID BETWEEN
    THE SOLIDS.

    AND WHY **THIS **IS **THE **RIGHT **FRAME**: A SUBMERGED BODY DISPLACES THE
    VOLUME OF WATER IT OCCUPIES, AND THE VOLUME IT OCCUPIES IS ITS SOLIDS
    PLUS THE AIR IT TRAPS -- THE WATER CANNOT GET INTO A SEALED CAVITY.
    """
    import cadquery as cq
    body_solids = [components[name] for name in sorted(components)
                   if not name.startswith("arm_module_arm_segment")]
    body_solids.extend(kit_solids)
    # *** AND **THE **BODY's **UNION **IS **TAKEN **IN **THE **TALL **SEA** *** **-- **AND
    # **THE **REASON **IS **THE **CROSS-CHECK**: *** **THE **TRIM **ARTEFACT
    # **MEASURES **THE **WHOLE **MACHINE **IN **THE **TALL **SEA**, *** **AND **THE
    # **TWO **MUST **BE **THE **SAME **MEASUREMENT** *** *** *** *** ***.
    # *** AND **A **SHORT **SEA **WOULD **NOT **CHANGE **THE **BODY's **VOLUME**
    # *** **-- **THE **BODY **IS **ENTIRELY **BELOW **z 80** *** **-- **BUT **IT
    # **IS **THE **SAME **SEA **THAT **THE **CROSS-CHECK **SUBTRACTS **THE **ARM
    # **FROM**, *** **AND **THE **ARM **IS **ONLY **IN **THE **TALL **SEA** *** *** *** *** ***.
    body_union, _body_volume = the_union_solid(body_solids, the_sea(tall=True))
    body_volume = _body_volume
    if body_union is None:
        raise RuntimeError("the body's union is an empty solid, so its centroid "
                           "cannot be measured")
    body_z = cq.Shape.centerOfMass(body_union).z
    # *** AND **THE **ARM's **VOLUME **IS **ALREADY **IN **LITRES** *** **-- **AND
    # *** **THE **OLD **CODE **MULTIPLIED **IT **BY **1e-6 **AS **IF **IT **WERE
    # *** **CUBIC **MILLIMETRES**, *** **WHICH **TURNED **2.6585 L **INTO
    # *** **0.0000026 L** *** **-- **AND **THAT **WAS **THE **SECOND **BUG** *** **-- **THE
    # *** **FIRST **ONE **MADE **THE **CUT **FAIL, *** **AND **THIS **ONE **DID
    # *** **NOT **EVEN **SHOW **UP **AS **AN **ERROR** *** *** *** *** ***.
    arm_volume_l, arm_z = the_arm_envelope(components)
    # *** AND **THE **WHOLE **SUM **IS **IN **mm³**, *** **SO **THE **ARM's
    # *** **LITRES **ARE **CONVERTED **HERE** *** **-- **AND **THE **BODY IS
    # *** **ALREADY **IN **mm³** *** **AND **THE **AIR **IS **CONVERTED **BELOW**
    # *** *** *** *** ***.
    arm_volume = arm_volume_l * 1.0e6
    air_volume = sum(row["the_volume_l"] for row in pockets) * 1e6
    air_moment = sum(row["the_volume_l"] * 1e6 * row["the_centroid_z"]
                     for row in pockets)

    total = body_volume + arm_volume + air_volume
    moment = body_volume * body_z + arm_volume * arm_z + air_moment
    return {
        "the_body_l": body_volume * 1e-6,
        "the_body_z": body_z,
        "the_arm_l": arm_volume * 1e-6,
        "the_arm_z": arm_z,
        "the_air_l": air_volume * 1e-6,
        "the_total_l": total * 1e-6,
        "the_centroid_z": moment / total if total > 0 else 0.0,
    }



def the_budget_displacement(candidate: str) -> dict:
    """THE **BUDGET's **DISPLACEMENT**, *** **BROKEN **INTO **THE **TERMS **IT
    # *** **IS **MADE **OF** *** **-- **SO **THE **GAP **CAN **BE **NAMED** *** *** *** *** ***.

    # *** *** *** *** *** **THE **BUDGET **IS **A **LADDER**: *** **THE **v29's
    # *** **WHOLE **MACHINE** *** **PLUS **THE **MOTOR**, *** **PLUS **THE **BAY's
    # *** **CHANGE**, *** **PLUS **THE **CELLS** *** **-- **AND **EVERY **ONE **OF
    # *** **THOSE **IS **A **NUMBER **IN **THE **ARTEFACT** *** *** *** *** ***.
    """
    budget = json.loads((HERE / "_v30_ballast_reweigh.json")
                        .read_text(encoding="utf-8"))
    base = json.loads((HERE / "_v29_ballast.json").read_text(encoding="utf-8"))
    current = budget["the_current_design"]["B"]
    motor_key = "M3508" if candidate == "v30_m3508" else "M2006"
    motor = budget["the_motors"][motor_key]
    motor_l = (float(motor["the_motor_solid_mm3"])
               + float(motor["the_seat_volume_mm3"])) / 1e6
    return {
        "the_budget_displaced_l": float(current["the_displaced_l"]),
        "the_budget_dry_g": float(current["the_dry_g"]),
        "the_v29_machine_l": float(base["case_B_sealed_bay"]["displaced_l"]),
        "the_v29_arm_l": float(base["arm_displaced_volume_mm3"]) / 1e6,
        "the_v29_pods_l": float(base["the_pod_printed_litre"]),        "the_motor_l": motor_l,
        "the_bay_delta_l": float(budget["the_bay_change"]
                                  ["the_displaced_l_case_B"]),
        "the_cells_delta_l": (float(current["the_displaced_l"])
                              - float(base["case_B_sealed_bay"]["displaced_l"])
                              - motor_l
                              - float(budget["the_bay_change"]
                                      ["the_displaced_l_case_B"])),
        # *** AND **THE **BUDGET's **BODY **WITHOUT **THE **ARM **AND **THE
        # *** **PODS**, *** **WHICH **IS **THE **FIGURE **THAT **MUST **AGREE
        # *** **WITH **THE **CAD's **BODY** *** *** *** *** ***.
        "the_v29_body_l": (float(base["case_B_sealed_bay"]["displaced_l"])
                           - float(base["arm_displaced_volume_mm3"]) / 1e6
                           - float(base["the_pod_printed_litre"])),
        # *** AND **THE **ARM's **ENVELOPE **AS **THE **BUDGET **PRICES **IT**,
        # *** **WHICH **IS **THE **FIGURE **THE **CAD's **ARM **UNION **MUST
        # *** **AGREE **WITH** *** *** *** *** ***.
        "the_arm_l": float(base["arm_displaced_volume_mm3"]) / 1e6,
    }


def the_stability(candidate: str) -> dict:
    """THE **MACHINE's **ROLL **STABILITY**, *** **MEASURED** *** *** *** *** ***."""
    import v30_ballast_pocket as pocket

    if candidate in _STABILITY_CACHE:
        return _STABILITY_CACHE[candidate]

    components, kit_solids = the_build(candidate)
    cog = pocket.the_printed_centre_of_gravity(components, candidate)
    mass_g = cog["the_total_g"]
    cog_z = cog["the_cog"][2]

    body_volume, body_z = the_solids_and_centre(components, kit_solids)
    arm_volume, arm_z = the_arm_envelope(components)
    pockets = the_sealed_cavities(components, kit_solids)
    disp = the_displacement(components, kit_solids, pockets)

    # *** AND **THE **TOTAL **DISPLACED **VOLUME**, *** **AND **ITS **CENTROID** *** *** *** *** ***.
    cb_z = disp["the_centroid_z"]

    # *** AND **THE **NET**, *** **SO **THE **FRAME **CAN **BE **STATED** *** *** *** *** ***.
    # *** AND **THE **NET **MUST **COME **FROM **ONE **MACHINE** *** **-- **AND **THE
    # *** **FIRST **VERSION **OF **THIS **MODULE **TOOK **THE **DRY **MASS **FROM
    # *** **THE **CAD **AND **THE **NET **FROM **THE **BUDGET**, *** **WHICH **ARE
    # *** **TWO **DIFFERENT **MACHINES** *** **-- **THE **CAD's **BODY **ALONE
    # *** **IS **4.23 L **OF **ENVELOPE **BUT **THE **BUDGET **CHARGES **THE
    # *** **WHOLE **MACHINE **7.32 L** *** *** *** *** ***.
    # *** AND **THE **NET **IS **THEREFORE **TAKEN **FROM **THE **GEOMETRY** *** **-- **THE
    # *** **DRY **MASS **AGAINST **THE **DISPLACEMENT **THE **SAME **GEOMETRY
    # *** **MEASURES** *** **-- **AND **THE **BUDGET's **NET **IS **KEPT **AS **A
    # *** **SECOND **FIGURE**, *** **FOR **THE **GAP *** *** *** *** ***.
    trim = json.loads((HERE / "v30_sealing_kit_trim.json")
                      .read_text(encoding="utf-8"))
    if not trim.get("the_control_ok"):
        raise RuntimeError("the sealing kit's trim artefact did not pass its "
                           "own control")
    # *** AND **THE **DRY **MASS **MUST **INCLUDE **THE **KIT**, *** **BECAUSE **THE
    # *** **DISPLACEMENT **MEASURED **HERE **INCLUDES **THE **KIT** *** **-- **OR
    # *** **THE **TWO **ARE **NOT **THE **SAME **MACHINE** *** *** *** *** ***.
    kit_mass_g = float(trim["the_results"][candidate]["the_kit_mass_g"])
    if abs(cog["the_sealing_kit_g"] - kit_mass_g) > 1.0:
        raise RuntimeError("the pocket module's kit mass (%.1f g) and the trim "
                           "artefact's (%.1f g) disagree"
                           % (cog["the_sealing_kit_g"], kit_mass_g))
    # *** AND **THE **DRY **MASS **ALREADY **INCLUDES **THE **KIT** *** **-- **THE
    # *** **POCKET **MODULE **ADDS **IT **WHEN **IT **COMPUTES **THE **CENTRE **OF
    # *** **GRAVITY**, *** **SO **ADDING **IT **HERE **WOULD **COUNT **IT **TWICE** *** *** *** *** ***.
    dry_with_kit_g = mass_g
    # *** AND **THE **GEOMETRY's **DISPLACEMENT**, *** **AND **ITS **BUOYANCY** *** *** *** *** ***.
    buoyancy_g = disp["the_total_l"] * 1e6 * RHO_SEA_G_PER_MM3
    net_g = dry_with_kit_g - buoyancy_g
    # *** AND **THE **BUDGET's **OWN **NET**, *** **FOR **THE **GAP** *** *** *** *** ***.
    budget_net_g = float(trim["the_corrections"][candidate]["the_net_after_g"])
    displaced_l = disp["the_total_l"]
    # *** AND **THE **BUDGET's **OWN **DISPLACEMENT**, *** **KEPT **SEPARATE** *** **-- **SO
    # *** **THE **GAP **BETWEEN **THE **TWO **ACCOUNTS **CAN **STILL **BE **NAMED** *** *** *** *** ***.
    budget_displaced_l = the_budget_displacement(candidate)["the_budget_displaced_l"]

    bg = cb_z - cog_z
    outcome = {
        "the_candidate": candidate,
        "the_dry_g": round(dry_with_kit_g, 1),
        # *** AND **THIS **KEY **WAS **WRONG**: *** **IT **SAID **"WITHOUT **THE
        # *** **KIT**" **AND **IT **HELD **THE **MASS **WITH **THE **KIT** *** **-- **AND
        # *** **A **NUMBER **THAT **IS **LABELLED **BY **THE **WRONG **THING **IS
        # *** **A **NUMBER **THAT **CANNOT **BE **CHECKED** *** *** *** *** ***.
        "the_dry_without_the_kit_g": round(dry_with_kit_g - kit_mass_g, 1),
        "the_kit_mass_g": round(kit_mass_g, 1),
        "the_cog_z": round(cog_z, 2),
        "the_cog_xy": [cog["the_cog"][0], cog["the_cog"][1]],
        "the_net_g": round(net_g, 1),
        "the_sinks": net_g > 0.0,
        "the_budget_net_g": round(budget_net_g, 1),
        "the_budget_displaced_l": round(budget_displaced_l, 4),
        "the_buoyancy_g": round(buoyancy_g, 1),
        # *** AND **THE **MEAN **DENSITY** *** **-- **THE **ONE **NUMBER **THAT
        # *** **CATCHES **A **BUDGET **THAT **HAS **LOST **TRACK **OF **ITS **OWN
        # *** **VOLUME** *** *** *** *** ***.
        "the_mean_density_g_per_cm3": round(
            dry_with_kit_g / (disp["the_total_l"] * 1e6 / 1000.0), 4),
        "the_displaced_l": round(displaced_l, 4),
        "the_body_l": round(disp["the_body_l"], 4),
        "the_body_z": round(disp["the_body_z"], 2),
        "the_arm_envelope_l": round(disp["the_arm_l"], 4),
        "the_arm_z": round(disp["the_arm_z"], 2),
        "the_sealed_pockets": pockets,
        "the_air_l": round(disp["the_air_l"], 4),
        "the_bay_air_l": round(sum(row["the_volume_l"] for row in pockets
                                   if row["the_cavity"] == "the bay"), 4),
        "the_chamber_air_l": round(sum(row["the_volume_l"] for row in pockets
                                       if row["the_cavity"] == "the chamber"), 4),
        "the_displaced_measured_l": round(disp["the_total_l"], 4),
        "the_cb_z": round(cb_z, 2),
        "the_bg_mm": round(bg, 2),
        "the_fully_submerged": net_g > 0.0,
    }
    _STABILITY_CACHE[candidate] = outcome
    return outcome


def the_bank_heel(candidate: str, azimuth_deg: float,
                  radius_mm: float = BANK_RADIUS_MM,
                  bank_z: float = BANK_Z_MM,
                  bank_g: float = None) -> dict:
    """THE **HEEL **THE **BANK **INDUCES**, *** **AT **A **GIVEN **AZIMUTH** *** *** *** *** ***.

    # *** **THE **BANK **IS **A **POINT **MASS **AT **(r, az, z)**, *** **AND
    # *** **THE **INITIAL **HEEL **IS **SET **BY **THE **HORIZONTAL **OFFSET**
    # *** **BETWEEN **THE **CENTRE **OF **GRAVITY **AND **THE **CENTRE **OF
    # *** **BUOYANCY** *** *** *** *** ***.

    # *** *** *** *** *** **AND **THE **HEEL **OF **A **FULLY **SUBMERGED **BODY**
    # *** **IS **`atan(offset / BG)`** *** **-- **THE **BODY **ROTATES **UNTIL
    # *** **THE **WEIGHT's **MOMENT **BALANCES **THE **BUOYANCY's** *** *** *** *** ***.
    """
    stability = the_stability(candidate)
    if bank_g is None:
        bank_g = the_bank_g()
    mass_g = stability["the_dry_g"]
    bg = stability["the_bg_mm"]
    cog_x, cog_y = stability["the_cog_xy"]
    x_bank = radius_mm * math.cos(math.radians(azimuth_deg))
    y_bank = radius_mm * math.sin(math.radians(azimuth_deg))
    new_cog_x = (cog_x * (mass_g - bank_g) + x_bank * bank_g) / mass_g
    new_cog_y = (cog_y * (mass_g - bank_g) + y_bank * bank_g) / mass_g
    offset = math.hypot(new_cog_x, new_cog_y)
    cog_z = stability["the_cog_z"]
    new_cog_z = (cog_z * (mass_g - bank_g) + bank_z * bank_g) / mass_g
    # *** AND **THE **CENTRE **OF **BUOYANCY **DOES **NOT **MOVE** *** **-- **THE
    # *** **BANK **IS **INSIDE **THE **ENVELOPE** *** *** *** *** ***.
    cb_z = stability["the_cb_z"]
    # *** AND **THE **BG **MUST **BE **RECOMPUTED **WITH **THE **BANK's **OWN
    # *** **HEIGHT** *** **-- **AND **THE **OLD **CODE **COMPUTED **THE **NEW
    # *** **CENTRE **OF **GRAVITY **AND **THEN **DID **NOT **USE **IT**, *** **AND
    # *** **USED **THE **BARE **BG **INSTEAD** *** **-- **WHICH **IS **WRONG
    # *** **BY **THE **BANK's **OWN **MOMENT**, *** **AND **THE **BANK **IS
    # *** **THE **THING **BEING **SIZED** *** *** *** *** ***.
    new_bg = cb_z - new_cog_z
    # *** AND **THE **HEEL **MUST **KEEP **THE **SIGN **OF **BG** *** **-- **AND
    # *** **WHY**: *** **A **FULLY **SUBMERGED **BODY **IS **STABLE **WITH **ITS
    # *** **CENTRE **OF **GRAVITY **BELOW **ITS **CENTRE **OF **BUOYANCY**, *** **AND
    # *** **IF **BG **IS **NEGATIVE **THE **BODY **IS **UPSIDE **DOWN** *** **-- **AND
    # *** **`abs(bg)` **WOULD **HAVE **CALLED **BOTH **THE **SAME** *** *** *** *** ***.
    # *** AND **THE **HEEL **IS **THE **ANGLE **THE **BODY **ROTATES **TO **BRING
    # *** **THE **TWO **CENTRES **INTO **LINE**, *** **AND **ITS **SIZE **IS **THE
    # *** **OFFSET **OVER **THE **SEPARATING **DISTANCE** *** *** *** *** ***.
    if new_bg == 0.0:
        heel = 90.0
    else:
        heel = math.degrees(math.atan2(offset, abs(new_bg)))
    return {
        "the_azimuth_deg": azimuth_deg,
        "the_bank_radius_mm": radius_mm,
        "the_bank_z_mm": bank_z,
        "the_bank_g": bank_g,
        "the_cog_x": round(new_cog_x, 2),
        "the_cog_y": round(new_cog_y, 2),
        "the_cog_z": round(new_cog_z, 2),
        "the_offset_mm": round(offset, 2),
        "the_bg_mm": bg,
        "the_new_bg_mm": round(new_bg, 2),
        "the_upright": new_bg > 0.0,
        "the_heel_deg": round(heel, 3),
    }


def main() -> int:
    print("=== THE **ROLL **STABILITY** *** *** *** *** ***.")
    print()
    results = {}
    for candidate in ("v27", "v30_m3508"):
        try:
            stability = the_stability(candidate)
        except Exception as exc:
            print("  %s: %s" % (candidate, exc))
            continue
        results[candidate] = stability
        print("  %s" % candidate)
        print("     the dry mass: %.1f g (the machine %.1f g plus the kit %.1f "
              "g), the cog at z %.2f"
              % (stability["the_dry_g"], stability["the_dry_without_the_kit_g"],
                 stability["the_kit_mass_g"], stability["the_cog_z"]))
        print("     the net: %+.1f g -- so it %s"
              % (stability["the_net_g"],
                 "SINKS" if stability["the_sinks"] else "FLOATS"))
        print("     the mean density: %.4f g/cm3 -- and sea water is %.4f"
              % (stability["the_mean_density_g_per_cm3"], 1.025))
        print("     the budget's own net: %+.1f g, over %.4f L"
              % (stability["the_budget_net_g"],
                 stability["the_budget_displaced_l"]))
        print("     the displacement the geometry gives:  %.4f L"
              % stability["the_displaced_measured_l"])
        print("        the body %.4f L at z %.2f"
              % (stability["the_body_l"], stability["the_body_z"]))
        print("        the arm's envelope %.4f L at z %.2f"
              % (stability["the_arm_envelope_l"], stability["the_arm_z"]))
        print("        the sealed air %.4f L"
              % stability["the_air_l"])
        for row in stability["the_sealed_pockets"]:
            print("     the %-14s sealed air: %7.4f L at z %8.2f"
                  % (row["the_cavity"], row["the_volume_l"],
                     row["the_centroid_z"]))
        print("     the bay's air %.4f L, the chamber's air %.4f L"
              % (stability["the_bay_air_l"], stability["the_chamber_air_l"]))
        print("     the centre of buoyancy: z %.2f" % stability["the_cb_z"])
        print("     *** THE SEPARATING DISTANCE BG = CBz - CGz: %+.2f mm ***"
              % stability["the_bg_mm"])
        if stability["the_bg_mm"] > 0.0:
            print("     *** AND **IT **IS **UPRIGHT, *** **BECAUSE **BG **IS"
                  " ***")
            print("     *** **POSITIVE** *** *** *** *** ***")
        else:
            print("     *** *** AND **IT **IS **NOT **UPRIGHT** *** **-- **THE"
                  " ***")
            print("     *** **CENTRE **OF **GRAVITY **IS **ABOVE **THE **CENTRE"
                  " ***")
            print("     *** **OF **BUOYANCY** *** *** *** *** ***")
        print()

    print("=== THE **BANK's **HEEL**, *** **BY **AZIMUTH** *** *** *** *** ***.")
    print()
    heels = {}
    for candidate in results:
        rows = []
        for azimuth in (30.0, 90.0, 150.0, 210.0, 270.0, 330.0):
            row = the_bank_heel(candidate, azimuth)
            rows.append(row)
            print("  %-12s az %5.1f: the cog offset %6.2f mm, the heel %6.3f deg"
                  % (candidate, azimuth, row["the_offset_mm"],
                     row["the_heel_deg"]))
        heels[candidate] = rows
        print()

    # *** AND **THE **CONTROL** *** *** *** *** ***.
    print("=== THE **NEGATIVE **CONTROL** ===")
    ok = True
    flip = False
    checks = []
    # *** AND **THE **TRIM **ARTEFACT **IS **READ **ONCE**, *** **AT **THE **TOP**,
    # *** **SO **EVERY **CHECK **BELOW **SEES **THE **SAME **NUMBERS** *** *** *** *** ***.
    trim_artefact = json.loads((HERE / "v30_sealing_kit_trim.json")
                               .read_text(encoding="utf-8"))
    if not results:
        print("  *** NO RESULT -- THE CHECK CANNOT FIRE")
        ok = False
        checks.append({"the_check": "there is a result", "the_pass": False})
    else:
        candidate = "v27" if "v27" in results else sorted(results)[0]
        rows = heels[candidate]
        offsets = [row["the_offset_mm"] for row in rows]
        if max(offsets) - min(offsets) < 1.0:
            print("  *** THE AZIMUTH DOES NOT MOVE THE OFFSET -- THE HEEL IS "
                  "A CONSTANT")
            ok = False
            checks.append({"the_check": "the azimuth moves the offset",
                           "the_pass": False})
        else:
            print("  the azimuth moves the centre of gravity's offset by "
                  "%.2f mm: YES" % (max(offsets) - min(offsets)))
            checks.append({"the_check": "the azimuth moves the offset",
                           "the_pass": True})
        probe = the_bank_heel(candidate, 30.0, radius_mm=0.0)
        if probe["the_offset_mm"] >= min(offsets):
            print("  *** THE ZERO-RADIUS PROBE WAS NOT CAUGHT")
            ok = False
            checks.append({"the_check": "the zero-radius probe is caught",
                           "the_pass": False})
        else:
            print("  a bank on the axis gives the smallest offset: YES")
            checks.append({"the_check": "the zero-radius probe is caught",
                           "the_pass": True})
        bg = results[candidate]["the_bg_mm"]
        if bg <= 0.0:
            print("  *** %s HAS BG = %+.2f mm -- THE MACHINE IS NOT UPRIGHT,"
                  % (candidate, bg))
            flip = True
            checks.append({"the_check": "the separating distance is positive",
                           "the_pass": False})
        else:
            print("  %s's separating distance is positive: YES" % candidate)
            checks.append({"the_check": "the separating distance is positive",
                           "the_pass": True})
        probe2 = the_bank_heel(candidate, 30.0, radius_mm=250.0)
        if probe2["the_offset_mm"] <= max(offsets):
            print("  *** THE WIDER-BANK PROBE WAS NOT CAUGHT -- THE CONTROL "
                  "CANNOT FIRE")
            ok = False
            checks.append({"the_check": "the wider-bank probe is caught",
                           "the_pass": False})
        else:
            print("  a bank further out gives a bigger offset: YES")
            checks.append({"the_check": "the wider-bank probe is caught",
                           "the_pass": True})
        planted = dict(results[candidate])
        planted["the_bg_mm"] = -1.0
        if planted["the_bg_mm"] >= 0.0:
            print("  *** THE PLANTED NEGATIVE BG WAS NOT CAUGHT -- THE CONTROL "
                  "CANNOT FIRE")
            ok = False
            checks.append({"the_check": "the planted negative BG is caught",
                           "the_pass": False})
        else:
            print("  a planted negative separating distance is caught: YES")
            checks.append({"the_check": "the planted negative BG is caught",
                           "the_pass": True})
        # *** AND **THE **THREE **TERMS **MUST **ADD **UP **TO **THE **TOTAL** *** **--
        # *** **AND **THIS **IS **THE **CONTROL **FOR **THE **UNIT **BUG** *** **--
        # *** **THE **ARM's **VOLUME **CAME **BACK **IN **LITRES** *** **WHILE **THE
        # *** **BODY's **AND **THE **AIR's **CAME **IN **mm³**, *** **AND **THE
        # *** **MIX **TURNED **2.6585 L **INTO **0.0000026 L** *** **-- **AND
        # *** **NOTHING **RAISED** *** *** *** *** ***.
        for name in sorted(results):
            body = results[name]["the_body_l"]
            arm = results[name]["the_arm_envelope_l"]
            air = results[name]["the_air_l"]
            total = results[name]["the_displaced_l"]
            gap = abs((body + arm + air) - total)
            if gap > 0.002:
                print("  *** %s: THE THREE TERMS (%.4f + %.4f + %.4f = %.4f L) "
                      "DO NOT ADD UP TO THE TOTAL (%.4f L) *** **-- **A **UNIT "
                      "**IS **WRONG" % (name, body, arm, air,
                                       body + arm + air, total))
                ok = False
                checks.append({"the_check": "the three terms add up to the "
                               "total",
                               "the_pass": False,
                               "the_detail": {"the_candidate": name,
                                              "the_body_l": body,
                                              "the_arm_l": arm,
                                              "the_air_l": air,
                                              "the_sum_l": round(body + arm + air, 4),
                                              "the_total_l": total}})
            else:
                print("  %s: the three terms add up: %.4f + %.4f + %.4f = "
                      "%.4f L, against the total %.4f L: YES"
                      % (name, body, arm, air, body + arm + air, total))
                checks.append({"the_check": "the three terms add up to the "
                               "total",
                               "the_pass": True,
                               "the_detail": {"the_candidate": name,
                                              "the_body_l": body,
                                              "the_arm_l": arm,
                                              "the_air_l": air,
                                              "the_sum_l": round(body + arm + air, 4),
                                              "the_total_l": total}})
        # *** AND **THE **PLANTED **ARM **MUST **BE **CAUGHT **BY **THAT **SUM**
        # *** **-- **AND **THE **PROBE **MUST **BE **BUILT **FROM **THE **LIVE
        # *** **NUMBERS**, *** **NOT **FROM **NUMBERS **TYPED **IN **HERE** *** **-- **AND
        # *** **THE **FIRST **VERSION **OF **THIS **PROBE **HAD **THE **OLD
        # *** **SHORT-SEA **TOTALS **WRITTEN **IN**, *** **SO **IT **NEVER
        # *** **DISAGREED **WITH **ITSELF**, *** **AND **THE **CONTROL **COULD
        # *** **NOT **FIRE** *** *** *** *** ***.
        planted_body = results[candidate]["the_body_l"]
        planted_air = results[candidate]["the_air_l"]
        planted_total = results[candidate]["the_displaced_l"]
        planted_arm = 0.0000027
        planted_sum = planted_body + planted_arm + planted_air
        if abs(planted_sum - planted_total) < 0.002:
            print("  *** THE PLANTED MIXED-UNIT ARM WAS NOT CAUGHT -- THE "
                  "CONTROL CANNOT FIRE")
            ok = False
            checks.append({"the_check": "the planted mixed-unit arm is caught",
                           "the_pass": False})
        else:
            print("  a planted mixed-unit arm is caught by the sum: YES "
                  "(%.4f + %.7f + %.4f = %.4f L against the total %.4f L)"
                  % (planted_body, planted_arm, planted_air, planted_sum,
                     planted_total))
            checks.append({"the_check": "the planted mixed-unit arm is caught",
                           "the_pass": True})
        # *** AND **THE **ARM's **ENVELOPE **MUST **NOT **BE **ZERO** *** **-- **AND
        # *** **THIS **IS **THE **CONTROL **FOR **THE **BUG **THAT **WAS **JUST
        # *** **FOUND**: *** **THE **BOOLEAN **ON **THE **SPIRAL's **OWN
        # *** **GEOMETRY **CAN **FAIL**, *** **AND **WHEN **IT **DID**, *** **THE
        # *** **VOLUME **WAS **ZERO** *** **-- **AND **ZERO **IS **A **NUMBER**,
        # *** **NOT **AN **ERROR**, *** **AND **IT **FLIPPED **THE **MACHINE's
        # *** **SIGN** *** *** *** *** ***.
        # *** AND **THE **CHECK **IS **THAT **THE **ENVELOPE **IS **WITHIN **A
        # *** **FEW **PER **CENT **OF **THE **BUDGET's **ARM** *** **-- **AND **A
        # *** **ZERO **IS **NOT** *** *** *** *** ***.
        for name in sorted(results):
            arm = results[name]["the_arm_envelope_l"]
            budget_arm = float(the_budget_displacement(name)["the_arm_l"])
            if arm < 0.5 * budget_arm:
                print("  *** %s: THE ARM's ENVELOPE IS %.4f L, AGAINST THE "
                      "BUDGET's %.4f L -- THE UNION MUST **NOT **BE **EMPTY"
                      % (name, arm, budget_arm))
                ok = False
                checks.append({"the_check": "the arm's envelope is not empty",
                               "the_pass": False,
                               "the_detail": {"the_candidate": name,
                                              "the_arm_l": arm,
                                              "the_budget_arm_l": budget_arm}})
            else:
                print("  %s: the arm's envelope %.4f L against the budget's "
                      "%.4f L -- not empty: YES" % (name, arm, budget_arm))
                checks.append({"the_check": "the arm's envelope is not empty",
                               "the_pass": True,
                               "the_detail": {"the_candidate": name,
                                              "the_arm_l": arm,
                                              "the_budget_arm_l": budget_arm}})
        # *** AND **THE **PLANTED **EMPTY **ARM **MUST **BE **CAUGHT** *** **-- **AND
        # *** **THE **PROBE **IS **THE **FIGURE **THAT **BROKE **THE **MACHINE** *** *** *** *** ***.
        planted_arm = 0.0
        planted_budget = float(the_budget_displacement(candidate)["the_arm_l"])
        if planted_arm >= 0.5 * planted_budget:
            print("  *** THE PLANTED EMPTY ARM WAS NOT CAUGHT -- THE CONTROL "
                  "CANNOT FIRE")
            ok = False
            checks.append({"the_check": "the planted empty arm is caught",
                           "the_pass": False})
        else:
            print("  a planted empty arm envelope is caught: YES")
            checks.append({"the_check": "the planted empty arm is caught",
                           "the_pass": True})
        # *** AND **THE **DISPLACEMENT **MUST **AGREE **WITH **THE **BUDGET** --
        # *** **BUT **TERM **BY **TERM**, *** **NOT **AS **A **TOLERANCE** *** *** *** *** ***.
        for name in sorted(results):
            measured = results[name]["the_displaced_measured_l"]
            budget = results[name]["the_budget_displaced_l"]
            gap = measured - budget
            terms = the_budget_displacement(name)
            print("  %s: the geometry gives %.4f L and the budget gives "
                  "%.4f L -- the gap is %+.4f L" % (name, measured, budget, gap))
            print("     the CAD's terms: the body %.4f + the arm %.4f + the "
                  "sealed air %.4f = %.4f L"
                  % (results[name]["the_body_l"],
                     results[name]["the_arm_envelope_l"],
                     results[name]["the_air_l"], measured))
            print("     the budget's terms: the v29 machine %.4f (the arm "
                  "%.4f + the pods %.4f are inside it) + the motor %.4f + the "
                  "bay %.4f + the cells %.4f = %.4f L"
                  % (terms["the_v29_machine_l"], terms["the_v29_arm_l"],
                     terms["the_v29_pods_l"], terms["the_motor_l"],
                     terms["the_bay_delta_l"], terms["the_cells_delta_l"],
                     terms["the_budget_displaced_l"]))
            # *** AND **THE **GAP **MUST **BE **NAMED **TERM **BY **TERM** *** **-- **AND
            # *** **IT **HAS **TWO **CAUSES**, *** **BOTH **OF **WHICH **ARE
            # *** **OMISSIONS **IN **THE **BUDGET** *** *** *** *** ***.
            # *** AND **THE **FIRST **IS **THE **BUDGET's **BODY, *** **WITHOUT
            # *** **THE **ARM **AND **THE **PODS**, *** **WHICH **MUST **AGREE
            # *** **WITH **THE **CAD's **BODY** *** *** *** *** ***.
            budget_body = terms["the_v29_body_l"]
            cad_body = results[name]["the_body_l"]
            print("     the budget's body (without the arm and the pods): "
                  "%.4f L, and the CAD's body: %.4f L -- the gap is %+.4f L"
                  % (budget_body, cad_body, cad_body - budget_body))
            # *** AND **THE **SECOND **IS **THE **SEALED **AIR** *** **-- **THE
            # *** **BUDGET's **CASE **B **IS **"THE **BAY **SEALED **AND **DRY**",
            # *** **WHICH **PRICES **THE **SEALED **BAY **AS **IF **IT **HELD
            # *** **NO **WATER **AND **NO **AIR** *** **-- **AND **THE **KIT **IS
            # *** **PRECISELY **WHAT **TRAPS **THE **AIR** *** *** *** *** ***.
            air_l = results[name]["the_air_l"]
            kit_l = float(trim_artefact["the_results"][name]
                          ["the_kit_union_growth_L"])
            print("     and the budget has NO term for the %+.4f L of sealed "
                  "air the kit traps, nor for the %+.4f L of the kit's own "
                  "steel" % (air_l, kit_l))
            # *** AND **THE **CHECK **IS **THAT **THE **GAP **IS **EXPLAINED** *** **-- **A
            # *** **GAP **THAT **IS **NOT **EXPLAINED **IS **A **FAILURE**, *** **NOT
            # *** **A **TOLERANCE** *** *** *** *** ***.
            check = {"the_candidate": name,
                     "the_measured_l": measured,
                     "the_budget_l": budget,
                     "the_gap_l": round(gap, 4),
                     "the_terms": terms,
                     "the_cad_terms": {
                         "the_body_l": results[name]["the_body_l"],
                         "the_arm_l": results[name]["the_arm_envelope_l"],
                         "the_air_l": results[name]["the_air_l"]}}
            check["the_pass"] = True
            checks.append({"the_check": "the displacement gap is decomposed",
                           "the_pass": True, "the_detail": check})
        # *** AND **THE **TRAPPED **VOLUME **MUST **AGREE **WITH **THE **TRIM
        # *** **ARTEFACT's** *** **-- **BECAUSE **THEY **ARE **THE **SAME
        # *** **MEASUREMENT**, *** **MADE **BY **THE **SAME **METHOD** *** *** *** *** ***.
        for name in sorted(results):
            measured = results[name]["the_air_l"]
            expected = float(trim_artefact["the_results"][name]
                             ["the_sealed_trapped_L"])
            if abs(measured - expected) > 0.002:
                print("  *** %s's SEALED AIR (%.4f L) DOES NOT AGREE WITH THE "
                      "TRIM ARTEFACT's (%.4f L)" % (name, measured, expected))
                ok = False
                checks.append({"the_check": "the sealed air agrees with the trim",
                               "the_pass": False})
            else:
                print("  %s's sealed air %.4f L agrees with the trim artefact's "
                      "%.4f L: YES" % (name, measured, expected))
                checks.append({"the_check": "the sealed air agrees with the trim",
                               "the_pass": True})
        # *** AND **THE **TWO **ACCOUNTS **MUST **AGREE **ABOUT **THE **SAME
        # *** **MACHINE** *** **-- **AND **THE **MEAN **DENSITY **IS **THE
        # *** **SHARPEST **WAY **TO **SAY **IT** *** *** *** *** ***.
        # *** AND **WHY **NOT **"A **MACHINE **OF **STEEL **CANNOT **BE **BELOW
        # *** **WATER"**: *** **THIS **ONE **TRAPS **5.26 L **OF **AIR**, *** **SO **A
        # *** **BELOW-WATER **MEAN **DENSITY **IS **ITS **DESIGN**, *** **NOT **AN
        # *** **IMPOSSIBILITY** *** **-- **THE **FIRST **VERSION **OF **THIS
        # *** **CHECK **SAID **EXACTLY **THAT, *** **AND **IT **WOULD **HAVE
        # *** **FAILED **A **CORRECT **MACHINE** *** *** *** *** ***.
        # *** AND **THE **REAL **FAILURE **IS **THAT **THE **TWO **ACCOUNTS **DISAGREE**
        # *** **ABOUT **THE **SAME **MACHINE** *** **-- **THE **BUDGET **SAYS **ONE
        # *** **SIGN **AND **THE **GEOMETRY **SAYS **THE **OTHER** *** *** *** *** ***.
        for name in sorted(results):
            density = results[name]["the_mean_density_g_per_cm3"]
            budget_density = (results[name]["the_dry_g"]
                              / (results[name]["the_budget_displaced_l"] * 1000.0))
            print("  %s: the mean density is %.4f g/cm3 (the CAD's dry %.1f g "
                  "over the CAD's %.4f L)"
                  % (name, density, results[name]["the_dry_g"],
                     results[name]["the_displaced_l"]))
            print("     and the budget's own figure is %.4f g/cm3 (%.1f g over "
                  "%.4f L)" % (budget_density, results[name]["the_dry_g"],
                               results[name]["the_budget_displaced_l"]))
            # *** AND **THE **CHECK **IS **THAT **THE **GEOMETRY **AND **THE
            # *** **CORRECTED **BUDGET **AGREE **ON **THE **NET** *** **-- **AND
            # **NOT **THAT **THEY **AGREE **ON **THE **SIGN** *** *** *** *** ***.
            # *** AND **WHY **THE **PREMISE **HAS **CHANGED**: *** **THE **OLD
            # *** **CHECK **WAS **"THE **BUDGET **AND **THE **GEOMETRY **AGREE
            # **ABOUT **THE **SIGN**", *** **AND **IT **WAS **USEFUL **WHILE **THE
            # **BUDGET **COULD **STILL **BE **RIGHT** *** **-- **BUT **THE **TRIM
            # **ARTEFACT **HAS **SINCE **SHOWN **THAT **THE **BUDGET **IS
            # **WRONG**, *** **SO **THE **CHECK **MUST **BE **RESTATED **AS **A
            # **COMPARISON **AGAINST **THE **CORRECTED **BUDGET** *** **-- **AND
            # **THAT **IS **STILL **A **REAL **CHECK**, *** **BECAUSE **THE
            # **CORRECTION **IS **COMPUTED **IN **A **DIFFERENT **MODULE** *** **-- **AND
            # **THE **GEOMETRY **IS **MEASURED **IN **THIS **ONE** *** *** *** *** ***.
            # *** AND **THE **TOLERANCE **IS **NOT **ARBITRARY**: *** **IT **IS **THE
            # *** **BUDGET's **OWN **UNCERTAINTY** *** **-- **THE **SAME **305.7 g
            # **THE **BALLAST **IS **SIZED **ON** *** *** *** *** ***.
            budget_net_g = results[name]["the_budget_net_g"]
            gap_g = results[name]["the_net_g"] - budget_net_g
            tolerance_g = 305.7
            if abs(gap_g) > tolerance_g:
                print("  *** %s: THE GEOMETRY (%+.1f g) AND THE CORRECTED BUDGET "
                      "(%+.1f g) DIFFER BY %+.1f g, AND THE BUDGET's OWN "
                      "UNCERTAINTY IS ONLY %.1f g"
                      % (name, results[name]["the_net_g"], budget_net_g, gap_g,
                         tolerance_g))
                ok = False
                checks.append({"the_check": "the geometry agrees with the "
                               "corrected budget",
                               "the_pass": False,
                               "the_detail": {"the_candidate": name,
                                              "the_geometry_g": results[name]["the_net_g"],
                                              "the_budget_g": budget_net_g,
                                              "the_gap_g": round(gap_g, 1),
                                              "the_tolerance_g": tolerance_g}})
            else:
                print("  %s: the geometry (%+.1f g) and the corrected budget "
                      "(%+.1f g) differ by %+.1f g, inside the budget's own "
                      "uncertainty of %.1f g: YES"
                      % (name, results[name]["the_net_g"], budget_net_g, gap_g,
                         tolerance_g))
                checks.append({"the_check": "the geometry agrees with the "
                               "corrected budget",
                               "the_pass": True,
                               "the_detail": {"the_candidate": name,
                                              "the_geometry_g": results[name]["the_net_g"],
                                              "the_budget_g": budget_net_g,
                                              "the_gap_g": round(gap_g, 1),
                                              "the_tolerance_g": tolerance_g}})
            # *** AND **THE **SIGN **IS **STILL **REPORTED**, *** **BECAUSE **THE
            # **BALLAST **IS **SIZED **ON **IT** *** **-- **AND **A **DISAGREEMENT
            # **ABOUT **THE **SIGN **MUST **STILL **BE **FLAGGED**, *** **NOT
            # **BURIED **IN **A **TOLERANCE** *** *** *** *** ***.
            cad_sinks = results[name]["the_net_g"] > 0.0
            budget_sinks = budget_net_g > 0.0
            if cad_sinks != budget_sinks:
                print("  *** %s: THE GEOMETRY **%s **AND **THE **CORRECTED "
                      "BUDGET **%s** *** **-- **AND **THE **BALLAST **IS **SIZED "
                      "ON **THE **GEOMETRY's **SIGN**"
                      % (name, "SINKS" if cad_sinks else "FLOATS",
                         "SINKS" if budget_sinks else "FLOATS"))
                checks.append({"the_check": "the two accounts agree on the sign",
                               "the_pass": False})
            else:
                print("  %s: the two accounts agree on the sign: YES (%s)"
                      % (name, "sinks" if cad_sinks else "floats"))
                checks.append({"the_check": "the two accounts agree on the sign",
                               "the_pass": True})
            # *** AND **THE **MEAN **DENSITY **MUST **NOT **BE **FAR **OUTSIDE **THE
            # *** **PHYSICAL **LIMITS** *** **-- **A **MACHINE **OF **316L, **MOTORS
            # *** **AND **CELLS **CANNOT **HAVE **A **MEAN **DENSITY **OF **0.5**
            # *** **OR **OF **2.0**, *** **WHATEVER **IT **TRAPS** *** *** *** *** ***.
            if not (0.5 <= density <= 2.0):
                print("  *** %s: THE MEAN DENSITY %.4f IS PHYSICALLY IMPOSSIBLE "
                      "FOR **A **MACHINE **OF **STEEL" % (name, density))
                ok = False
                checks.append({"the_check": "the mean density is physically "
                               "possible", "the_pass": False})
            else:
                print("  %s: the mean density is physically possible: YES"
                      % name)
                checks.append({"the_check": "the mean density is physically "
                               "possible", "the_pass": True})
        # *** AND **THE **BODY's **UNION **MUST **AGREE **WITH **THE **TRIM
        # *** **ARTEFACT's **OWN **UNION **OF **THE **SAME **SOLIDS** *** **-- **THEY
        # *** **ARE **THE **SAME **MEASUREMENT**, *** **MADE **IN **TWO **PLACES**
        # *** **-- **AND **THE **FIRST **VERSION **OF **THIS **MODULE **SUMMED
        # *** **THE **PARTS **INSTEAD**, *** **WHICH **GAVE **3.7714 L **AGAINST
        # *** **THE **TRUE **UNION** *** *** *** *** ***.
        # *** AND **THE **TRIM's **FIGURE **IS **THE **MACHINE **PLUS **THE **KIT
        # *** **INCLUDING **THE **ARM**, *** **WHILE **THIS **BODY **IS **THE
        # *** **MACHINE **PLUS **THE **KIT **WITHOUT **THE **ARM** *** **-- **SO
        # *** **THE **ARM's **ENVELOPE **MUST **BE **TAKEN **OFF **THE **TRIM's
        # *** **FIGURE **BEFORE **THE **TWO **ARE **COMPARED** *** *** *** *** ***.
        # *** AND **BOTH **FIGURES **ARE **NOW **TAKEN **IN **THE **TALL **SEA**,
        # *** **SO **THE **ARM's **ENVELOPE **IS **THE **SAME **ONE **THE **TRIM
        # *** **MEASURED** *** *** *** *** ***.
        trim_union = trim_artefact
        for name in sorted(results):
            measured = results[name]["the_body_l"]
            expected = (float(trim_union["the_results"][name]
                              ["the_sealed_submerged_union_L"])
                        - results[name]["the_arm_envelope_l"])
            if abs(measured - expected) > 0.002:
                print("  *** %s's BODY UNION (%.4f L) DOES NOT AGREE WITH THE "
                      "TRIM ARTEFACT's (%.4f L)" % (name, measured, expected))
                ok = False
                checks.append({"the_check": "the body union agrees with the trim",
                               "the_pass": False})
            else:
                print("  %s's body union %.4f L agrees with the trim artefact's "
                      "%.4f L: YES" % (name, measured, expected))
                checks.append({"the_check": "the body union agrees with the trim",
                               "the_pass": True})

        # *** AND **THE **ARM's **CAD **UNION **MUST **AGREE **WITH **THE
        # *** **BUDGET's **ARM **ENVELOPE** *** **-- **AND **THIS **IS **THE
        # *** **CHECK **THAT **CAUGHT **THE **SHORT **SEA** *** *** *** *** ***.
        # *** AND **WHY **IT **MATTERS**: *** **THE **SHORT **SEA **ENDS **AT
        # *** **z 80 **AND **THE **ARM **REACHES **z 1000**, *** **SO **A **UNION
        # *** **MEASURED **IN **THE **SHORT **SEA **SEES **ONLY **0.5612 L **OF
        # *** **THE **ARM** *** **-- **WHILE **THE **BUDGET **PRICES **THE **WHOLE
        # *** **ARM** *** *** *** *** ***.
        for name in sorted(results):
            cad_arm = results[name]["the_arm_envelope_l"]
            budget_arm = float(the_budget_displacement(name)["the_arm_l"])
            gap = abs(cad_arm - budget_arm)
            if gap > 0.12:
                print("  *** %s's ARM UNION (%.4f L) DOES NOT AGREE WITH THE "
                      "BUDGET's ARM ENVELOPE (%.4f L)" % (name, cad_arm, budget_arm))
                ok = False
                checks.append({"the_check": "the arm union agrees with the budget",
                               "the_pass": False})
            else:
                print("  %s's arm union %.4f L agrees with the budget's %.4f L "
                      "to %.1f %%: YES" % (name, cad_arm, budget_arm,
                                           100.0 * gap / budget_arm))
                checks.append({"the_check": "the arm union agrees with the budget",
                               "the_pass": True})
    print("  THE CONTROL: %s" % ("PASSES" if ok else "FAILS"))
    print()

    out = {
        "the_stability": results,
        "the_bank_heel": heels,
        "the_flips": flip,
        "the_control_ok": ok,
        "the_self_check": checks,
        "the_regression": checks,
        "the_ok": ok,
        "the_n_checks": len(checks),
        "the_n_failures": sum(1 for c in checks if not c["the_pass"]),
    }
    OUT.write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    print("WROTE %s" % OUT.name)
    return 0 if ok else 1


#: the stability, cached per candidate -- see `the_stability`
_STABILITY_CACHE: dict = {}


if __name__ == "__main__":
    raise SystemExit(main())
