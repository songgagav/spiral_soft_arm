"""Render STEP solids with VTK (offscreen PNG) and run OCC boolean interference detection.

OCC is still the right tool for the BULK of the work: it is scriptable, it
reproduces exactly, and it can be driven head-less in a way SolidWorks
cannot.

But the earlier note here ("SolidWorks 2026 on this machine cannot import
STEP/IGES/STL at all") was WRONG, and it was tested on 2026-11-21.
SolidWorks 2026 SP0.0 imports STEP and STL correctly. What actually
blocked it were three modals that the old harness never answered:

  * the start-up page 「使用空白模板 / 选择模板」, which is modal and
    aborts a command-line import if it is closed with WM_CLOSE rather
    than by pressing its button;
  * the import-options dialog 「系统选项(S) - 普通」 / 「系统选项(S) -
    装配体」, which must be answered with 确定 -- SolidWorks' own
    progress window (「正在装载模型：<file>」) shows the translator
    running, so without the 确定 the import simply never completes;
  * only ONE SolidWorks instance may run -- a second one cannot write
    the log file and blocks behind a modal.

`_sw_roundtrip.py` drives all of that and exports the imported geometry
back out as STEP; `_sw_crosscheck.py` then re-measures SolidWorks' own
export with OCC, which is a genuine two-kernel check of the same
geometry.
"""
import json
import math
import sys
from pathlib import Path

from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.TopAbs import TopAbs_SOLID, TopAbs_FACE, TopAbs_EDGE, TopAbs_VERTEX
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.BRep import BRep_Tool
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.TopTools import TopTools_ListOfShape
from OCP.gp import gp_Pnt, gp_Dir, gp_Vec
from OCP.TopLoc import TopLoc_Location

import vtk

DEFLECTION = 0.6          # mm chordal tolerance for tessellation
ANG_DEFLECTION = 0.35     # radians
INTERFERENCE_TOL_MM3 = 1.0   # ignore boolean slivers smaller than this


# ---------------------------------------------------------------- geometry
def collect_solids(shape):
    """Return the list of TopoDS_Solid below `shape` (each wrapped in a TopoDS_Shape)."""
    out = []
    exp = TopExp_Explorer(shape, TopAbs_SOLID)
    while exp.More():
        out.append(exp.Current())
        exp.Next()
    return out


def solid_stats(solid):
    """Volume, area, centre of mass, bbox for one solid."""
    vp = GProp_GProps()
    BRepGProp.VolumeProperties_s(solid, vp)
    sp = GProp_GProps()
    BRepGProp.SurfaceProperties_s(solid, sp)
    com = vp.CentreOfMass()

    box = Bnd_Box()
    try:
        BRepBndLib.AddOptimal_s(solid, box, True, False)
    except Exception:
        BRepBndLib.Add_s(solid, box, True)
    box.SetGap(0.0)
    xmin, ymin, zmin, xmax, ymax, zmax = box.Get()

    nfaces = 0
    fe = TopExp_Explorer(solid, TopAbs_FACE)
    while fe.More():
        nfaces += 1
        fe.Next()

    return {
        "volume_mm3": vp.Mass(),
        "area_mm2": sp.Mass(),
        "com_mm": [com.X(), com.Y(), com.Z()],
        "bbox": [xmin, ymin, zmin, xmax, ymax, zmax],
        "n_faces": nfaces,
    }


# ---------------------------------------------------------------- tessellation
def _tri_indices(t):
    """Node indices of a Poly_Triangle across OCP API variants.

    Newer OCP: t.Value(1..3)
    Older OCP: t.GetValue(1..3)
    """
    for acc in ("Value", "GetValue", "Get"):
        if hasattr(t, acc):
            try:
                return (getattr(t, acc)(1), getattr(t, acc)(2), getattr(t, acc)(3))
            except Exception:
                pass
    raise RuntimeError("cannot read triangle node indices")


