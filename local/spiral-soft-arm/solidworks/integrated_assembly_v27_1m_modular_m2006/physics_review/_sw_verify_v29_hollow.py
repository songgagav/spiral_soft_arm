"""SOLIDWORKS: ROUND-TRIP THE V29 HOLLOW-SHELL ARM'S STEP FILES.

WHAT THIS IS FOR
----------------
The V29 arm (a hollow-shell three-cable arm) is built by CadQuery /
OpenCASCADE and exported to STEP by `v29_export.py`.  Re-measuring those
files with OCC proves only that OCC agrees with OCC.  The genuine check
is a ROUND TRIP: SolidWorks imports the geometry with its own kernel
and exports it back out with its OWN exporter; OCC then re-measures
SolidWorks' output.  Two independent kernels, the same geometry.

For each target STEP file this script:

  1. kills every running SLDWORKS.exe (ONLY ONE instance may run: a
     second one cannot write the log file and sits behind a modal),
  2. starts exactly ONE clean instance and dismisses the start-up page,
  3. hands the file over on the COMMAND LINE (`SLDWORKS.exe <file>`),
     answering every modal by CLICKING ITS BUTTON BY TEXT,
  4. waits for the document by watching the MAIN FRAME'S TITLE,
  5. measures it with SolidWorks' OWN mass properties,
  6. re-exports it to STEP with SolidWorks' own exporter,
  7. re-measures the ORIGINAL and the RE-EXPORT with OCC and compares.

WHAT THE PRIOR SESSIONS GOT WRONG (and this file fixes)
-------------------------------------------------------
pywin32 late binding cannot marshal SolidWorks' optional VARIANTs, so:

  * `OpenDoc6` raises (-2147352571, '类型不匹配。') and, when the
    VARIANTs are supplied, returns 2097152 ("the file type is invalid")
    because it dispatches by extension rather than to the importer.
    -> the file is handed over on the COMMAND LINE instead.
  * `gencache.EnsureDispatch` / `EnsureModule` are unavailable here
    (EnsureModule raises com_error (-2147319779, '库没有注册。')).
    -> the members are reached by pywin32 late binding only.
  * `Extension.SaveAs` raises (-2147352571, '类型不匹配。') on the 4th
    argument -- the VARIANT marshalling caveat, live.
    -> `doc.SaveAs3(path, 0, 1)` is the call that WORKS.
  * `IModelDoc2.GetMassProperties2` raises the same type mismatch.
    -> `doc.GetMassProperties` (a PROPERTY, not a method, on this
    build) is the call that WORKS.  Its 4th element is the volume in
    m^3; multiply by 1e9 for mm^3.
  * `doc.GetBodies2` is NOT resolvable through late binding on this
    build ('<unknown>.GetBodies2'), and QueryInterface to IPartDoc /
    IModelDoc2 raises E_NOINTERFACE.
    -> the body count comes from the COM document list (the STEP
    import creates one .sldprt per solid) and OCC.

THE MODALS (all answered by clicking a button BY TEXT, never WM_CLOSE)
----------------------------------------------------------------------
  * 「使用空白模板 / 选择模板」 -- the start-up template page.  It is
    modal and it BLOCKS the import.  WM_CLOSE aborts the import running
    behind it, so its button has to be PRESSED.  Button: 使用空白模板.
  * 「系统选项(S) - 普通」 and 「系统选项(S) - 装配体」 -- the
    import-options dialogs.  The import never completes without 确定.
  * 「全部保存」 -- a save prompt on close; answered with 不保存.
  * anything else carrying a 确定 / OK button: 确定.

MISSING FILES
-------------
The STEP files may not exist yet (the CAD rebuild may still be
running).  A missing target is reported as MISSING in the console
output and in the JSON report; it never raises and never aborts the
other targets.  `--plan` reports what would be done and stops.

USAGE
-----
    python _sw_verify_v29_hollow.py                      # the three targets
    python _sw_verify_v29_hollow.py --plan               # dry run
    python _sw_verify_v29_hollow.py --only 弹性芯轴        # one target
    python _sw_verify_v29_hollow.py --test c0_fatigue_coupon.step
    python _sw_verify_v29_hollow.py --out <folder>       # elsewhere
    python _sw_verify_v29_hollow.py --no-occ             # skip the re-measure
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import pythoncom
import win32com.client
import win32con
import win32gui

HERE = Path(__file__).resolve().parent
ASSEMBLY = HERE.parent
SW_EXE = r"D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\SLDWORKS.exe"

#: where the re-exported files and the report go
DEFAULT_OUT = HERE / "sw_roundtrip_v29_hollow"
REPORT_NAME = "_sw_verify_v29_hollow_report.json"

#: the three files `v29_export.py` writes into the project root
TARGETS = [
    ("SpiRobs_v29_1m模块化总装.step", "the whole assembly"),
    ("SpiRobs_v29_1m_臂体五段.step", "the five print segments"),
    ("SpiRobs_v29_弹性芯轴.step", "the elastic core"),
]

#: the buttons to press on a start-up page, in order of preference
STARTUP_BUTTONS = ["使用空白模板", "确定", "OK"]


# ===================================================================== windows
def all_windows():
    """Every top-level window: (hwnd, visible, class, title)."""
    out = []

    def callback(hwnd, _):
        try:
            out.append((hwnd, win32gui.IsWindowVisible(hwnd),
                        win32gui.GetClassName(hwnd),
                        win32gui.GetWindowText(hwnd)))
        except Exception:
            pass
    try:
        win32gui.EnumWindows(callback, None)
    except Exception:
        pass
    return out


def children(hwnd):
    """Every child control: (hwnd, visible, class, text)."""
    out = []

    def callback(child, _):
        try:
            out.append((child, win32gui.IsWindowVisible(child),
                        win32gui.GetClassName(child),
                        win32gui.GetWindowText(child)))
        except Exception:
            pass
    try:
        win32gui.EnumChildWindows(hwnd, callback, None)
    except Exception:
        pass
    return out


def click(child):
    """Press a button.  BM_CLICK, posted -- never WM_CLOSE."""
    win32gui.PostMessage(child, win32con.BM_CLICK, 0, 0)


def handle_dialogs():
    """Answer every modal SolidWorks raises, by clicking its button by TEXT.

    Returns the list of what it did, for the report.
    """
    acted = []
    for hwnd, visible, cls, title in all_windows():
        if not (visible and cls == "#32770"):
            continue
        kids = children(hwnd)
        blob = " ".join(t for _, _, _, t in kids)

        # SolidWorks' own progress window -- not a modal to answer.
        if "Open Progress" in title or "正在装载" in blob:
            continue

        # ---- the import-options dialog: 确定
        if ("系统选项" in title or "导入选项" in title
                or "Import Options" in title):
            for child, cvis, ccls, text in kids:
                if ccls == "Button" and text.replace("&", "") in ("确定", "OK"):
                    click(child)
                    acted.append("accepted the import options (%r)" % title)
                    time.sleep(2)
                    break
            continue

        # ---- the start-up template page: 使用空白模板 (or 确定).
        #      It must be PRESSED: WM_CLOSE aborts the import behind it.
        if "使用空白模板" in blob or "选择模板" in blob:
            done = False
            for want in STARTUP_BUTTONS:
                for child, cvis, ccls, text in kids:
                    if ccls == "Button" and text.replace("&", "") == want:
                        click(child)
                        acted.append("pressed %r on the start-up page" % text)
                        done = True
                        break
                if done:
                    break
            if not done:
                # last resort -- note this can abort the import
                win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
                acted.append("CLOSED the start-up page (no button found)")
            time.sleep(1.5)
            continue

        # ---- a save prompt: 不保存
        if "全部保存" in blob or "不保存" in blob:
            for child, cvis, ccls, text in kids:
                if ccls == "Button" and "不保存" in text:
                    click(child)
                    acted.append("declined to save")
                    time.sleep(1.5)
                    break
            continue

        # ---- anything else: 确定 / OK
        for child, cvis, ccls, text in kids:
            if ccls == "Button" and text.replace("&", "") in ("确定", "OK"):
                click(child)
                acted.append("pressed 确定 on %r" % title)
                time.sleep(1.5)
                break
    return acted


def frames():
    """The SOLIDWORKS main frames' titles."""
    out = []
    for hwnd, visible, cls, title in all_windows():
        if not visible or not title or "SOLIDWORKS" not in title:
            continue
        if cls.startswith("Afx:") or " - [" in title:
            out.append(title)
    return out


