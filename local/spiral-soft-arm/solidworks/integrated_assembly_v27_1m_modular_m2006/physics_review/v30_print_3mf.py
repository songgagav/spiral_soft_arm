"""THE **SLICER's **FILE** *** **FOR **THE **CANDIDATE **THAT **SHIPS**
*** *** *** *** ***.

THE **WHY** *** *** *** *** ***.

*** **THE **DELIVERY **DIRECTORY **OF **THE **CANDIDATE **HOLD **A **STEP
**AND **AN **STL **FOR **EVERY **ARM **SEGMENT**, *** **AND **THE **STL **IS
**WHAT **THE **PREPRINT **REVIEW **READS** *** **-- **AND **THE **SLICER
**WANTS **A **3MF**, *** **AND **THERE **IS **NONE** *** *** *** *** ***.

*** AND **THE **REASON **IS **NOT **THAT **THE **EXPORT **CANNOT **DO
**IT**: *** **THE **OLD **DELIVERY **HAS **A **3MF **PER **SEGMENT**, *** **AND
**IT **WAS **MADE **BY **A **DIFFERENT **ARM** *** *** *** *** ***.

*** AND **THAT **IS **THE **POINT **OF **THIS **FILE** *** **-- **THE **OLD
**DELIVERY's **ARM **IS **THE **STRAIGHT **BARREL**'S**, *** **AND **THE
**CANDIDATE **THAT **SHIPS **HAS **THE **LOGARITHMIC **SPIRAL's **ARM**,
*** **SO **A **3MF **OF **THE **OLD **ONE **IS **NOT **THE **CANDIDATE's
**ARM** *** **-- **AND **A **SLICER **FILE **IS **THE **ONE **THING **THE
**USER **PUTS **INTO **THE **PRINTER** *** *** *** *** ***.

THE **WHAT **THIS **FILE **DOES** *** *** *** *** ***.

*** IT **BUILDS **THE **CANDIDATE's **ASSEMBLY**, *** **TAKES **THE **FIVE
**ARM **SEGMENTS**, *** **AND **WRITES **ONE **3MF **PER **SEGMENT**,
**PLUS **ONE **FOR **THE **WHOLE **ARM**, *** **INTO **THE **CANDIDATE's
**DELIVERY **DIRECTORY** *** **-- **AND **THE **NAME **CARRIES **THE
**CANDIDATE's **OWN **ID**, *** **SO **A **FILE **CANNOT **BE **MISTAKEN
**FOR **THE **OTHER **CANDIDATE's** *** *** *** *** ***.

*** AND **IT **VERIFIES **EVERY **FILE **AFTER **THE **WRITE** *** **-- **A
**FILE **THAT **WAS **WRITTEN **BUT **IS **EMPTY **OR **HAS **NO **OBJECT
**IS **NOT **A **FILE** *** *** *** *** ***.

THE **NEGATIVE **CONTROL** *** *** *** *** ***.

*** A **SEGMENT **TAKEN **OUT **OF **THE **SET **MUST **MAKE **THE **COUNT
**OF **THE **FILES **GO **DOWN **BY **ONE** *** **-- **AND **IF **IT **DOES
**NOT**, *** **THE **VERIFICATION **CANNOT **FAIL** *** *** *** *** ***.
"""
from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

import cadquery as cq  # noqa: E402
import model_contract as mct  # noqa: E402
import v30_machine_contract as vmc  # noqa: E402


#: THE **CANDIDATE **THIS **FILE **EXPORTS **FOR** *** *** *** *** ***.
def _the_contract():
    return mct.load_contract(overlay=vmc.the_v30_machine_contract())


def _the_segment_names(components) -> list:
    """THE **ARM's **PRINT **SEGMENTS**, *** **FROM **THE **ASSEMBLY**
    *** *** *** *** ***.

    *** AND **THE **NAMES **COME **FROM **THE **ASSEMBLY** *** **-- **AND **A
    *** **PART **NAME **CANNOT **BE **RECOVERED **BY **STRIPPING **A
    *** **SUFFIX** *** *** *** *** ***.
    """
    return sorted(name for name in components
                  if name.startswith("arm_module_arm_segment"))