def _tri_data(tri):
    """Return (nodes, ntri) for a Poly_Triangulation, handling both OCP API styles.

    Older style: tri.Nodes() -> TColgp_Array1OfPnt ; tri.UVNodes() -> TColgp_Array1OfUV
    Newer style: tri.NbNodes(); tri.Node(i) (1-based) ; tri.NbTriangles(); tri.Triangle(i)
    """
    nodes = None
    uvs = None
    if hasattr(tri, "Nodes"):
        try:
            nodes = tri.Nodes()
            uvs = tri.UVNodes()
        except Exception:
            nodes = None
    if nodes is None:
        nb = tri.NbNodes()
        ntri = tri.NbTriangles()
        pts = []
        uvl = []
        for i in range(1, nb + 1):
            p = tri.Node(i)
            pts.append((p.X(), p.Y(), p.Z()))
            try:
                uv = tri.UVNode(i)
                uvl.append((uv.X(), uv.Y()))
            except Exception:
                uvl.append((0.0, 0.0))
        tris = []
        for i in range(1, ntri + 1):
            t = tri.Triangle(i)
            tris.append(_tri_indices(t))
        return pts, uvl, tris
    # old style
    ntri = tri.NbTriangles()
    pts = []
    uvl = []
    for i in range(1, nodes.Length() + 1):
        p = nodes.Value(i)
        pts.append((p.X(), p.Y(), p.Z()))
        try:
            u = uvs.Value(i)
            uvl.append((u.X(), u.Y()))
        except Exception:
            uvl.append((0.0, 0.0))
    tris = []
    for i in range(1, ntri + 1):
        t = tri.Triangle(i)
        tris.append(_tri_indices(t))
    return pts, uvl, tris


def tessellate(solid):
    """Return (points, triangles, normals) lists for one solid."""
    BRepMesh_IncrementalMesh(solid, DEFLECTION, False, ANG_DEFLECTION, True)
    pts, tris, nrms = [], [], []
    fe = TopExp_Explorer(solid, TopAbs_FACE)
    while fe.More():
        face = TopoDS.Face_s(fe.Current())
        loc = TopLoc_Location()
        try:
            tri = BRep_Tool.Triangulation_s(face, loc, 0)
        except Exception:
            tri = None
        if tri is None:
            fe.Next()
            continue
        trsf = None
        try:
            if not loc.IsIdentity():
                trsf = loc.Transformation()
        except Exception:
            trsf = None

        try:
            fp, fuv, ftri = _tri_data(tri)
        except Exception:
            fe.Next()
            continue

        offset = len(pts)
        # per-vertex normals via the surface normal at the UV of each node
        props = None
        try:
            from OCP.BRepGProp import BRepGProp_Face
            props = BRepGProp_Face(face)
        except Exception:
            props = None

        for i, (x, y, z) in enumerate(fp):
            gp = gp_Pnt(x, y, z)
            if trsf is not None:
                gp = gp.Transformed(trsf)
            pts.append((gp.X(), gp.Y(), gp.Z()))
            nx = ny = nz = 0.0
            if props is not None:
                try:
                    from OCP.BRepLProp import BRepLProp_SLProps
                    u, v = fuv[i]
                    sl = BRepLProp_SLProps(props, u, v, 2, 1e-6)
                    if sl.IsNormalDefined():
                        d = sl.Normal()
                        nx, ny, nz = d.X(), d.Y(), d.Z()
                except Exception:
                    pass
            nrms.append((nx, ny, nz))
        for (a, b, c) in ftri:
            tris.append((offset + a - 1, offset + b - 1, offset + c - 1))
        fe.Next()
    return pts, tris, nrms


# ---------------------------------------------------------------- rendering
def build_vtk(solids, colors):
    """Build one vtkPolyData per solid plus its colour, so each solid can be its own
    actor (reliable colouring + VTK-computed normals)."""
    parts = []
    for idx, s in enumerate(solids):
        p, t, _n = tessellate(s)
        if not t:
            continue
        poly = vtk.vtkPolyData()
        vp = vtk.vtkPoints()
        for x, y, z in p:
            vp.InsertNextPoint(x, y, z)
        poly.SetPoints(vp)
        ca = vtk.vtkCellArray()
        for a, b, c in t:
            ca.InsertNextCell(3, (a, b, c))
        poly.SetPolys(ca)

        nrm = vtk.vtkPolyDataNormals()
        nrm.SetInputData(poly)
        nrm.SetFeatureAngle(60.0)
        nrm.ComputePointNormalsOn()
        nrm.ComputeCellNormalsOff()
        nrm.SplittingOff()
        nrm.Update()
        sm = vtk.vtkPolyData()
        sm.DeepCopy(nrm.GetOutput())
        parts.append((sm, colors[idx % len(colors)]))
    return parts