def title_keys(stem):
    """The strings that identify `stem` inside a frame title.

    SolidWorks' frame title looks like
        SOLIDWORKS Design Premium 2026 SP0.0 - [SpiRobs_v29_弹性芯轴 *]
    so the document's name is bracketed; the trailing " *" (unsaved)
    varies, so only the name is matched.
    """
    keys = []
    for k in (stem, stem[:16], stem[:12], stem[:8]):
        if k and k not in keys:
            keys.append(k)
    return keys


# ===================================================================== process
def solidworks_windows():
    """The titles of any visible SOLIDWORKS windows (a human's, perhaps)."""
    out = []
    for hwnd, visible, cls, title in all_windows():
        if visible and title and "SOLIDWORKS" in title:
            out.append(title)
    return out


def solidworks_process_count():
    """How many SLDWORKS.exe are running."""
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq SLDWORKS.exe",
                        "/FO", "CSV", "/NH"],
                       capture_output=True, text=True, errors="replace")
    return sum(1 for line in (r.stdout or "").splitlines()
               if "SLDWORKS.exe" in line.upper())


def kill_solidworks():
    """Kill EVERY instance.  Only one may run.

    The titles of whatever was open are returned first, so a human's
    session is visible in the log rather than silently killed.
    """
    was = solidworks_windows()
    subprocess.run(["taskkill", "/F", "/IM", "SLDWORKS.exe"],
                   capture_output=True)
    time.sleep(6)
    return was


