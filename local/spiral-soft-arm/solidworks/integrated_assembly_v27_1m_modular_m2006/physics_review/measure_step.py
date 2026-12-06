#!/usr/bin/env python
"""
measure_step.py -- OCC/OCP geometry measurement for STEP files.

For each STEP file it reports, using OpenCASCADE (OCP) only:
  * solid count, per-solid volume (mm^3) and surface area (mm^2)
  * per-solid centre of mass, bounding box, face count
  * overall (union) bounding box and volume-weighted centre of mass
  * STEPCAF assembly product names grouped by component (when available)
  * estimated mass in grams at 4 material densities

Usage:
  python measure_step.py [file1.step file2.step ...]
  (with no arguments, every *.step in this directory is measured)

Output: ocp_report.json in this directory.
"""

import json
import os
import sys
import time
import traceback

from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone, IFSelect_ReturnStatus
from OCP.TopAbs import (TopAbs_SOLID, TopAbs_SHELL, TopAbs_FACE, TopAbs_COMPOUND,
                        TopAbs_VERTEX, TopAbs_EDGE)
from OCP.TopExp import TopExp_Explorer
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.TopoDS import TopoDS
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
from OCP.BRepTools import BRepTools
from OCP.Interface import Interface_Static

DENSITIES = {
    "PLA_1.24": 1.24,
    "PETG_1.27": 1.27,
    "TPU_1.20": 1.20,
    "Nylon_PA12_1.01": 1.01,
}

HERE = os.path.dirname(os.path.abspath(__file__))


# --------------------------------------------------------------------------
# low level helpers
# --------------------------------------------------------------------------
def silence_occ():
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    try:
        from OCP.Message import Message
        messengers = Message.DefaultMessenger_s.Printers()
        for i in range(messengers.Length()):
            messengers.Value(i).SetTraceLevel(0)
    except Exception:
        pass


def collect_solids(shape):
    """Return every distinct TopoDS_Solid found under `shape`."""
    solids = []
    seen = set()
    exp = TopExp_Explorer(shape, TopAbs_SOLID)
    while exp.More():
        s = TopoDS.Solid_s(exp.Current())
        try:
            key = (s.TShape().this, s.Location().HashCode())
        except Exception:
            key = (id(s),)
        if key not in seen:
            seen.add(key)
            solids.append(s)
        exp.Next()
    return solids


def count_faces(solid):
    n = 0
    exp = TopExp_Explorer(solid, TopAbs_FACE)
    while exp.More():
        n += 1
        exp.Next()
    return n


def bbox_bnd(solid):
    """Standard (inflated) OCC bbox via BRepBndLib.Add."""
    box = Bnd_Box()
    try:
        BRepBndLib.Add_s(solid, box, True)
    except Exception:
        return None
    box.SetGap(0.0)
    xmin, ymin, zmin, xmax, ymax, zmax = box.Get()
    return [xmin, ymin, zmin, xmax, ymax, zmax]


def bbox_optimal(solid):
    """Tighter bbox via BRepBndLib.AddOptimal (exact-ish, uses geometry)."""
    box = Bnd_Box()
    try:
        BRepBndLib.AddOptimal_s(solid, box, True, False)
        box.SetGap(0.0)
        xmin, ymin, zmin, xmax, ymax, zmax = box.Get()
        if xmax < xmin:
            return None
        return [xmin, ymin, zmin, xmax, ymax, zmax]
    except Exception:
        return None


def bbox_vertices(solid):
    """Vertex/triangulation based bbox (tight, from face vertices + triangulation nodes)."""
    xs, ys, zs = [], [], []
    exp = TopExp_Explorer(solid, TopAbs_FACE)
    while exp.More():
        face = TopoDS.Face_s(exp.Current())
        try:
            loc = TopLoc_Location()
            tri = BRep_Tool.Triangulation_s(face, loc)
        except Exception:
            tri = None
        if tri is not None:
            try:
                trsf = loc.Transformation()
                n = tri.NbNodes()
                for i in range(1, n + 1):
                    p = tri.Node(i).Transformed(trsf)
                    xs.append(p.X()); ys.append(p.Y()); zs.append(p.Z())
            except Exception:
                pass
        try:
            vexp = TopExp_Explorer(face, TopAbs_VERTEX)
            while vexp.More():
                p = BRep_Tool.Pnt_s(TopoDS.Vertex_s(vexp.Current()))
                xs.append(p.X()); ys.append(p.Y()); zs.append(p.Z())
                vexp.Next()
        except Exception:
            pass
        exp.Next()
    if not xs:
        return None
    return [min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)]


def union_bbox(boxes):
    good = [b for b in boxes if b is not None]
    if not good:
        return None
    return [
        min(b[0] for b in good),
        min(b[1] for b in good),
        min(b[2] for b in good),
        max(b[3] for b in good),
        max(b[4] for b in good),
        max(b[5] for b in good),
    ]