def render(parts, png_path, camera_dir=(-1.0, -1.0, -0.55), focal=(0, 0, 0),
           zoom=1.0, width=1800, height=1400, bg=(1, 1, 1)):
    ren = vtk.vtkRenderer()
    ren.SetBackground(*bg)
    ren.SetUseDepthPeeling(1)
    ren.SetMaximumNumberOfPeels(100)
    ren.SetOcclusionRatio(0.1)

    for poly, rgb in parts:
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputData(poly)
        mapper.ScalarVisibilityOff()
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        actor.GetProperty().SetColor(*rgb)
        actor.GetProperty().SetInterpolationToPhong()
        actor.GetProperty().SetSpecular(0.25)
        actor.GetProperty().SetSpecularPower(20.0)
        ren.AddActor(actor)

    rw = vtk.vtkRenderWindow()
    rw.SetOffScreenRendering(1)
    rw.AddRenderer(ren)
    rw.SetSize(width, height)
    rw.SetMultiSamples(8)

    cam = ren.GetActiveCamera()
    cam.SetFocalPoint(*focal)
    cam.SetPosition(focal[0] + camera_dir[0] * 1000,
                    focal[1] + camera_dir[1] * 1000,
                    focal[2] + camera_dir[2] * 1000)
    cam.SetViewUp(0, 0, 1)
    ren.ResetCamera()
    cam.Zoom(zoom)

    ren.ResetCameraClippingRange()
    rw.Render()
    w2i = vtk.vtkWindowToImageFilter()
    w2i.SetInput(rw)
    w2i.SetScale(1)
    w2i.Update()
    writer = vtk.vtkPNGWriter()
    writer.SetFileName(str(png_path))
    writer.SetInputConnection(w2i.GetOutputPort())
    writer.Write()
    return png_path


# ---------------------------------------------------------------- interference
def bbox_overlap(a, b, tol=1e-6):
    return not (a[3] < b[0] - tol or b[3] < a[0] - tol or
                a[4] < b[1] - tol or b[4] < a[1] - tol or
                a[5] < b[2] - tol or b[5] < a[2] - tol)


def common_volume(s1, s2):
    """Volume of the boolean intersection of two solids, mm^3. 0.0 if they do not meet.

    Returns None only if the boolean operation itself fails (which is reported,
    never silently treated as 'no interference').
    """
    try:
        # NOTE: BRepAlgoAPI_Common(shape1, shape2) is the form that works in this
        # OCP build; the SetArguments()/SetTools() form fails with DISP_E_TYPEMISMATCH
        # style errors because python lists are not TopTools_ListOfShape.
        op = BRepAlgoAPI_Common(s1, s2)
        try:
            op.SetFuzzyValue(1e-7)
        except Exception:
            pass
        op.Build()
        if not op.IsDone():
            return None
        res = op.Shape()
        if res is None or res.IsNull():
            return 0.0
        vp = GProp_GProps()
        BRepGProp.VolumeProperties_s(res, vp)
        return vp.Mass()
    except Exception:
        return None