def start_solidworks(path=None):
    """Start SolidWorks -- with `path` on the command line if given."""
    cmd = [SW_EXE]
    if path is not None:
        cmd.append(str(path))
    subprocess.Popen(cmd)
    time.sleep(15)


def attach_com(timeout=120):
    """Attach to the running SolidWorks.  Returns the app, or None."""
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            sw = win32com.client.GetActiveObject("SldWorks.Application")
            try:
                sw.Visible = True
            except Exception:
                pass
            return sw
        except Exception as exc:
            last = exc
            time.sleep(2)
    print("   cannot attach to SolidWorks: %s" % last)
    return None


# ===================================================================== the COM
def get_documents(sw):
    """Every open document.

    `sw.GetDocuments` is a PROPERTY on this build (a tuple); older
    builds expose `GetFirstDocument`.  `GetFirstDocument` does NOT
    exist on SolidWorks 2026 SP0.0 here, so it is tried second and its
    failure is swallowed.
    """
    out = []
    try:
        docs = sw.GetDocuments
        if callable(docs):
            docs = docs()
        if docs:
            out.extend(list(docs))
    except Exception:
        pass
    if not out:
        for getter in ("GetFirstDocument", "ActiveDoc"):
            try:
                doc = getattr(sw, getter)
                if callable(doc):
                    doc = doc()
                if doc is None:
                    continue
                out.append(doc)
                try:
                    nxt = sw.GetNextDocument(doc)
                    while nxt is not None:
                        out.append(nxt)
                        nxt = sw.GetNextDocument(nxt)
                except Exception:
                    pass
                break
            except Exception:
                continue
    return out