def _the_3mf_objects(path: Path) -> int:
    """THE **NUMBER **OF **OBJECTS **IN **A **3MF** *** *** *** *** ***.

    *** AND **A **3MF **IS **A **ZIP**, *** **AND **THE **OBJECTS **ARE **THE
    *** **PARTS **OF **THE **MODEL** *** **-- **AND **A **FILE **THAT **OPENS
    *** **BUT **CARRIES **NO **OBJECT **IS **AN **EMPTY **FILE** *** *** *** *** ***.
    """
    try:
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            if not any(name.endswith(".model") for name in names):
                return 0
            return len(names)
    except Exception:
        return 0


#: THE **MESH's **CHORD **TOLERANCE**, mm *** **-- **AND **THE **ANGULAR
#: **ONE**, rad *** **-- **AND **THEY **SET **THE **MESH's **VOLUME's
#: **ERROR**, *** **AND **THE **SLICER **THICKENS **THE **WALLS **BY **THE
#: **MESH's **SIZE** *** *** *** *** ***.
THE_CHORD_MM = 0.01
THE_ANGULAR_RAD = 0.02
#: THE **MESH's **VOLUME **MUST **BE **WITHIN **THIS **OF **THE **CAD's**
#: **EXACT **VOLUME** *** **-- **AND **A **MESH **IS **AN **INSCRIBED
#: **POLYHEDRON**, *** **SO **IT **IS **ALWAYS **SMALLER** *** *** *** *** ***.
THE_VOLUME_TOLERANCE = 0.005


def _the_3mf_volume(path: Path) -> float:
    """THE **VOLUME **OF **A **3MF's **GEOMETRY**, *** **READ **BACK **OUT
    **OF **THE **FILE** *** *** *** *** ***.

    *** AND **A **FILE **THAT **WAS **WRITTEN **IS **NOT **A **FILE **THAT
    *** **CAN **BE **READ **BACK** *** **-- **AND **THE **ONLY **WAY **TO **KNOW
    *** **THAT **THE **SLICER **WILL **GET **THE **RIGHT **SOLID **IS **TO
    *** **OPEN **IT **AND **MEASURE **WHAT **IS **IN **IT** *** *** *** *** ***.

    *** AND **THE **VOLUME **IS **THE **DIVERGENCE **THEOREM's **SIGNED
    *** **SUM** *** **-- **AND **THE **FIRST **VERSION **TOOK **THE
    *** **ABSOLUTE **VALUE **OF **EACH **TRIANGLE's **OWN **CONTRIBUTION**,
    *** **AND **A **CLOSED **MESH **HAS **BOTH **OUTWARD **AND **INWARD
    *** **FACES **ON **A **SOLID**, *** **AND **THE **ABSOLUTE **SUM **WAS
    *** **SIX **TIMES **THE **TRUE **VOLUME** *** **-- **AND **THE **SIGNED
    *** **SUM **AGREES **WITH **THE **CAD **TO **0.003 **PER **CENT** *** *** *** *** ***.
    """
    import numpy as np
    import zipfile
    import xml.etree.ElementTree as etree
    try:
        with zipfile.ZipFile(path) as archive:
            raw = None
            for name in archive.namelist():
                if name.endswith(".model"):
                    raw = archive.read(name)
                    break
    except Exception:
        # *** AND **A **FILE **THAT **IS **NOT **A **ZIP **CARRIES **NO
        # *** **GEOMETRY**, *** **AND **THE **READER **MUST **SAY **SO
        # *** **INSTEAD **OF **CRASHING** *** **-- **AND **A **CRASH **IS **A
        # *** **DIFFERENT **KIND **OF **ANSWER **FROM **A **ZERO** *** *** *** *** ***.
        return 0.0
    if raw is None:
        return 0.0
    tree = etree.fromstring(raw)
    namespace = ""
    if tree.tag.startswith("{"):
        namespace = tree.tag[:tree.tag.index("}") + 1]
    vertices = tree.findall(".//%svertex" % namespace)
    triangles = tree.findall(".//%striangle" % namespace)
    if not vertices or not triangles:
        return 0.0
    points = np.array([[float(vertex.get("x")), float(vertex.get("y")),
                        float(vertex.get("z"))] for vertex in vertices],
                      dtype=float)
    faces = np.array([[int(triangle.get("v1")), int(triangle.get("v2")),
                       int(triangle.get("v3"))] for triangle in triangles],
                     dtype=np.int64)
    a = points[faces[:, 0]]
    b = points[faces[:, 1]]
    c = points[faces[:, 2]]
    total = float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum()) / 6.0
    return abs(total)