def fmt_bbox(b):
    if b is None:
        return "n/a"
    return ("x[%.3f .. %.3f] y[%.3f .. %.3f] z[%.3f .. %.3f] "
            "(dx=%.3f dy=%.3f dz=%.3f)"
            % (b[0], b[3], b[1], b[4], b[2], b[5],
               b[3] - b[0], b[4] - b[1], b[5] - b[2]))


def masses(volume_mm3):
    return {name: volume_mm3 * d / 1000.0 for name, d in DENSITIES.items()}


# --------------------------------------------------------------------------
# STEP reading
# --------------------------------------------------------------------------
def read_plain(path):
    """Read with STEPControl_Reader. Returns (shape, info dict)."""
    reader = STEPControl_Reader()
    status = reader.ReadFile(path)
    info = {
        "reader": "STEPControl_Reader",
        "read_status": str(status),
        "read_ok": status == IFSelect_RetDone,
    }
    if status != IFSelect_RetDone:
        raise RuntimeError("ReadFile failed: %s" % status)
    transferred = reader.TransferRoots()
    info["transferred_roots"] = transferred
    info["nb_shapes"] = reader.NbShapes()
    if info["nb_shapes"] < 1:
        raise RuntimeError("no shapes transferred")
    shape = reader.OneShape()
    return shape, info


def read_caf(path):
    """Read with STEPCAFControl_Reader to recover assembly/product structure.

    Returns (shape_tool, doc, info). Raises on failure.
    """
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TDocStd import TDocStd_Document
    from OCP.XCAFDoc import XCAFDoc_DocumentTool, XCAFDoc_ShapeTool
    from OCP.TDF import TDF_LabelSequence
    from OCP.TDataStd import TDataStd_Name
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDataStd import TDataStd_Name
    from OCP.XCAFDoc import XCAFDoc_ColorType

    doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
    app = STEPCAFControl_Reader()
    app.SetNameMode(True)
    app.SetColorMode(True)
    app.SetLayerMode(True)
    ok = app.ReadFile(path)
    info = {
        "reader": "STEPCAFControl_Reader",
        "read_ok": bool(ok),
        "read_status": str(ok),
    }
    if not ok:
        raise RuntimeError("STEPCAF ReadFile failed: %s" % ok)
    transferred = app.Transfer(doc)
    info["transferred_roots"] = transferred
    shape_tool = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    info["ok"] = True
    return shape_tool, doc, info


def label_name(shape_tool, label):
    try:
        from OCP.TDataStd import TDataStd_Name
        from OCP.TCollection import TCollection_ExtendedString
        attr = TDataStd_Name()
        if label.FindAttribute(TDataStd_Name.GetID_s(), attr):
            raw = attr.Get().ToExtString()
            return fix_mojibake(raw)
    except Exception:
        pass
    return None


def fix_mojibake(s):
    """STEP files often carry UTF-8 product names that OCC surfaces as
    latin-1-decoded text.  Recover the real name when possible."""
    if not s:
        return s
    try:
        b = s.encode("latin-1")
    except Exception:
        return s
    try:
        fixed = b.decode("utf-8")
        # only accept if it round-trips to something different & valid
        if fixed != s:
            return fixed
    except Exception:
        pass
    return s


def cheap_center(shape):
    """Cheap geometric fingerprint: centre of the (loose) OCC bbox."""
    try:
        box = Bnd_Box()
        BRepBndLib.Add_s(shape, box, True)
        xmin, ymin, zmin, xmax, ymax, zmax = box.Get()
        return ((xmin + xmax) / 2.0, (ymin + ymax) / 2.0, (zmin + zmax) / 2.0)
    except Exception:
        return None


