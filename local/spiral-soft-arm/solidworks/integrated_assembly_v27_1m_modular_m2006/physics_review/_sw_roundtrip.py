"""SOLIDWORKS: OPEN, MEASURE, EXPORT BACK — ONE INSTANCE PER FILE.

THE BUG THAT WAS BLOCKING EVERYTHING
------------------------------------
The harness started SolidWorks with `SLDWORKS.exe /r` (an empty
instance), attached COM to THAT instance, and then launched a SECOND
`SLDWORKS.exe <file>` to open the file. The document therefore went
into the second process, while `GetActiveObject` returned the first
one -- whose document list was empty. Hence "the document is open
(the frame title proves it) but COM sees nothing".

THE FIX
-------
Start EXACTLY ONE SolidWorks, and give it the file on the command
line:

    taskkill /F /IM SLDWORKS.exe
    SLDWORKS.exe <file>            <- the only instance
    GetActiveObject(...)           <- now it is the one with the doc

Everything else (the start-up template page, the import-options
dialog) is answered by clicking the buttons by text.

The point of the round trip: SolidWorks imports the geometry and
exports it back out with its OWN exporter; OCC then re-measures that
file. Two independent kernels, the same geometry -- a real check, as
opposed to comparing OCC against itself.
"""
from __future__ import annotations
import subprocess
import sys
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import win32com.client
import win32gui
import win32con
import pythoncom

HERE = Path(__file__).resolve().parent
ASSEMBLY = HERE.parent
SW_EXE = r"D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\SLDWORKS.exe"
OUT = HERE / "sw_roundtrip"
OUT.mkdir(exist_ok=True)


# ------------------------------------------------------------------ windows
def all_windows():
    out = []

    def callback(hwnd, _):
        out.append((hwnd, win32gui.IsWindowVisible(hwnd),
                    win32gui.GetClassName(hwnd),
                    win32gui.GetWindowText(hwnd)))
    win32gui.EnumWindows(callback, None)
    return out


def children(hwnd):
    out = []

    def callback(child, _):
        out.append((child, win32gui.GetClassName(child),
                    win32gui.GetWindowText(child)))
    try:
        win32gui.EnumChildWindows(hwnd, callback, None)
    except Exception:
        pass
    return out


def handle_dialogs():
    acted = []
    for hwnd, visible, cls, title in all_windows():
        if not (visible and cls == "#32770"):
            continue
        kids = children(hwnd)
        blob = " ".join(t for _, _, t in kids)
        if "Open Progress" in title or "正在装载" in blob:
            continue

        if "系统选项" in title or "导入选项" in title or "Import Options" in title:
            for child, ccls, text in kids:
                if ccls == "Button" and text.replace("&", "") in ("确定", "OK"):
                    win32gui.PostMessage(child, win32con.BM_CLICK, 0, 0)
                    acted.append("accepted the import options")
                    time.sleep(2)
                    break
            continue

        if "使用空白模板" in blob or "选择模板" in blob:
            done = False
            for child, ccls, text in kids:
                if ccls == "Button" and "空白模板" in text:
                    win32gui.PostMessage(child, win32con.BM_CLICK, 0, 0)
                    acted.append("pressed 使用空白模板")
                    done = True
                    break
            if not done:
                for child, ccls, text in kids:
                    if ccls == "Button" and text.replace("&", "") in ("确定", "OK"):
                        win32gui.PostMessage(child, win32con.BM_CLICK, 0, 0)
                        acted.append("pressed 确定 on the start-up page")
                        done = True
                        break
            if not done:
                win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
                acted.append("closed the start-up page")
            if done:
                time.sleep(1.5)
            continue

        if "全部保存" in blob or "不保存" in blob:
            for child, ccls, text in kids:
                if ccls == "Button" and "不保存" in text:
                    win32gui.PostMessage(child, win32con.BM_CLICK, 0, 0)
                    acted.append("declined to save")
                    time.sleep(1.5)
                    break
            continue

        for child, ccls, text in kids:
            if ccls == "Button" and text.replace("&", "") in ("确定", "OK"):
                win32gui.PostMessage(child, win32con.BM_CLICK, 0, 0)
                acted.append("pressed 确定 on %r" % title)
                time.sleep(1.5)
                break
    return acted


def frames():
    out = []
    for hwnd, visible, cls, title in all_windows():
        if visible and cls.startswith("Afx:") and "SOLIDWORKS" in title:
            out.append(title)
    return out


# ------------------------------------------------------------------ the COM
def get_documents(sw):
    """Every open document, by every route SolidWorks offers."""
    out = []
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
            if out:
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


def measure(model):
    """The bodies and their total volume, with SolidWorks' own kernel."""
    count, total = 0, 0.0
    bodies = []
    try:
        bodies = list(model.GetBodies2(0, False))
    except Exception:
        try:
            one = model.GetBody2()
            bodies = [one] if one is not None else []
        except Exception:
            bodies = []
    for body in bodies:
        try:
            total += float(body.GetVolume())
        except Exception:
            pass
    return len(bodies), total