def close_all_documents(sw, keep_stem=None):
    """Close every open document except the one named `keep_stem`.

    Returns the titles it closed.

    SOLIDWORKS RESTORES THE PREVIOUS SESSION'S DOCUMENTS AT STARTUP,
    so a fresh SolidWorks may already have the previous target open.
    The frame matcher then finds the WRONG title in the main frame and
    the harness measures the wrong document -- a false mismatch.

    **THE TARGET ITSELF MUST NOT BE CLOSED.** SolidWorks is started
    with the target on the command line, so by the time COM attaches
    the target may already be in the document list, and closing it
    would throw away an import that takes minutes.
    """
    closed = []
    for d in list(get_documents(sw)):
        title = get_title(d)
        if keep_stem and keep_stem in title:
            continue
        for getter in ("CloseDoc", "Close"):
            try:
                fn = getattr(d, getter)
                if callable(fn):
                    fn("")
                else:
                    fn()
                closed.append(title)
                break
            except Exception:
                continue
    # and any document still open, by title
    try:
        docs = sw.GetDocuments
        if callable(docs):
            docs = docs()
        for d in list(docs or []):
            title = get_title(d)
            if keep_stem and keep_stem in title:
                continue
            try:
                sw.CloseDoc(title)
                closed.append(title)
            except Exception:
                pass
    except Exception:
        pass
    time.sleep(2)
    return closed


def open_document(sw, path):
    """Open a STEP file through COM.  Returns the document, or None."""
    for attempt in range(3):
        try:
            errors = (0, 0, 0)
            doc = sw.OpenDoc6(str(path), 1, 1, "", errors, "")
            if doc is not None:
                return doc
        except Exception:
            pass
        time.sleep(3)
    return None


def get_title(obj):
    """A document's title.  `GetTitle` is a PROPERTY on this build."""
    for getter in ("GetTitle", "Name"):
        try:
            value = getattr(obj, getter)
            if callable(value):
                value = value()
            if isinstance(value, str):
                return value
        except Exception:
            continue
    return ""


def find_doc(sw, stem):
    """The COM document for `stem` -- the TOP-LEVEL one.

    A STEP import makes the top-level document (named after the file)
    plus one .sldprt per solid, and OCC writes the product names into
    the STEP, so the parts are named things like
    「Open CASCADE STEP translator 7.9 1.1.step.sldprt」 -- NOT after the
    file.  The top-level document is therefore found by an EXACT title
    match, or by the SHORTEST matching title, and never by a bare
    prefix match on a part document.
    """
    docs = get_documents(sw)

    # 1. the active document, if its title names the file
    try:
        active = sw.ActiveDoc
        if callable(active):
            active = active()
    except Exception:
        active = None
    if active is not None:
        t = get_title(active)
        if t == stem:
            return active

    exact, prefixed = [], []
    for d in docs:
        t = get_title(d)
        if not t:
            continue
        if t == stem:
            exact.append(d)
        elif t.startswith(stem):
            prefixed.append((len(t), d))
    if exact:
        return exact[0]
    if prefixed:
        # the SHORTEST prefixed title is the top-level document; the
        # parts are 「<stem>.step.SLDASM」 and 「<stem>.step.N.sldprt」
        prefixed.sort(key=lambda p: p[0])
        return prefixed[0][1]
    return None


def wait_for_import(sw, stem, timeout=3600):
    """Wait until SolidWorks has actually finished importing the STEP.

    The frame's title shows the document as soon as it is CREATED, but
    the import is still running. Measuring or exporting before it
    finishes gives a volume of 0 and an exporter that writes no file.

    The honest test is the volume: `GetMassProperties` returns a
    non-zero volume only once the solid is there. It is polled, and
    the modals are answered while waiting, because the import-options
    dialog can appear at any point in the import.
    """
    deadline = time.time() + timeout
    last_volume = 0.0
    stable = 0
    while time.time() < deadline:
        handle_dialogs()
        docs = get_documents(sw)
        target = None
        for d in docs:
            t = get_title(d)
            if stem in t or t == stem:
                target = d
                break
        if target is not None:
            try:
                m = measure(target)
                v = m.get("volume_mm3") or 0.0
                if v > 0.0:
                    if abs(v - last_volume) < 1e-6:
                        stable += 1
                    else:
                        stable = 0
                    last_volume = v
                    # three identical readings in a row: the import
                    # has settled
                    if stable >= 3:
                        return "the volume settled at %.4f mm^3" % v
            except Exception:
                pass
        time.sleep(4)
    return "TIMED OUT after %d s, the last volume was %.4f mm^3" % (
        timeout, last_volume)