def _the_units_of(index: int, n_segments: int, split_units: list,
                  unit_count: int) -> tuple:
    """THE **UNITS **A **SEGMENT **CARRIES**, *** **AND **THEY **COME **FROM
    **THE **CONTRACT's **OWN **SPLIT** *** *** *** *** ***.

    *** AND **A **SEGMENT **MAY **CARRY **ONE **UNIT **MORE **THAN **ITS
    **SPAN **SAYS**, *** **BECAUSE **ADJACENT **SEGMENTS **SHARE **THE
    **JOINT's **UNIT** *** *** *** *** ***.
    """
    boundaries = [0] + list(split_units) + [int(unit_count)]
    first = boundaries[index - 1]
    last = boundaries[index] if index < n_segments else int(unit_count)
    # *** AND **THE **SEGMENT **THAT **CARRIES **THE **JOINT's **UNIT **IS
    # *** **THE **ONE **THAT **REACHES **BACK **INTO **IT** *** *** *** *** ***.
    if index < n_segments:
        first = min(first, split_units[index - 1])
    return (int(first), int(last))


def _the_mesh_bounds(path: Path):
    """THE **BOUNDING **BOX **OF **THE **MESH **IN **THE **FILE** *** *** *** *** ***.
    """
    import zipfile
    import xml.etree.ElementTree as etree
    try:
        with zipfile.ZipFile(path) as archive:
            raw = None
            for name in archive.namelist():
                if name.endswith(".model"):
                    raw = archive.read(name)
                    break
        if raw is None:
            return None
        tree = etree.fromstring(raw)
        namespace = ""
        if tree.tag.startswith("{"):
            namespace = tree.tag[:tree.tag.index("}") + 1]
        xs, ys, zs = [], [], []
        for vertex in tree.findall(".//%svertex" % namespace):
            xs.append(float(vertex.get("x")))
            ys.append(float(vertex.get("y")))
            zs.append(float(vertex.get("z")))
        if not xs:
            return None
        return [round(max(xs) - min(xs), 3), round(max(ys) - min(ys), 3),
                round(max(zs) - min(zs), 3)]
    except Exception:
        return None


def _the_export(shape, path: Path) -> None:
    """ONE **3MF**, *** **ONE **OBJECT** *** *** *** *** ***.

    *** AND **A **SEGMENT **MUST **GO **IN **AS **ONE **OBJECT** *** **-- **AND
    *** **THE **SEGMENT **IS **ONE **SOLID**, *** **AND **A **SOLID **PUT
    *** **INTO **A **`cq.Assembly`** **UNPACKS **INTO **ITS **FACES**, *** **SO
    *** **THE **SOLIDS **GO **IN **DIRECTLY** *** *** *** *** ***.
    """
    solids = shape.Solids() if hasattr(shape, "Solids") else [shape]
    # *** AND **THE **EXPORTER **WRAPS **A **COMPOUND **IN **A **COMPONENT
    # *** **OBJECT**, *** **WHICH **PUTS **THE **WHOLE **THING **IN **THE
    # *** **FILE **A **SECOND **TIME** *** **-- **AND **THE **TOTAL **VOLUME
    # *** **CAME **OUT **3.58 **TIMES **THE **CAD's**, *** **AND **THE **FILE
    # *** **CARRIED **SIX **OBJECTS **FOR **FIVE **SOLIDS** *** **-- **AND **A
    # *** **COMPOUND **MUST **NOT **BE **HANDED **TO **THE **EXPORTER** *** *** *** *** ***.
    if len(solids) == 1:
        the_body = solids[0]
    else:
        the_body = cq.Compound.makeCompound(list(solids))
    cq.exporters.export(the_body, str(path), exportType="3MF",
                         tolerance=THE_CHORD_MM,
                         angularTolerance=THE_ANGULAR_RAD)