def one_instance_with(path, stem, timeout=1200):
    """Kill every instance, start exactly ONE carrying the file, and
    return (sw, doc) once the document is really open."""
    subprocess.run(["taskkill", "/F", "/IM", "SLDWORKS.exe"],
                   capture_output=True)
    time.sleep(6)

    subprocess.Popen([SW_EXE, str(path)])
    time.sleep(15)

    sw = None
    for _ in range(60):
        try:
            sw = win32com.client.GetActiveObject("SldWorks.Application")
            break
        except Exception:
            time.sleep(2)
    if sw is None:
        return None, None

    try:
        sw.Visible = True
    except Exception:
        pass

    opened = None
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        acted = handle_dialogs()
        if acted != last:
            for a in acted:
                print("       %s" % a)
            last = list(acted)
        for title in frames():
            if " - [" in title and stem.split(".")[0][:16] in title:
                opened = title.split(" - ", 1)[1].strip()
                break
        if opened:
            break
        time.sleep(2)

    if not opened:
        return sw, None
    print("       the document: %r" % opened)
    time.sleep(8)
    handle_dialogs()
    return sw, opened


def find_doc(sw, stem):
    for d in get_documents(sw):
        t = get_title(d)
        if stem.split(".")[0][:16] in t:
            return d
    return None


def export_the_document(doc, target):
    for attempt in range(1, 5):
        how = ""
        try:
            if attempt == 1:
                err = win32com.client.VARIANT(
                    pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
                warn = win32com.client.VARIANT(
                    pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
                doc.Extension.SaveAs(str(target), 0, 1, None, err, warn)
                how = "Extension.SaveAs (the error %d, the warning %d)" \
                    % (err.value, warn.value)
            elif attempt == 2:
                doc.SaveAs3(str(target), 0, 1)
                how = "SaveAs3"
            elif attempt == 3:
                doc.SaveAs(str(target), 0, 1)
                how = "SaveAs"
            else:
                doc.SaveAs2(str(target), 0, 1)
                how = "SaveAs2"
        except Exception as exc:
            print("       the export with %s raised: %s" % (how, exc))
            time.sleep(2)
            continue
        print("       the export with %s" % how)
        handle_dialogs()
        for _ in range(20):
            if target.exists() and target.stat().st_size > 2000:
                print("       -> %s (%d bytes)"
                      % (target.name, target.stat().st_size))
                return True
            handle_dialogs()
            time.sleep(1)
    return False


def main() -> int:
    print("=" * 78)
    print("SOLIDWORKS: ONE INSTANCE PER FILE, MEASURE, EXPORT BACK")
    print("=" * 78)

    targets = [
        (ASSEMBLY / "sealing_kit_v29" / "v29_seal_cartridge_01.step",
         "v29_seal_cartridge_01"),
        (ASSEMBLY / "SpiRobs_v27_打印段01_单元01-05.stl",
         "SpiRobs_v27_打印段01_单元01-05"),
        (ASSEMBLY / "SpiRobs_v27_固定传动密封基座.step",
         "SpiRobs_v27_固定传动密封基座"),
        (ASSEMBLY / "SpiRobs_1000mm模块化总装.step",
         "SpiRobs_v27_1m模块化总装"),
    ]

    exported = []
    measurements = []
    for path, stem in targets:
        if not path.exists():
            print("   %-34s MISSING" % path.name)
            continue
        print()
        print("   --- %s" % path.name)
        sw, opened = one_instance_with(path, stem)
        if sw is None:
            print("       SOLIDWORKS never registered")
            continue
        if not opened:
            print("       NO DOCUMENT")
            continue

        doc = find_doc(sw, stem)
        if doc is None:
            print("       the COM document list is: %s"
                  % [get_title(d) for d in get_documents(sw)])
            continue
        print("       the COM title: %r" % get_title(doc))

        try:
            model = doc.GetModelDoc2()
            count, volume = measure(model)
            print("       SW's own kernel: %d bodies, %.4f mm^3"
                  % (count, volume))
            measurements.append((stem, count, volume))
        except Exception as exc:
            print("       the measurement raised: %s" % exc)

        target = OUT / (stem + "_from_sw.step")
        if target.exists():
            target.unlink()
        if export_the_document(doc, target):
            exported.append((path, target))

    print()
    print("=" * 78)
    print("THE MEASUREMENTS BY SOLIDWORKS")
    print("=" * 78)
    for stem, count, volume in measurements:
        print("   %-42s %4d bodies %14.3f mm^3"
              % (stem, count, volume))
    print()
    print("   THE EXPORTED FILES")
    for src, out in exported:
        print("   %-42s -> %s" % (src.name, out.name))
    if not exported:
        print("   none")
    return 0


if __name__ == "__main__":
    sys.exit(main())