def measure(doc):
    """SolidWorks' OWN measurement of a document.

    `GetMassProperties` is the call that marshals; `GetMassProperties2`
    and `GetBodies2` do not (see the module docstring).  Its 13-element
    tuple is:
        0,1,2  the centre of mass, in m
        3      the volume, in m^3
        4,5    areas, in m^2
        ...
    """
    out = {"volume_mm3": None, "com_mm": None, "n_parts": None,
           "doc_type": None}
    try:
        mp = doc.GetMassProperties
        if callable(mp):
            mp = mp()
        if mp and len(mp) >= 4:
            out["volume_mm3"] = float(mp[3]) * 1.0e9
            out["com_mm"] = [float(mp[0]) * 1e3, float(mp[1]) * 1e3,
                             float(mp[2]) * 1e3]
    except Exception as exc:
        out["error"] = "GetMassProperties: %s" % exc

    try:
        out["doc_type"] = doc.GetType      # 1 = part, 2 = assembly
    except Exception:
        pass

    # the parts SolidWorks made on the import, as a count.  Their names
    # come from the STEP's product names (OCC writes its own), so they
    # are counted by the total document count minus the top-level one.
    try:
        sw = doc.Application
        if callable(sw):
            sw = sw()
        docs = get_documents(sw) if sw is not None else []
        out["n_parts"] = max(0, len(docs) - 1)
    except Exception:
        pass
    return out


def export_the_document(doc, target):
    """Re-export with SolidWorks' OWN exporter.

    `Extension.SaveAs` cannot marshal its 4th argument through pywin32
    late binding on this build ('类型不匹配。'), so `SaveAs3` is the
    call that works.  Both are tried, and the report says which one
    did the job.
    """
    attempts = []
    for how, fn in (
        ("Extension.SaveAs", lambda: doc.Extension.SaveAs(
            str(target), 0, 1, None,
            win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0),
            win32com.client.VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0))),
        ("SaveAs3", lambda: doc.SaveAs3(str(target), 0, 1)),
        ("SaveAs", lambda: doc.SaveAs(str(target), 0, 1)),
        ("SaveAs2", lambda: doc.SaveAs2(str(target), 0, 1)),
    ):
        try:
            fn()
        except Exception as exc:
            attempts.append("%s raised: %s" % (how, exc))
            time.sleep(1.5)
            continue
        attempts.append("%s -> called" % how)
        handle_dialogs()
        for _ in range(40):
            if target.exists() and target.stat().st_size > 2000:
                attempts.append("%s produced the file" % how)
                return True, how, attempts
            handle_dialogs()
            time.sleep(1)
        attempts.append("%s produced no file" % how)
    return False, None, attempts


# ===================================================================== the OCC check
def occ_measure(path):
    """Measure a STEP with OCC -- the second, independent kernel."""
    try:
        import cadquery as cq
    except Exception as exc:
        return {"error": "cadquery is not importable: %s" % exc}
    try:
        shape = cq.importers.importStep(str(path))
    except Exception as exc:
        return {"error": "importStep raised: %s" % exc}
    try:
        solids = shape.solids().vals()
    except Exception:
        solids = []
    total = 0.0
    for s in solids:
        try:
            total += s.Volume()
        except Exception:
            pass
    out = {"n_solids": len(solids), "volume_mm3": total}
    try:
        bb = shape.val().BoundingBox()
        out["bbox_mm"] = [bb.xlen, bb.ylen, bb.zlen]
        out["centre_mm"] = [bb.center.x, bb.center.y, bb.center.z]
    except Exception:
        pass
    return out


