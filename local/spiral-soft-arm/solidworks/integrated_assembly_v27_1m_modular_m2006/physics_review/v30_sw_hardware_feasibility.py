"""THE HARDWARE FEASIBILITY CHECK, RUN INSIDE SOLIDWORKS.

WHAT THIS IS FOR
----------------
The user asked for the hardware feasibility to be tested in SolidWorks.
This script hands the assembly STEP to SolidWorks on the COMMAND LINE
(the only way in on this machine -- see the module docstring of
`_sw_verify_v29_hollow.py`, which established it), answers the import
modals by clicking their buttons BY TEXT, and then asks SolidWorks'
OWN InterferenceDetectionManager what touches what.

The question it answers is the one OCC cannot: does the hardware
actually fit, in the kernel that will make the drawings that will make
the parts.

WHAT THE PRIOR SESSIONS GOT WRONG (this file does not repeat it)
----------------------------------------------------------------
  * `OpenDoc6` on a STEP returns 2097152 ("the file type is invalid")
    because it dispatches by extension rather than to the importer.
    -> the file goes on the COMMAND LINE.
  * The type library is broken: a typed call raises
    `0x8002802B (TYPE_E_ELEMENTNOTFOUND)`.  `gencache.EnsureDispatch`
    raises "库没有注册".  -> pywin32 late binding only.
  * `LoadFile4` through late binding raises `DISP_E_PARAMNOTOPTIONAL`
    or `DISP_E_TYPEMISMATCH`, because its `ImportStepData` argument
    and its `ref int` out-parameters cannot be marshalled.
    -> the command line, not a COM call.
  * `GetMassProperties2` and `GetBodies2` raise the type mismatch.
    -> `GetMassProperties` (a PROPERTY on this build) is the call that
    works; its 4th element is the volume in m^3.
  * The modals BLOCK the import.  WM_CLOSE aborts the import running
    behind the start-up page, so the buttons must be PRESSED.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import win32com.client
import win32con
import win32gui

HERE = Path(__file__).resolve().parent
ASSEMBLY = HERE.parent

SW_EXE = r"D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\SLDWORKS.exe"

#: the buttons to press on the start-up page, in order of preference
STARTUP_BUTTONS = ["使用空白模板", "确定", "OK"]


# ===================================================================== windows
def all_windows():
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
    win32gui.PostMessage(child, win32con.BM_CLICK, 0, 0)


def handle_dialogs():
    """Answer every modal SolidWorks raises, by clicking its button by TEXT."""
    acted = []
    for hwnd, visible, cls, title in all_windows():
        if not (visible and cls == "#32770"):
            continue
        kids = children(hwnd)
        blob = " ".join(t for _, _, _, t in kids)
        if "Open Progress" in title or "正在装载" in blob:
            continue
        if ("系统选项" in title or "导入选项" in title
                or "Import Options" in title):
            for child, cvis, ccls, text in kids:
                if ccls == "Button" and text.replace("&", "") in ("确定", "OK"):
                    click(child)
                    acted.append("accepted the import options (%r)" % title)
                    time.sleep(2)
                    break
            continue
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
                win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
                acted.append("CLOSED the start-up page (no button found)")
            time.sleep(1.5)
            continue
        if "全部保存" in blob or "不保存" in blob:
            for child, cvis, ccls, text in kids:
                if ccls == "Button" and "不保存" in text:
                    click(child)
                    acted.append("declined to save")
                    time.sleep(1.5)
                    break
            continue
        for child, cvis, ccls, text in kids:
            if ccls == "Button" and text.replace("&", "") in ("确定", "OK"):
                click(child)
                acted.append("pressed 确定 on %r" % title)
                time.sleep(1.5)
                break
    return acted


# ===================================================================== process
def kill_solidworks():
    subprocess.run(["taskkill", "/F", "/IM", "SLDWORKS.exe"],
                   capture_output=True)
    time.sleep(6)


def start_solidworks(path=None):
    cmd = [SW_EXE]
    if path is not None:
        cmd.append(str(path))
    subprocess.Popen(cmd)
    time.sleep(15)


def attach_com(timeout=180):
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


def get_documents(sw):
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
                break
            except Exception:
                continue
    return out


def get_title(obj):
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
    docs = get_documents(sw)
    try:
        active = sw.ActiveDoc
        if callable(active):
            active = active()
    except Exception:
        active = None
    if active is not None and get_title(active) == stem:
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
        prefixed.sort(key=lambda p: p[0])
        return prefixed[0][1]
    return None


def measure(doc):
    """SolidWorks' OWN measurement: volume in mm^3 and the centre of mass."""
    out = {"volume_mm3": None, "the_point": None}
    try:
        mp = doc.GetMassProperties
        if callable(mp):
            mp = mp()
        if mp is not None:
            values = [float(v) for v in mp]
            if len(values) > 4:
                out["volume_mm3"] = values[3] * 1e9
                out["the_point"] = values[0:3]
    except Exception as exc:
        out["the_error"] = str(exc)
    return out


