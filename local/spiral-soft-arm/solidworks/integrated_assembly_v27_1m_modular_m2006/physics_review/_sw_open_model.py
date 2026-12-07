"""OPEN THE PROJECT MODEL IN SOLIDWORKS — ANSWERING EACH DIALOG CORRECTLY.

What the last run proved:
  * the STL DID import: the frame title became
    "SOLIDWORKS Design Premium 2026 SP0.0 - [SpiRobs_v27_打印段01_单元01-05 *]";
  * the STEP files reach SolidWorks' own import-options dialog,
    titled "系统选项(S) - 普通" and "系统选项(S) - 装配体" — the
    translator is running perfectly;
  * the previous script's bug was to close those dialogs with
    WM_CLOSE, which is CANCEL, so the import was thrown away.

So each dialog now gets the RIGHT answer:
  * the start-up template page      -> WM_CLOSE (nothing is loaded yet);
  * "系统选项" / "导入选项"        -> press 确定 (ACCEPT the options);
  * "全部保存 / 不保存"            -> press 不保存;
  * any other modal                -> press its 确定.

One file per SolidWorks instance, so nothing is ambiguous, and the
document is measured with SolidWorks' own kernel.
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

TARGETS = [
    ("the sealing kit's cartridge",
     ASSEMBLY / "sealing_kit_v29" / "v29_seal_cartridge_01.step"),
    ("the sealing kit's sleeve",
     ASSEMBLY / "sealing_kit_v29" / "v29_seal_sleeve_01.step"),
    ("a print segment (STL)",
     ASSEMBLY / "SpiRobs_v27_打印段01_单元01-05.stl"),
    ("the drive base",
     ASSEMBLY / "SpiRobs_v27_固定传动密封基座.step"),
    ("the whole V27 assembly",
     ASSEMBLY / "SpiRobs_1000mm模块化总装.step"),
]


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


def press(child):
    win32gui.PostMessage(child, win32con.BM_CLICK, 0, 0)


def handle_dialogs():
    """Answer every modal dialog the right way. Returns what it did."""
    acted = []
    for hwnd, visible, cls, title in all_windows():
        if not visible or cls == "#32770" is False:
            if not (visible and cls == "#32770"):
                continue
        kids = children(hwnd)
        blob = " ".join(t for _, _, t in kids)

        # the import options: ACCEPT
        if "系统选项" in title or "导入选项" in title or "Import Options" in title:
            for child, ccls, text in kids:
                if ccls == "Button" and text.replace("&", "") in ("确定", "OK"):
                    press(child)
                    acted.append(("accepted the import options", title))
                    time.sleep(2)
                    break
            continue

        # the save prompt: do NOT save
        if "全部保存" in blob or "不保存" in blob:
            for child, ccls, text in kids:
                if ccls == "Button" and "不保存" in text:
                    press(child)
                    acted.append(("declined to save", title))
                    time.sleep(1.5)
                    break
            continue

        # the start-up template page: close it (nothing is loaded yet)
        if "使用空白模板" in blob or "选择模板" in blob:
            win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
            acted.append(("closed the start-up page", title))
            time.sleep(1.5)
            continue

        # the Open Progress window: leave it alone
        if "Open Progress" in title or "正在装载" in blob:
            continue

        # any other modal: press its 确定
        for child, ccls, text in kids:
            if ccls == "Button" and text.replace("&", "") in ("确定", "OK"):
                press(child)
                acted.append(("pressed 确定", title))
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


def measure(doc):
    try:
        model = doc.GetModelDoc2()
    except Exception:
        model = doc
    if model is None:
        return 0, 0.0
    try:
        bodies = list(model.GetBodies2(0, False))
    except Exception:
        try:
            one = model.GetBody2()
            bodies = [one] if one is not None else []
        except Exception:
            return 0, 0.0
    total = 0.0
    for body in bodies:
        try:
            total += float(body.GetVolume())
        except Exception:
            pass
    return len(bodies), total


def main() -> int:
    print("=" * 78)
    print("SOLIDWORKS: THE MODEL, ONE FILE PER INSTANCE")
    print("=" * 78)
    results = []

    for label, path in TARGETS:
        if not path.exists():
            print("   %-26s MISSING" % label)
            continue
        print()
        print("   --- %s" % path.name)
        subprocess.run(["taskkill", "/F", "/IM", "SLDWORKS.exe"],
                       capture_output=True)
        time.sleep(4)

        subprocess.Popen([SW_EXE, str(path)])
        time.sleep(12)

        opened_title = None
        deadline = time.time() + 240
        last = None
        while time.time() < deadline:
            acted = handle_dialogs()
            if acted != last:
                for what, title in acted:
                    print("       %-28s [%s]" % (what, title))
                last = list(acted)
            for title in frames():
                if " - [" in title or title.rstrip().endswith(".step") \
                        or title.rstrip().endswith(".stl"):
                    opened_title = title.split(" - ", 1)[-1].strip()
                    break
            if opened_title:
                break
            time.sleep(2)

        count, volume = 0, 0.0
        if opened_title:
            print("       the frame title: %r" % opened_title)
            time.sleep(4)
            try:
                sw = win32com.client.GetActiveObject("SldWorks.Application")
                for d in the_documents(sw):
                    c, v = measure(d)
                    if c:
                        count, volume = c, v
                        print("       %d bodies, %.3f mm^3" % (c, v))
            except Exception as exc:
                print("       the COM measurement raised: %s" % exc)
        else:
            print("       NO DOCUMENT TITLE")

        if count:
            results.append((label, path.name, count, volume, opened_title))
        else:
            results.append((label, path.name, 0, 0.0, opened_title or "FAILED"))

    print()
    print("=" * 78)
    print("THE SUMMARY")
    print("=" * 78)
    for label, name, count, volume, note in results:
        print("   %-26s %-42s %4d bodies %13.3f mm^3  %s"
              % (label, name, count, volume, note))
    return 0


if __name__ == "__main__":
    sys.exit(main())