def main():
    args = sys.argv[1:]
    if len(args) < 2:
        print("usage: step_report.py <outdir> <file.step> [...]")
        return 1
    outdir = Path(args[0])
    outdir.mkdir(parents=True, exist_ok=True)

    palette = [
        (0.20, 0.45, 0.75), (0.85, 0.40, 0.20), (0.30, 0.65, 0.35),
        (0.75, 0.30, 0.55), (0.90, 0.70, 0.20), (0.45, 0.40, 0.70),
        (0.25, 0.65, 0.70), (0.65, 0.55, 0.40), (0.55, 0.55, 0.55),
    ]

    report = {}
    for fpath in args[1:]:
        fp = Path(fpath)
        print(f"[{fp.name}] reading ...", flush=True)
        r = STEPControl_Reader()
        st = r.ReadFile(str(fp))
        if st != IFSelect_RetDone:
            print(f"[{fp.name}] READ FAILED {st}")
            report[fp.name] = {"error": f"ReadFile status {st}"}
            continue
        r.TransferRoots()
        shape = r.OneShape()
        solids = collect_solids(shape)
        print(f"[{fp.name}] {len(solids)} solids", flush=True)

        stats = [solid_stats(s) for s in solids]
        tot_v = sum(s["volume_mm3"] for s in stats)
        tot_a = sum(s["area_mm2"] for s in stats)
        # volume-weighted centre of mass
        if tot_v > 0:
            cx = sum(s["com_mm"][0] * s["volume_mm3"] for s in stats) / tot_v
            cy = sum(s["com_mm"][1] * s["volume_mm3"] for s in stats) / tot_v
            cz = sum(s["com_mm"][2] * s["volume_mm3"] for s in stats) / tot_v
        else:
            cx = cy = cz = float("nan")
        bb = [min(s["bbox"][0] for s in stats), min(s["bbox"][1] for s in stats),
              min(s["bbox"][2] for s in stats), max(s["bbox"][3] for s in stats),
              max(s["bbox"][4] for s in stats), max(s["bbox"][5] for s in stats)]

        masses = {d: tot_v * rho / 1000.0 for d, rho in
                  {"PLA_1.24": 1.24, "PETG_1.27": 1.27, "TPU_1.20": 1.20, "PA12_1.01": 1.01}.items()}

        # ---- interference ----
        print(f"[{fp.name}] interference: bbox-filtered pairs ...", flush=True)
        pairs = []
        n_pairs = 0
        n_bool_fail = 0
        for i in range(len(solids)):
            for j in range(i + 1, len(solids)):
                if not bbox_overlap(stats[i]["bbox"], stats[j]["bbox"], tol=0.5):
                    continue
                n_pairs += 1
                v = common_volume(solids[i], solids[j])
                if v is None:
                    n_bool_fail += 1
                    continue
                if v > INTERFERENCE_TOL_MM3:
                    pairs.append({"i": i, "j": j, "common_volume_mm3": v,
                                  "vol_i": stats[i]["volume_mm3"],
                                  "vol_j": stats[j]["volume_mm3"]})
        pairs.sort(key=lambda d: -d["common_volume_mm3"])

        # ---- render ----
        png = outdir / (fp.stem + "_render.png")
        try:
            parts = build_vtk(solids, palette)
            ntri = sum(p.GetNumberOfPolys() for p, _c in parts)
            # overall view
            render(parts, png,
                   camera_dir=(-1.0, -1.0, -0.5),
                   focal=((bb[0] + bb[3]) / 2, (bb[1] + bb[4]) / 2, (bb[2] + bb[5]) / 2),
                   zoom=1.0)
            # close-up on the drive/base end (lower-Z end of the arm = root)
            root_z = bb[2]
            close = outdir / (fp.stem + "_root_closeup.png")
            render(parts, close,
                   camera_dir=(-1.0, -1.0, -0.35),
                   focal=((bb[0] + bb[3]) / 2, (bb[1] + bb[4]) / 2, root_z + 0.12 * (bb[5] - bb[2])),
                   zoom=2.6)
            render_info = {"png": str(png), "root_closeup": str(close), "triangles": ntri}
        except Exception as e:
            render_info = {"error": f"{type(e).__name__}: {e}"}
            print(f"[{fp.name}] render FAILED: {e}")

        report[fp.name] = {
            "file": str(fp),
            "n_solids": len(solids),
            "total_volume_mm3": tot_v,
            "total_area_mm2": tot_a,
            "com_mm": [cx, cy, cz],
            "bbox_mm": bb,
            "bbox_extent_mm": [bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]],
            "mass_g_by_density": masses,
            "interference_pairs_overlapping_bbox": n_pairs,
            "interference_boolean_failures": n_bool_fail,
            "interferences": pairs,
            "interference_tolerance_mm3": INTERFERENCE_TOL_MM3,
            "render": render_info,
            "per_solid": stats,
        }
        print(f"[{fp.name}] volume={tot_v:.1f} mm^3  bbox={[round(v,2) for v in bb]}  "
              f"interferences={len(pairs)} bool_fail={n_bool_fail}", flush=True)

    out = outdir / "occ_report.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print("wrote", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