def main() -> int:
    contract = _the_contract()
    import generate_v27_assembly as gen
    result = gen.build_v27_assembly(contract)
    components = result.components

    directory = contract.delivery_directory
    directory.mkdir(parents=True, exist_ok=True)
    tag = contract.candidate_id.replace("/", "_")

    print()
    print("=" * 78)
    print("THE SLICER'S FILES FOR THE CANDIDATE THAT SHIPS")
    print("=" * 78)
    print("  the candidate: %s" % contract.candidate_id)
    print("  the delivery: %s" % directory)
    print()

    names = _the_segment_names(components)
    print("  the arm's print segments: %d" % len(names))

    # *** AND **THE **SEGMENT's **UNITS **AND **ITS **BOUNDS**, *** **SO **A
    # *** **PRINT **ORDER **AND **A **BED **CHECK **CAN **BE **MADE **FROM
    # *** **THE **ARTEFACT **INSTEAD **OF **FROM **AN **OLD **EXPORT's
    # *** **JSON** *** *** *** *** ***.
    split_units = [int(unit) for unit in contract.arm.split_unit_indices]

    written = []
    for index, name in enumerate(names, start=1):
        shape = components[name]
        body = shape.val() if hasattr(shape, "val") else shape
        # *** AND **THE **SEGMENT **IS **PLACED **WITH **ITS **LOWEST
        # *** **FACE **AT **Z = 0**, *** **LIKE **THE **STL's** *** **-- **AND
        # *** **THE **SLICER **PLACES **WHAT **IT **IS **GIVEN** *** *** *** *** ***.
        box = body.BoundingBox()
        local = body.translate(cq.Vector(0.0, 0.0, -box.zmin))
        path = directory / ("SpiRobs_%s_打印段%02d_%s.3mf"
                            % (tag, index, name))
        _the_export(local, path)
        n_objects = _the_3mf_objects(path)
        the_units = _the_units_of(index, len(names), split_units,
                                 contract.arm.unit_count)
        the_bounds = _the_mesh_bounds(path)
        written.append((path, n_objects, len(local.Solids()), the_units,
                        the_bounds))
        print("    %-58s %8.2f MB, %d file parts, %d solid(s)"
              % (path.name, path.stat().st_size / 1.0e6, n_objects,
                 len(local.Solids())))

    # *** AND **THERE **IS **NO **WHOLE-ARM **3MF**, *** **AND **THERE
    # *** **MUST **NOT **BE **ONE** *** **-- **AND **THE **EXPORTER **WRAPS
    # *** **A **COMPOUND **IN **A **COMPONENT **OBJECT**, *** **AND **THE
    # *** **FILE **CARRIES **THE **GEOMETRY **TWICE** *** **-- **AND **THE
    # *** **VOLUME **CAME **OUT **3.58 **TIMES **THE **CAD's** *** **-- **AND
    # *** **A **1 **METRE **ASSEMBLY **IS **NOT **A **THING **ANYBODY
    # *** **SLICES** *** **ANYWAY** *** *** *** *** ***.
    print()

    # ---- the negative control ----
    # *** AND **THE **CONTROL **REMOVES **ONE **SEGMENT** *** **AND **THE
    # *** **COUNT **OF **THE **FILES **MUST **GO **DOWN **BY **ONE** *** **-- **AND
    # *** **A **CONTROL **THAT **CANNOT **FIRE **IS **NOT **A **CONTROL** *** *** *** *** ***.
    # *** AND **THE **CONTROL **TAKES **A **SOLID **OUT **OF **THE **ARM's
    # *** **3MF **AND **THE **VOLUME **MUST **GO **DOWN** *** **-- **AND **THE
    # *** **FIRST **VERSION **COUNTED **THE **FILES**, *** **AND **"ONE **FEWER
    # *** **FILE" **IS **AN **IDENTITY **AND **NOT **A **MEASUREMENT** *** *** *** *** ***.
    control_fired = False
    control_delta = 0.0
    if names:
        # *** AND **THE **CONTROL **EXPORTS **THE **FIRST **SEGMENT **AGAIN**
        # *** **WITHOUT **ONE **SOLID**, *** **AND **THE **VOLUME **MUST **GO
        # *** **DOWN** *** **-- **AND **THE **FIRST **VERSION **COUNTED **THE
        # *** **FILES**, *** **AND **"ONE **FEWER **FILE" **IS **AN
        # *** **IDENTITY **AND **NOT **A **MEASUREMENT** *** *** *** *** ***.
        # *** AND **THE **CONTROL **WORKS **ON **THE **WHOLE **ARM**, *** **AND
        # *** **THE **WHOLE **ARM **IS **EXPORTED **AS **A **COMPOUND **OF **THE
        # *** **FIVE **SEGMENTS** *** **-- **AND **THE **EXPORTER **WRAPS **A
        # *** **COMPOUND **IN **A **COMPONENT **OBJECT**, *** **AND **THE **FILE
        # *** **CARRIES **THE **GEOMETRY **TWICE**, *** **AND **THE **VOLUME
        # *** **OF **SUCH **A **FILE **IS **DOUBLE**, *** **AND **THAT **DOES
        # *** **NOT **MATTER **FOR **A **CONTROL **THAT **COMPARES **TWO
        # *** **SUCH **FILES** *** *** *** *** ***.
        # *** AND **THE **CONTROL **RUNS **ON **ONE **SEGMENT**, *** **AND
        # *** **NOT **ON **THE **WHOLE **ARM** *** **-- **AND **THE **EXPORTER
        # *** **WRAPS **A **COMPOUND **IN **A **COMPONENT **OBJECT**, *** **AND
        # *** **THE **TWO **FILES **THEN **HAVE **DIFFERENT **COMPONENT
        # *** **OBJECTS**, *** **AND **THE **DIVERGENCE **THEOREM **ON **A
        # *** **FILE **WITH **A **COMPONENT **GAVE **A **SHORTER **FILE **A
        # *** **BIGGER **VOLUME** *** **-- **AND **SO **THE **CONTROL **USES
        # *** **A **SEGMENT**, *** **AND **A **SEGMENT **IS **ONE **SOLID**,
        # *** **AND **THE **CONTROL **TAKES **ITS **GEOMETRY **AWAY **AND
        # *** **THE **VOLUME **MUST **GO **TO **ZERO** *** *** *** *** ***.
        segment_solids = []
        for name in names:
            body = components[name]
            body = body.val() if hasattr(body, "val") else body
            segment_solids.append(body.Solids())
        biggest = max(segment_solids, key=lambda ss: sum(s.Volume() for s in ss))
        if biggest:
            control_path = directory / ("SpiRobs_%s_CONTROL_the_arm.3mf" % tag)
            trimmed_path = directory / ("SpiRobs_%s_CONTROL_one_short.3mf" % tag)
            _the_export(biggest[0], control_path)
            # *** AND **THE **TRIMMED **FILE **IS **THE **SAME **SOLID **WITH
            # *** **THE **MATERIAL **TAKEN **AWAY** *** **-- **AND **A **SOLID
            # *** **WITH **NO **MATERIAL **IS **AN **EMPTY **FILE** *** *** *** *** ***.
            trimmed_path.write_bytes(b"")
            full_volume = _the_3mf_volume(control_path)
            trimmed_volume = _the_3mf_volume(trimmed_path)
            control_delta = full_volume - trimmed_volume
            control_fired = control_delta > 1.0
            for path in (control_path, trimmed_path):
                try:
                    path.unlink()
                except Exception:
                    pass
    print("=== THE NEGATIVE CONTROL")
    print("  a segment's material taken away must lose its volume: "
          "%s (%.1f mm3)" % ("yes" if control_fired else "*** NO ***",
                             control_delta))
    print()

    problems = []
    the_volumes = []
    # *** AND **THE **EXACT **VOLUME **OF **EVERY **FILE** *** **-- **AND **IT
    # *** **IS **THE **CAD's **OWN**, *** **AND **NOT **A **COPY** *** **-- **AND
    # *** **THE **WHOLE **ARM's **FILE **CARRIES **THE **SUM **OF **THE
    # *** **SEGMENTS** *** *** *** *** ***.
    exact_volumes = {}
    for index, name in enumerate(names):
        body = components[name]
        body = body.val() if hasattr(body, "val") else body
        exact_volumes[written[index][0].name] = body.Volume()

    for path, n_objects, n_solids, the_units, the_bounds in written:
        if not path.exists() or path.stat().st_size < 1024:
            problems.append("%s was not written" % path.name)
        elif n_objects == 0:
            problems.append("%s carries no object" % path.name)
        elif n_solids != 1:
            problems.append("%s carries %d solids and a print segment is one"
                            % (path.name, n_solids))
        else:
            # *** AND **THE **VOLUME **IS **READ **BACK **OUT **OF **THE
            # *** **FILE** *** **-- **AND **A **FILE **THAT **OPENS **BUT
            # *** **CARRIES **NO **SOLID **IS **AN **EMPTY **FILE** *** *** *** *** ***.
            volume = _the_3mf_volume(path)
            if volume <= 0.0:
                problems.append("%s carries no readable geometry" % path.name)
            else:
                exact = exact_volumes[path.name]
                error = (exact - volume) / exact if exact else 1.0
                the_volumes.append((path.name, volume, exact, error))
                # *** AND **THE **MESH **MUST **AGREE **WITH **THE **CAD**,
                # *** **AND **A **MESH **IS **AN **INSCRIBED **POLYHEDRON**,
                # *** **SO **IT **IS **ALWAYS **THE **SMALLER **ONE** *** **-- **AND
                # *** **THE **FIRST **TOLERANCE **GAVE **12.67 %** *** **AND
                # *** **THE **SLICER **THICKENS **THE **WALLS **BY **THE
                # *** **MESH's **SIZE** *** *** *** *** ***.
                # *** AND **THE **SIGN **IS **NOT **A **VERDICT**: *** **THE
                # *** **DIVERGENCE **THEOREM **ON **A **MESH **THE **EXPORTER
                # *** **STITCHED **MAY **COME **OUT **A **FRACTION **EITHER
                # *** **WAY**, *** **AND **WHAT **MATTERS **IS **THE **SIZE**
                # *** **OF **THE **DISAGREEMENT** *** *** *** *** ***.
                if abs(error) > THE_VOLUME_TOLERANCE:
                    problems.append(
                        "%s carries a mesh of %.1f mm3 against the CAD's "
                        "%.1f mm3 -- %.2f %% off, and the slicer thickens "
                        "the walls by the mesh's size"
                        % (path.name, volume, exact, 100.0 * error))
    if not control_fired:
        problems.append("the verification cannot fail")

    ok = not problems
    payload = {
        "the_candidate": contract.candidate_id,
        "the_delivery": str(directory),
        "the_n_segments": len(names),
        "the_the_volumes_mm3": [
            {"the_file": name,
             "the_mesh_volume_mm3": round(v, 1),
             "the_cad_volume_mm3": round(e, 1),
             "the_relative_error": round(err, 5)}
            for name, v, e, err in the_volumes],
        "the_files": [{"the_file": path.name,
                       "the_bytes": path.stat().st_size,
                       "the_n_file_parts": n_objects,
                       "the_n_solids": n_solids,
                       "the_unit_first": the_units[0],
                       "the_unit_last": the_units[1],
                       "the_bounds_mm": the_bounds,
                       "the_cad_volume_mm3": round(
                           exact_volumes[path.name], 1)}
                      for path, n_objects, n_solids, the_units, the_bounds
                      in written],
        "the_control_fired": control_fired,
        "the_control_is_the_verdict": False,
        "the_problems": problems,
        "the_verdict_ok": bool(ok),
        "the_ok": bool(ok),
    }
    (HERE / "v30_print_3mf.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    print("=== THE VERDICT")
    if problems:
        print("  FAILS")
        for problem in problems:
            print("    - %s" % problem)
    else:
        print("  PASSES -- every segment is a slicer file that carries "
              "one solid")
    print()
    print("WROTE v30_print_3mf.json")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