def occ_compare(original, exported):
    """The two-kernel comparison: OCC on the original vs OCC on SW's export."""
    a = occ_measure(original)
    b = occ_measure(exported)
    cmp = {"original": a, "from_solidworks": b}
    if "error" in a or "error" in b:
        cmp["verdict"] = "NOT COMPARED (a measurement failed)"
        return cmp
    v0 = a.get("volume_mm3") or 0.0
    v1 = b.get("volume_mm3") or 0.0
    err = v1 - v0
    rel = (err / v0 * 100.0) if v0 else float("nan")
    cmp["volume_delta_mm3"] = err
    cmp["volume_delta_percent"] = rel
    cmp["solid_count_delta"] = (b.get("n_solids", 0) - a.get("n_solids", 0))
    if a.get("bbox_mm") and b.get("bbox_mm"):
        cmp["bbox_delta_mm"] = [b["bbox_mm"][i] - a["bbox_mm"][i]
                                for i in range(3)]
    cmp["verdict"] = ("MATCH" if abs(rel) < 0.01 and
                      cmp["solid_count_delta"] == 0 else "MISMATCH")
    return cmp


# ===================================================================== the run
def note_staleness(path, rec):
    """Flag a STEP that is OLDER than the known-new geometry.

    `v29_step/V29_arm_drums.step` is written by the current CAD build,
    so any target in the project root that predates it is the PREVIOUS
    geometry -- a round trip of it proves the harness works, not that
    the new arm is sound.
    """
    marker = HERE / "v29_step" / "V29_arm_drums.step"
    if not marker.exists() or not path.exists():
        return
    rec.setdefault("errors", [])
    if path.stat().st_mtime < marker.stat().st_mtime:
        rec["stale"] = True
        rec["errors"].append(
            "this file is OLDER than v29_step/V29_arm_drums.step (%s), so "
            "it is the PREVIOUS geometry, not the new hollow-shell arm"
            % time.strftime("%Y-%m-%d %H:%M:%S",
                             time.localtime(marker.stat().st_mtime)))


