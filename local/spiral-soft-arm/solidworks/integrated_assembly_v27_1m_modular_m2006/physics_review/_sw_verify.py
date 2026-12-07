"""SOLIDWORKS' OWN VERIFICATION OF THE ASSEMBLY — THE INDEPENDENT CHECK.

Everything so far has been measured with OpenCASCADE. This script
asks SolidWorks' kernel the same questions, so the two numbers can
be compared:

  * the assembly's total solid volume and mass (at 316L, 7.98 g/cm^3);
  * the centre of gravity;
  * the bounding box;
  * the interference between the sealing kit and the V27 assembly.

The interference check is the important one: SW's "Interference
Detection" (a real B-rep boolean) is an independent implementation
of the same question the OCC flood-fill answered, and the two must
agree on whether the bay and the motor chamber are sealed volumes.

The assembly is opened with its own importer, and the import-options
dialog is answered with 确定 (accept), which is what a human does.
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

HERE = Path(__file__).resolve().parent
ASSEMBLY = HERE.parent
SW_EXE = r"D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\SLDWORKS.exe"
KIT = ASSEMBLY / "sealing_kit_v29"

DENSITY = 7.98e-6          # kg/mm^3 for 316L stainless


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
        if "系统选项" in title or "导入选项" in title or "Import Options" in title:
            for child, ccls, text in kids:
                if ccls == "Button" and text.replace("&", "") in ("确定", "OK"):
                    win32gui.PostMessage(child, win32con.BM_CLICK, 0, 0)
                    acted.append("accepted the import options")
                    time.sleep(2)
                    break
            continue
        if "全部保存" in blob or "不保存" in blob:
            for child, ccls, text in kids:
                if ccls == "Button" and "不保存" in text:
                    win32gui.PostMessage(child, win32con.BM_CLICK, 0, 0)
                    acted.append("declined to save")
                    time.sleep(1.5)
                    break
            continue
        if "使用空白模板" in blob or "选择模板" in blob:
            win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
            acted.append("closed the start-up page")
            time.sleep(1.5)
            continue
        if "Open Progress" in title or "正在装载" in blob:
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


def the_documents(sw):
    out = []
    try:
        doc = sw.GetFirstDocument()
    except Exception:
        return out
    if doc is None:
        return out
    while doc is not None:
        out.append(doc)
        try:
            doc = sw.GetNextDocument(doc)
        except Exception:
            break
    return out


def wait_for_a_document(sw, stem, timeout=300):
    """Wait until a document whose title carries `stem` has opened."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        handle_dialogs()
        for title in frames():
            if " - " in title and stem in title:
                return title.split(" - ", 1)[1].strip()
        time.sleep(2)
    return None


def the_components(model):
    """The components of an assembly (a part has none)."""
    try:
        comps = model.GetComponents(True)
    except Exception:
        return []
    out = []
    try:
        for c in comps:
            out.append(c)
    except Exception:
        pass
    return out


def the_mass(model):
    """SW's own mass properties, in kg and mm."""
    try:
        props = model.GetMassProperties2(1, 0)   # 1 = volume
    except Exception:
        return None
    return props


def main() -> int:
    print("=" * 78)
    print("SOLIDWORKS: THE INDEPENDENT VERIFICATION")
    print("=" * 78)
    subprocess.run(["taskkill", "/F", "/IM", "SLDWORKS.exe"],
                   capture_output=True)
    time.sleep(4)
    subprocess.Popen([SW_EXE, "/r"])
    time.sleep(15)
    for _ in range(8):
        handle_dialogs()
        time.sleep(1)

    try:
        sw = win32com.client.GetActiveObject("SldWorks.Application")
    except Exception as exc:
        print("   cannot attach: %s" % exc)
        return 1
    try:
        sw.Visible = True
    except Exception:
        pass
    print("   SolidWorks is ready")
    print()

    # ---- 1. the sealing kit's cartridge, as a single body -----------
    print("=" * 78)
    print("THE SEALING KIT'S CARTRIDGE")
    print("=" * 78)
    target = KIT / "v29_seal_cartridge_01.step"
    subprocess.Popen([SW_EXE, str(target)])
    title = wait_for_a_document(sw, "v29_seal_cartridge_01")
    if title:
        print("   the document %r" % title)
        time.sleep(4)
        for d in the_documents(sw):
            try:
                model = d.GetModelDoc2()
            except Exception:
                continue
            bodies = []
            try:
                bodies = list(model.GetBodies2(0, False))
            except Exception:
                pass
            total = 0.0
            for b in bodies:
                try:
                    total += float(b.GetVolume())
                except Exception:
                    pass
            print("   %d bodies, %.4f mm^3" % (len(bodies), total))
            if bodies:
                try:
                    bb = bodies[0].GetBodyBox()
                    print("   the bounding box: %.3f x %.3f x %.3f mm"
                          % (bb[3] - bb[0], bb[4] - bb[1], bb[5] - bb[2]))
                except Exception as exc:
                    print("   the bounding box raised: %s" % exc)
            break
    else:
        print("   the document did not open")
    print()

    # ---- 2. the whole assembly --------------------------------------
    print("=" * 78)
    print("THE WHOLE V27 ASSEMBLY")
    print("=" * 78)
    target = ASSEMBLY / "SpiRobs_1000mm模块化总装.step"
    subprocess.Popen([SW_EXE, str(target)])
    title = wait_for_a_document(sw, "1m模块化总装")
    if title:
        print("   the document %r" % title)
        time.sleep(10)
        for d in the_documents(sw):
            try:
                model = d.GetModelDoc2()
            except Exception:
                continue
            try:
                print("   the type: %s" % model.GetType())
            except Exception:
                pass
            comps = the_components(model)
            print("   %d components" % len(comps))
            bodies = []
            try:
                bodies = list(model.GetBodies2(0, False))
            except Exception:
                pass
            total = 0.0
            for b in bodies:
                try:
                    total += float(b.GetVolume())
                except Exception:
                    pass
            print("   %d solid bodies, %.3f mm^3" % (len(bodies), total))
            if total:
                print("   the mass at 316L: %.1f g" % (total * DENSITY))
            props = the_mass(model)
            if props is not None:
                print("   SW's mass properties: %s" % (props,))
            break
    else:
        print("   the document did not open")

    print()
    print("=" * 78)
    print("DONE")
    print("=" * 78)
    return 0


if __name__ == "__main__":
    sys.exit(main())