def map_shapes_to_products(shape_tool):
    """Walk the XCAF assembly tree and associate each solid with its PRODUCT name.

    Returns (records, info) where records is a list of
        {"name": product name, "center": (x,y,z)}
    The center is a cheap bounding-box fingerprint used to match solids coming
    from the separate STEPControl_Reader pass (shape pointers are NOT shared
    between two independent reads of the same file).
    """
    from OCP.TDF import TDF_LabelSequence

    records = []
    visited = set()

    def walk(label, product_name, path, depth=0, place_label=None):
        if depth > 64:
            return
        try:
            if label.IsNull():
                return
        except Exception:
            return

        nm = label_name(shape_tool, label)
        if nm:
            path = path + [nm]

        try:
            is_assembly = shape_tool.IsAssembly_s(label)
        except Exception:
            is_assembly = False

        if is_assembly:
            try:
                comps = TDF_LabelSequence()
                shape_tool.GetComponents_s(label, comps)
                for i in range(1, comps.Length() + 1):
                    comp = comps.Value(i)
                    cname = label_name(shape_tool, comp)
                    ref = comp
                    try:
                        from OCP.TDF import TDF_Label
                        rlab = TDF_Label()
                        if shape_tool.GetReferredShape_s(comp, rlab) \
                                and not rlab.IsNull():
                            ref = rlab
                    except Exception:
                        pass
                    walk(ref, cname or product_name, path, depth + 1,
                         place_label=comp)
            except Exception:
                pass
            return

        # leaf: a shape definition (possibly a compound of solids)
        sh = None
        for cand in (place_label, label):
            if cand is None:
                continue
            try:
                if cand.IsNull():
                    continue
            except Exception:
                continue
            try:
                s = shape_tool.GetShape_s(cand)
                if s is not None and not s.IsNull():
                    sh = s
                    break
            except Exception:
                continue
        if sh is None:
            return
        owner = product_name or nm or "UNNAMED"
        solids = collect_solids(sh)
        if not solids:
            solids = [sh]
        for s in solids:
            try:
                vp = GProp_GProps()
                BRepGProp.VolumeProperties_s(s, vp)
                vol = vp.Mass()
            except Exception:
                vol = None
            records.append({
                "name": owner,
                "path": path,
                "center": cheap_center(s),
                "volume": vol,
            })

    try:
        from OCP.TDF import TDF_LabelSequence
        free = TDF_LabelSequence()
        shape_tool.GetFreeShapes(free)
        for i in range(1, free.Length() + 1):
            walk(free.Value(i), None, [], 0)
    except Exception as e:
        return records, {"error": "free shapes walk failed: %s" % e}
    return records, {"records": len(records)}


# --------------------------------------------------------------------------
# per-file measurement
# --------------------------------------------------------------------------
def measure_file(path):
    t0 = time.time()
    out = {
        "file": os.path.basename(path),
        "path": os.path.abspath(path),
        "file_size_bytes": os.path.getsize(path),
    }
    try:
        # --- assembly structure (best effort) ---
        product_records = []
        caf_info = None
        try:
            shape_tool, doc, caf_info = read_caf(path)
            product_records, winfo = map_shapes_to_products(shape_tool)
            out["assembly_structure"] = {
                "available": True,
                "info": caf_info,
                "walk_info": winfo,
                "distinct_products": sorted(set(r["name"] for r in product_records)),
                "solid_records": len(product_records),
            }
        except Exception as e:
            out["assembly_structure"] = {
                "available": False,
                "error": "%s: %s" % (type(e).__name__, e),
                "info": caf_info,
            }

        # --- plain reader: geometry ---
        shape, info = read_plain(path)
        out["read_status"] = info["read_status"]
        out["read_ok"] = info["read_ok"]
        out["reader_info"] = info

        solids = collect_solids(shape)
        out["total_solid_count"] = len(solids)

        per_solid = []
        total_vol = 0.0
        total_area = 0.0
        com_sum = [0.0, 0.0, 0.0]
        boxes_opt, boxes_bnd, boxes_vtx = [], [], []
        solid_meta = []   # (center, volume) for matching against XCAF records

        for idx, sol in enumerate(solids):
            rec = {"index": idx}
            try:
                vp = GProp_GProps()
                BRepGProp.VolumeProperties_s(sol, vp)
                vol = vp.Mass()
                com = vp.CentreOfMass()
                rec["volume_mm3"] = vol
                rec["centre_of_mass_mm"] = [com.X(), com.Y(), com.Z()]
                total_vol += vol
                com_sum[0] += com.X() * vol
                com_sum[1] += com.Y() * vol
                com_sum[2] += com.Z() * vol
            except Exception as e:
                rec["volume_error"] = "%s: %s" % (type(e).__name__, e)
                vol = 0.0
            solid_meta.append((cheap_center(sol), vol))
            try:
                sp = GProp_GProps()
                BRepGProp.SurfaceProperties_s(sol, sp)
                rec["surface_area_mm2"] = sp.Mass()
                total_area += sp.Mass()
            except Exception as e:
                rec["area_error"] = "%s: %s" % (type(e).__name__, e)
            try:
                rec["face_count"] = count_faces(sol)
            except Exception as e:
                rec["face_count_error"] = "%s: %s" % (type(e).__name__, e)
            bb_opt = bbox_optimal(sol)
            bb_bnd = bbox_bnd(sol)
            bb_vtx = bbox_vertices(sol)
            rec["bbox_optimal_mm"] = bb_opt
            rec["bbox_bndbox_mm"] = bb_bnd
            rec["bbox_vertices_mm"] = bb_vtx
            boxes_opt.append(bb_opt)
            boxes_bnd.append(bb_bnd)
            boxes_vtx.append(bb_vtx)
            per_solid.append(rec)

        # --- match solids to XCAF product names by geometry fingerprint ---
        if product_records:
            used = [False] * len(product_records)
            for rec, (ctr, vol) in zip(per_solid, solid_meta):
                best = None
                best_d = None
                for j, pr in enumerate(product_records):
                    if used[j] or pr.get("center") is None or ctr is None:
                        continue
                    d = abs(pr["center"][0] - ctr[0]) + abs(pr["center"][1] - ctr[1]) \
                        + abs(pr["center"][2] - ctr[2])
                    if pr.get("volume") is not None and vol is not None:
                        vrel = abs(pr["volume"] - vol) / max(abs(vol), 1e-9)
                        d = d + vrel * 10.0
                    if best_d is None or d < best_d:
                        best_d = d
                        best = j
                if best is not None:
                    used[best] = True
                    rec["product"] = product_records[best]["name"]
                    rec["product_path"] = product_records[best]["path"]
                    rec["product_match_distance"] = best_d
                else:
                    rec["product"] = None
            unmatched = sum(1 for u in used if not u)
            out["assembly_structure"]["unmatched_product_records"] = unmatched
        else:
            for rec in per_solid:
                rec["product"] = None

        out["solids"] = per_solid
        out["total_volume_mm3"] = total_vol
        out["total_surface_area_mm2"] = total_area
        out["bounding_box_mm"] = {
            "optimal": union_bbox(boxes_opt),
            "bndbox": union_bbox(boxes_bnd),
            "vertices": union_bbox(boxes_vtx),
        }
        if total_vol > 0:
            out["centre_of_mass_mm"] = [c / total_vol for c in com_sum]
        else:
            out["centre_of_mass_mm"] = None
        out["mass_g"] = masses(total_vol)

        # --- component grouping ---
        groups = {}
        for rec in per_solid:
            name = rec.get("product") or "UNNAMED"
            g = groups.setdefault(name, {
                "component": name,
                "solid_count": 0,
                "total_volume_mm3": 0.0,
                "total_surface_area_mm2": 0.0,
                "bbox_optimal_mm": None,
                "_boxes": [],
            })
            g["solid_count"] += 1
            g["total_volume_mm3"] += rec.get("volume_mm3") or 0.0
            g["total_surface_area_mm2"] += rec.get("surface_area_mm2") or 0.0
            if rec.get("bbox_optimal_mm"):
                g["_boxes"].append(rec["bbox_optimal_mm"])
        glist = []
        for g in groups.values():
            g["bbox_optimal_mm"] = union_bbox(g.pop("_boxes"))
            glist.append(g)
        glist.sort(key=lambda d: d["total_volume_mm3"], reverse=True)
        out["components"] = glist
        out["component_group_count"] = len(glist)
        out["ungrouped_solid_count"] = sum(
            1 for r in per_solid if not r.get("product"))

        out["ok"] = True
    except Exception as e:
        out["ok"] = False
        out["error"] = "%s: %s" % (type(e).__name__, e)
        out["traceback"] = traceback.format_exc()
    out["elapsed_s"] = time.time() - t0
    return out