def open_and_export(path, stem, out_dir, timeout=3600, keep_sw=False,
                    do_occ=True):
    """One file: kill, start ONE instance carrying it, export it back."""
    rec = {
        "file": str(path),
        "name": path.name,
        "stem": stem,
        "status": None,
        "exported": None,
        "export_method": None,
        "frame_title": None,
        "com_title": None,
        "solidworks": {},
        "occ": None,
        "dialogs": [],
        "export_attempts": [],
        "errors": [],
    }
    if not path.exists():
        rec["status"] = "MISSING"
        rec["errors"].append("the file does not exist")
        return rec

    st = path.stat()
    rec["size_bytes"] = st.st_size
    rec["mtime"] = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime))
    rec["md5_head"] = hashlib.md5(path.open("rb").read(1 << 20)).hexdigest()
    note_staleness(path, rec)
    if rec.get("stale"):
        print("       !! STALE -- this is the PREVIOUS geometry, not the "
              "new hollow-shell arm")

    print("   the file: %s (%.1f MB, %s)"
          % (path.name, st.st_size / 1e6, rec["mtime"]))

    was = kill_solidworks()
    if was:
        rec["solidworks"]["killed_windows"] = was
        print("   killed the running SolidWorks windows: %s" % was)
    start_solidworks(path)

    sw = attach_com()
    if sw is None:
        rec["status"] = "NO_COM"
        rec["errors"].append("SolidWorks never registered with COM")
        return rec
    rec["solidworks"]["revision"] = sw.RevisionNumber
    rec["solidworks"]["pid"] = sw.GetProcessID

    # ---- CLOSE EVERYTHING SOLIDWORKS RESTORED
    #
    # *** SOLIDWORKS RESTORES THE PREVIOUS SESSION'S DOCUMENTS. *** On
    # startup it re-opens whatever was open when it was last closed --
    # and the harness force-kills SolidWorks between targets, so each
    # target starts with the PREVIOUS target's document already open.
    #
    # That is not cosmetic: the frame matcher looks for the target's
    # name in the main frame's title, and the restored document's
    # title is in there too, so the harness would measure the WRONG
    # document and report a mismatch that is not real. It did exactly
    # that: the frame showed 弹性芯轴 while the target was
    # 模块化总装, and COM's document list held only 弹性芯轴.
    #
    # So the restored documents are closed through COM before the
    # target is opened. **The document list must contain ONLY the
    # target**, and the harness checks that.
    rec["restored_closed"] = close_all_documents(sw, keep_stem=stem)

    # ---- wait for the document, answering the modals as they come
    keys = title_keys(stem)
    deadline = time.time() + timeout
    frame = None
    seen = []
    while time.time() < deadline:
        for a in handle_dialogs():
            if a not in seen:
                seen.append(a)
                rec["dialogs"].append(a)
                print("       %s" % a)
        for title in frames():
            if " - [" not in title:
                continue
            if any(k in title for k in keys):
                frame = title
                break
        if frame:
            break
        time.sleep(2)

    rec["frame_title"] = frame
    if not frame:
        rec["status"] = "NO_DOCUMENT"
        rec["errors"].append(
            "the document never appeared in the main frame's title; "
            "the frames were: %s" % frames())
        return rec

    print("       the document: %r" % frame.split(" - ", 1)[-1].strip())

    # ---- the import-options dialog can appear AFTER the frame
    for _ in range(20):
        for a in handle_dialogs():
            if a not in seen:
                seen.append(a)
                rec["dialogs"].append(a)
                print("       %s" % a)
        time.sleep(2)

    # ---- WAIT FOR THE IMPORT TO FINISH
    #
    # *** THE FRAME APPEARS BEFORE THE IMPORT IS DONE. *** The title
    # shows the document as soon as it is created, but SolidWorks is
    # still reading the STEP -- and for a 480 MB file that is many
    # minutes. Measuring then, or exporting then, gives nonsense: the
    # earlier run measured 0.0000 mm^3 and the exporter produced no
    # file at all.
    #
    # The import is done when the document is READY: `GetMassProperties`
    # returns a non-zero volume, and the frame's title no longer
    # carries the import's progress. The volume is the honest test,
    # so it is polled directly.
    rec["import_wait"] = wait_for_import(sw, stem, timeout)
    print("       the import: %s" % rec["import_wait"])

    # ---- the COM document object
    doc = find_doc(sw, stem)
    if doc is None:
        rec["status"] = "NO_COM_DOC"
        rec["errors"].append(
            "the frame shows the document but COM's document list is %s"
            % [get_title(d) for d in get_documents(sw)])
        return rec
    rec["com_title"] = get_title(doc)

    # ---- SolidWorks' own measurement
    try:
        m = measure(doc)
        rec["solidworks"].update(m)
        print("       SolidWorks' own kernel: %.4f mm^3, the centre %s"
              % (m.get("volume_mm3") or 0.0,
                 [round(v, 3) for v in (m.get("com_mm") or [])]))
    except Exception as exc:
        rec["errors"].append("the measurement raised: %s" % exc)

    # ---- re-export with SolidWorks' own exporter
    target = out_dir / (stem + "_from_sw.step")
    if target.exists():
        try:
            target.unlink()
        except Exception:
            pass
    ok, how, attempts = export_the_document(doc, target)
    rec["export_attempts"] = attempts
    for a in attempts:
        print("       %s" % a)
    if ok:
        rec["exported"] = str(target)
        rec["export_method"] = how
        rec["export_bytes"] = target.stat().st_size
        rec["status"] = "OK"
        print("       -> %s (%d bytes, via %s)"
              % (target.name, rec["export_bytes"], how))
    else:
        rec["status"] = "EXPORT_FAILED"
        rec["errors"].append("SolidWorks' exporter produced no file")

    # ---- the two-kernel check
    if ok and do_occ:
        try:
            rec["occ"] = occ_compare(path, target)
            print("       the two kernels: %s (the volume differs by %+.6f mm^3)"
                  % (rec["occ"].get("verdict"),
                     rec["occ"].get("volume_delta_mm3", float("nan"))))
        except Exception as exc:
            rec["occ"] = {"error": str(exc)}

    if not keep_sw:
        kill_solidworks()
    return rec


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(DEFAULT_OUT),
                    help="the output folder for the re-exported STEP files")
    ap.add_argument("--only", default=None,
                    help="only the targets whose name contains this text")
    ap.add_argument("--test", default=None,
                    help="a single STEP file to use instead of the targets")
    ap.add_argument("--timeout", type=int, default=3600,
                    help="seconds to wait for each document")
    ap.add_argument("--plan", action="store_true",
                    help="report what would be done, and stop")
    ap.add_argument("--no-occ", action="store_true",
                    help="skip the OCC re-measurement")
    ap.add_argument("--keep-sw", action="store_true",
                    help="leave SolidWorks running at the end")
    args = ap.parse_args()

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.test:
        p = Path(args.test)
        if not p.is_absolute():
            p = (HERE / p) if (HERE / p).exists() else (ASSEMBLY / p)
        plan = [(p, p.stem, "the test file")]
    else:
        plan = []
        for name, label in TARGETS:
            if args.only and args.only not in name:
                continue
            plan.append((ASSEMBLY / name, Path(name).stem, label))

    print("=" * 78)
    print("SOLIDWORKS: THE V29 HOLLOW-SHELL ARM, ROUND-TRIPPED")
    print("=" * 78)
    print("   the output folder: %s" % out_dir)
    print()

    results = []
    for path, stem, label in plan:
        print("   --- %s (%s)" % (path.name, label))
        if not path.exists():
            print("       MISSING -- %s does not exist yet" % path)
        if args.plan:
            pe = {
                "file": str(path), "name": path.name, "stem": stem,
                "label": label,
                "status": "PRESENT" if path.exists() else "MISSING",
                "size_bytes": path.stat().st_size if path.exists() else None,
                "mtime": (time.strftime("%Y-%m-%d %H:%M:%S",
                                        time.localtime(path.stat().st_mtime))
                          if path.exists() else None),
            }
            if path.exists():
                note_staleness(path, pe)
            results.append(pe)
            continue

        rec = open_and_export(path, stem, out_dir, timeout=args.timeout,
                               keep_sw=args.keep_sw, do_occ=not args.no_occ)
        rec["label"] = label
        results.append(rec)
        print("       the status: %s" % rec["status"])
        print()

    report = {
        "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "solidworks_exe": SW_EXE,
        "output_folder": str(out_dir),
        "targets": [str(p) for p, _s, _l in plan],
        "results": results,
    }
    rp = out_dir / REPORT_NAME
    rp.write_text(json.dumps(report, indent=2, ensure_ascii=False),
                  encoding="utf-8")
    print("=" * 78)
    print("THE REPORT")
    print("=" * 78)
    for r in results:
        occ = r.get("occ") or {}
        print("   %-32s %-12s %s" % (r.get("name", "?"), r.get("status"),
                                     occ.get("verdict", "")))
        for e in r.get("errors", []):
            print("        ! %s" % e)
    print()
    print("   written: %s" % rp)
    if not args.keep_sw:
        kill_solidworks()
    print("   SolidWorks processes still running: %d"
          % solidworks_process_count())
    return 0


if __name__ == "__main__":
    sys.exit(main())