def wait_for_import(sw, stem, timeout=3600):
    """Wait until the import has settled, answering the modals meanwhile."""
    deadline = time.time() + timeout
    last_volume = 0.0
    stable = 0
    while time.time() < deadline:
        handle_dialogs()
        for d in get_documents(sw):
            t = get_title(d)
            if stem in t or t == stem:
                try:
                    v = measure(d).get("volume_mm3") or 0.0
                    if v > 0.0:
                        if abs(v - last_volume) < 1e-6:
                            stable += 1
                        else:
                            stable = 0
                        last_volume = v
                        if stable >= 3:
                            return "the volume settled at %.4f mm^3" % v
                except Exception:
                    pass
                break
        time.sleep(4)
    return "TIMED OUT after %d s, the last volume was %.4f mm^3" % (
        timeout, last_volume)


# ===================================================================== the check
def _the_manager_of(doc):
    """The InterferenceDetectionManager of a document, or None.

    *** AND **IT **IS **A **PROPERTY **ON **THIS **BUILD**, *** **NOT **A **METHOD**,
    # *** *** *** *** *** **SO **IT **MUST **NOT **BE **CALLED** *** *** *** *** ***.
    # *** *** *** *** *** **AND **THE **MANAGER **EXISTS **ONLY **ON **AN **ASSEMBLY **DOCUMENT** *** *** *** *** ***.
    """
    try:
        mgr = getattr(doc, "InterferenceDetectionManager")
    except Exception:
        return None
    return mgr


def the_interference(sw, doc):
    """SolidWorks' OWN interference detection.

    *** AND **THE **NEGATIVE **CONTROL **FOUND **THE **FIRST **VERSION **OF **THIS
    # *** *** *** *** *** *** **WRONG**: *** **IT **ASKED **THE **TOP-LEVEL **DOCUMENT**, *** **AND **THE
    # *** *** *** *** *** *** **TOP-LEVEL **DOCUMENT **IS **NOT **THE **ASSEMBLY**, *** **SO **IT **REPORTED
    # *** *** *** *** *** *** **ZERO **INTERFERENCES **ON **A **CONTROL **WITH **A **KNOWN **4000 mm3
    # *** *** *** *** *** *** **OVERLAP** *** *** *** *** ***. *** **A **CHECK **THAT **CANNOT **FIRE **IS
    # *** *** *** *** *** *** **NOT **A **CHECK** *** *** *** *** ***.
    # *** *** *** *** *** **SO **EVERY **OPEN **DOCUMENT **IS **ASKED**, *** **AND **THE **ONE **WITH **A
    # *** *** *** *** *** *** **REAL **ASSEMBLY **IS **THE **ONE **THAT **ANSWERS** *** *** *** *** ***.
    """
    out = {"the_ok": False, "the_count": None, "the_items": [],
           "the_note": "", "the_document": None,
           "the_tried": []}
    mgr = None
    holder = None
    candidates = list(get_documents(sw))
    if doc is not None:
        candidates.insert(0, doc)
    # *** AND **THE **ASSEMBLY **FIRST**, *** **BECAUSE **IT **IS **THE **ONLY **ONE **THAT **WORKS** *** *** *** *** ***.
    candidates.sort(key=lambda d: 0 if get_title(d).upper().endswith(".SLDASM")
                    else 1)
    for d in candidates:
        title = get_title(d)
        mgr = _the_manager_of(d)
        out["the_tried"].append(title)
        if mgr is not None:
            holder = d
            break
    if mgr is None:
        out["the_note"] = "the InterferenceDetectionManager is not reachable on any open document"
        return out
    out["the_document"] = get_title(holder)
    # *** AND **ONE **OF **THE **SETTINGS **IS **NOT **A **MEMBER **ON **THIS **BUILD**, *** **AND
    # *** *** *** *** *** **ONE **BAD **SETTING **MUST **NOT **SILENCE **THE **WHOLE **CHECK** *** *** *** *** ***.
    # *** *** *** *** *** **SO **EACH **SETTING **IS **SET **ON **ITS **OWN**, *** **AND **THE **FAILURES
    # *** *** *** *** *** **ARE **COLLECTED **RATHER **THAN **THROWN** *** *** *** *** ***.
    out["the_settings"] = {}
    for name, value in (
            ("TreatCoincidenceAsInterference", False),
            ("TreatSubAssembliesAsComponents", True),
            ("IncludeMultibodyPartInterferences", True),
            ("IgnoreHiddenBodies", False),
            ("ShowIgnoredInterferences", False)):
        try:
            setattr(mgr, name, value)
            out["the_settings"][name] = "set"
        except Exception as exc:
            out["the_settings"][name] = "raised %s" % exc
    try:
        count = mgr.GetInterferenceCount
        if callable(count):
            count = count()
        out["the_count"] = int(count)
        out["the_ok"] = True
    except Exception as exc:
        out["the_note"] = (out["the_note"] or "") + \
            "GetInterferenceCount raised %s" % exc
        return out
    try:
        ints = mgr.GetInterferences
        if callable(ints):
            ints = ints()
        for i, it in enumerate(ints or []):
            try:
                item = {
                    "the_index": i,
                    "the_volume_mm3": float(it.Volume),
                    "the_possible": bool(it.IsPossibleInterference),
                    "the_fastener": bool(it.IsFastener),
                    "the_parts": [],
                }
                try:
                    nc = it.GetComponentCount
                    if callable(nc):
                        nc = nc()
                    for k in range(int(nc or 0)):
                        c = it.IGetComponents(k + 1)
                        item["the_parts"].append(str(c.Name2))
                except Exception:
                    pass
                out["the_items"].append(item)
            except Exception as exc:
                out["the_items"].append({"the_index": i, "the_error": str(exc)})
    except Exception as exc:
        out["the_note"] = (out["the_note"] or "") + \
            "GetInterferences raised %s" % exc
    try:
        done = mgr.Done
        if callable(done):
            done()
    except Exception:
        pass
    return out