def main():
    silence_occ()
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    if args:
        paths = [os.path.abspath(a) for a in args]
    else:
        paths = sorted(os.path.join(HERE, f) for f in os.listdir(HERE)
                       if f.lower().endswith(".step"))
    report = {
        "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "script": os.path.abspath(__file__),
        "python": sys.version,
        "units": "mm, mm^2, mm^3",
        "densities_g_per_cm3": DENSITIES,
        "files": [],
    }
    for p in paths:
        print("[measuring] %s" % p, flush=True)
        rec = measure_file(p)
        report["files"].append(rec)
        if rec.get("ok"):
            bb = rec["bounding_box_mm"]["optimal"]
            print("  solids=%d  vol=%.3f mm^3  area=%.3f mm^2  elapsed=%.1fs"
                  % (rec["total_solid_count"], rec["total_volume_mm3"],
                     rec["total_surface_area_mm2"], rec["elapsed_s"]), flush=True)
            print("  bbox(optimal): %s" % fmt_bbox(bb), flush=True)
            print("  bbox(bndbox) : %s" % fmt_bbox(rec["bounding_box_mm"]["bndbox"]), flush=True)
            print("  com: %s" % (rec["centre_of_mass_mm"] and
                                 ["%.4f" % c for c in rec["centre_of_mass_mm"]]), flush=True)
            print("  mass_g: %s" % {k: round(v, 3) for k, v in rec["mass_g"].items()},
                  flush=True)
        else:
            print("  FAILED: %s" % rec.get("error"), flush=True)
        outp = os.path.join(HERE, "ocp_report.json")
        with open(outp, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, ensure_ascii=False)

    outp = os.path.join(HERE, "ocp_report.json")
    with open(outp, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
    print("\nwrote %s" % outp)


if __name__ == "__main__":
    main()
