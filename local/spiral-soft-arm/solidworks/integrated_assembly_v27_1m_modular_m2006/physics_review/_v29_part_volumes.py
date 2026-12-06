"""THE PER-PART VOLUME TABLE — THE REFERENCE FOR SOLIDWORKS.

This is the independent reference. It reads the assembly's STEP with
OCC and produces, for every part:

  * the solid count,
  * the total volume,
  * the bounding box,
  * the centre of gravity.

Two uses:

  1. It is the number SolidWorks' own kernel must reproduce. If SW
     says a part is 12 345.67 mm^3 and OCC says 12 345.66, the
     import was faithful. If they differ, the STEP contains geometry
     that one of the two kernels reads differently -- which is
     exactly the class of defect that makes a model "not display
     properly" in one CAD system.

  2. It is the checklist. Each part gets an index and a name, so
     the numbers can be compared part by part, and a mismatch can be
     localised to ONE part instead of to the whole assembly.

THE NAMES COME FROM XCAF
------------------------
The first attempt read the names out of the file's text with a
regular expression and de-duplicated them. That is WRONG: the file
has 160 solids but only 149 distinct product names (several parts
repeat, e.g. the three identical bearings), so every name after the
first repeat was attached to the wrong solid.

STEPCAFControl_Reader walks the assembly tree itself and gives each
leaf the label that belongs to it. That is what this script uses.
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
ASSEMBLY = HERE.parent
OUT = HERE / "_v29_part_volume_table.json"

#: 316L stainless, g/cm^3
DENSITY_G_CM3 = 7.98


def measure(shape):
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib

    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    volume = props.Mass()
    centre = props.CentreOfMass()

    box = Bnd_Box()
    BRepBndLib.Add_s(shape, box, True)
    xmin, ymin, zmin, xmax, ymax, zmax = box.Get()

    return {
        "the_volume_mm3": volume,
        "the_mass_g": volume * 1e-3 * DENSITY_G_CM3,
        "the_centre_mm": [centre.X(), centre.Y(), centre.Z()],
        "the_bbox_mm": [xmax - xmin, ymax - ymin, zmax - zmin],
    }


def the_parts(path):
    """The assembly's parts, as (name, shape) pairs, with the names
    taken from the assembly tree by XCAF."""
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TDocStd import TDocStd_Document
    from OCP.TCollection import TCollection_ExtendedString, TCollection_AsciiString
    from OCP.XCAFDoc import XCAFDoc_DocumentTool
    from OCP.XCAFApp import XCAFApp_Application
    from OCP.TDF import TDF_LabelSequence, TDF_Label
    from OCP.TDataStd import TDataStd_Name
    from OCP.TDF import TDF_Tool

    app = XCAFApp_Application.GetApplication_s()
    document = TDocStd_Document(TCollection_ExtendedString("MDTV-XCAF"))
    reader = STEPCAFControl_Reader()
    reader.SetNameMode(True)
    reader.SetColorMode(True)
    reader.SetLayerMode(True)
    if not reader.ReadFile(str(path)):
        raise RuntimeError("the STEP file could not be read")
    if not reader.Transfer(document):
        raise RuntimeError("the STEP file could not be transferred")

    tool = XCAFDoc_DocumentTool.ShapeTool_s(document.Main())
    labels = TDF_LabelSequence()
    tool.GetFreeShapes(labels)

    out = []
    visited = set()

    def the_label_name(label):
        attr = TDataStd_Name()
        if label.FindAttribute(TDataStd_Name.GetID_s(), attr):
            text = TCollection_AsciiString(attr.Get())
            return text.ToCString()
        return ""

    def walk(label, path_names):
        if label.IsNull():
            return
        entry = TDF_Label()
        if tool.IsAssembly_s(label):
            children = TDF_LabelSequence()
            tool.GetComponents_s(label, children)
            for index in range(1, children.Length() + 1):
                child = children.Value(index)
                name = ""
                ref = TDF_Label()
                if tool.GetReferredShape_s(child, ref):
                    name = the_label_name(ref)
                walk(child, path_names + [name] if name else path_names)
            return
        if tool.IsReference_s(label):
            ref = TDF_Label()
            if tool.GetReferredShape_s(label, ref):
                walk(ref, path_names)
            return
        if tool.IsSimpleShape_s(label) or tool.IsFree_s(label):
            shape = tool.GetShape_s(label)
            if shape is not None and not shape.IsNull():
                # the label's entry number, so a part that appears
                # twice in the tree is only listed once
                entry = (str(label.EntryDumpToString())
                         if hasattr(label, "EntryDumpToString")
                         else str(label.Tag()))
                if entry in visited:
                    return
                visited.add(entry)
                name = the_label_name(label)
                if not name and path_names:
                    name = path_names[-1]
                out.append((name, shape))

    for index in range(1, labels.Length() + 1):
        walk(labels.Value(index), [])

    return out


def main() -> int:
    print("=" * 78)
    print("THE PER-PART VOLUME TABLE — THE REFERENCE FOR SOLIDWORKS")
    print("=" * 78)
    target = ASSEMBLY / "SpiRobs_v27_1m模块化总装.step"
    if not target.exists():
        print("   the assembly is missing: %s" % target)
        return 1

    parts = the_parts(target)
    print("   %s" % target.name)
    print("   %d solid parts" % len(parts))
    print()

    rows = []
    total = 0.0
    total_mass = 0.0
    for index, (name, shape) in enumerate(parts):
        try:
            data = measure(shape)
        except Exception as exc:
            print("   %3d %-44s  MEASURE FAILED: %s"
                  % (index, name[:44], exc))
            continue
        total += data["the_volume_mm3"]
        total_mass += data["the_mass_g"]
        rows.append({"the_index": index, "the_name": name, **data})
        if index < 15 or index >= len(parts) - 3:
            print("   %3d %-44s %14.4f mm^3  %10.2f g"
                  % (index, name[:44], data["the_volume_mm3"], data["the_mass_g"]))
        elif index == 15:
            print("   ...")

    print()
    print("   THE TOTAL: %.4f mm^3, %.1f g at 316L" % (total, total_mass))
    print()

    # the named parts, so the table can be checked part by part
    print("   THE NAMED PARTS")
    for row in rows:
        if row["the_name"]:
            print("      %-42s %14.4f mm^3"
                  % (row["the_name"][:42], row["the_volume_mm3"]))
    print()

    data = {
        "the_file": target.name,
        "the_part_count": len(rows),
        "the_total_volume_mm3": total,
        "the_total_mass_g": total_mass,
        "the_density_g_cm3": DENSITY_G_CM3,
        "the_parts": rows,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=float),
                   encoding="utf-8")
    print("written: %s" % OUT.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