def the_fastener_check(doc):
    """Whether SW can see the fasteners in the assembly.

    `IsFastener` on an interference is the signal; on a document the
    fastener sub-assemblies are the components whose name says so.
    """
    out = {"the_documents": [], "the_fastener_named": []}
    for d in get_documents(doc if hasattr(doc, "GetDocuments") else _THE_SW):
        t = get_title(d)
        out["the_documents"].append(t)
        low = t.lower()
        if any(k in low for k in ("screw", "nut", "bolt", "m3", "fastener",
                                   "螺钉", "螺母")):
            out["the_fastener_named"].append(t)
    return out


_THE_SW = None


def run(step_path: Path, out_dir: Path) -> dict:
    global _THE_SW
    report = {
        "the_step": str(step_path),
        "the_size_bytes": step_path.stat().st_size,
        "the_solidworks_exe": SW_EXE,
        "the_actions": [],
        "the_volume_mm3": None,
        "the_interference": {},
        "the_fastener": {},
        "the_note": "",
    }
    kill_solidworks()
    start_solidworks(step_path)
    sw = attach_com()
    if sw is None:
        report["the_note"] = "cannot attach to SolidWorks"
        return report
    _THE_SW = sw

    stem = step_path.stem
    report["the_wait"] = wait_for_import(sw, stem)

    doc = find_doc(sw, stem)
    if doc is None:
        report["the_note"] = "the document was not found after the import"
        report["the_actions"] = handle_dialogs()
        return report

    m = measure(doc)
    report["the_volume_mm3"] = m.get("volume_mm3")
    report["the_centre"] = m.get("the_point")

    report["the_interference"] = the_interference(sw, doc)
    report["the_fastener"] = the_fastener_check(sw)

    # the view, so the import can be looked at
    try:
        bmp = out_dir / "sw_feasibility_view.bmp"
        doc.SaveBMP(str(bmp), 2000, 1500)
        report["the_view"] = str(bmp)
    except Exception as exc:
        report["the_view"] = "failed: %s" % exc

    report["the_actions"] = handle_dialogs()
    return report


def main() -> int:
    out_dir = HERE
    if len(sys.argv) > 1:
        step_path = Path(sys.argv[1]).resolve()
    else:
        step_path = (ASSEMBLY / "SpiRobs_1000mm模块化总装.step").resolve()
    if not step_path.exists():
        print("THE STEP FILE DOES NOT EXIST: %s" % step_path)
        return 1
    report = run(step_path, out_dir)
    out_file = out_dir / "sw_feasibility.json"
    out_file.write_text(json.dumps(report, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print("WROTE %s" % out_file)
    kill_solidworks()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
