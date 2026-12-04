"""RUN THE SOLIDWORKS MACRO — THE ROUTE THAT DOES NOT NEED THE ROT.

SolidWorks never registers itself in the Running Object Table on this
machine (`GetActiveObject("SldWorks.Application")` returns nothing;
the ROT holds only OneDrive monikers), so the Python COM route is
dead. A macro is SolidWorks' OWN automation channel and does not
consult the ROT at all:

    SLDWORKS.exe /m <file.swj>

runs the macro inside the application. The macro reads its three
paths from the environment (SPIROBS_SW_IN / _OUT / _REPORT), opens
the STEP with SolidWorks' own STEP translator, counts and measures
the solid bodies, and exports the geometry back out to STEP so that
OCC can re-measure it -- the two-kernel cross-check.

One file per SolidWorks instance: the macro opens one document, and
SolidWorks is restarted for each file so nothing is ambiguous.
"""
from __future__ import annotations
import os
import subprocess
import sys
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import win32gui
import win32con

HERE = Path(__file__).resolve().parent
ASSEMBLY = HERE.parent
SW_EXE = r"D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\SLDWORKS.exe"
MACRO = HERE / "_sw_macro.swj"
OUT = HERE / "sw_roundtrip"
OUT.mkdir(exist_ok=True)

TARGETS = [
    ("the sealing kit's cartridge",
     ASSEMBLY / "sealing_kit_v29" / "v29_seal_cartridge_01.step",
     "v29_seal_cartridge_01"),
    ("a print segment",
     ASSEMBLY / "SpiRobs_v27_打印段01_单元01-05.stl",
     "SpiRobs_v27_打印段01_单元01-05"),
    ("the drive base",
     ASSEMBLY / "SpiRobs_v27_固定传动密封基座.step",
     "SpiRobs_v27_固定传动密封基座"),
    ("the whole V27 assembly",
     ASSEMBLY / "SpiRobs_v27_1m模块化总装.step",
     "SpiRobs_v27_1m模块化总装"),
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


def handle_dialogs():
    acted = []
    for hwnd, visible, cls, title in all_windows():
        if not (visible and cls == "#32770"):
            continue
        kids = children(hwnd)
        blob = " ".join(t for _, _, t in kids)
        if "Open Progress" in title or "正在装载" in blob:
            continue
        if "系统选项" in title or "导入选项" in title:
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


def run_one(label, path, stem):
    print()
    print("   --- %s" % path.name)
    report = OUT / (stem + "_sw_report.txt")
    exported = OUT / (stem + "_from_sw.step")
    for p in (report, exported):
        if p.exists():
            p.unlink()

    subprocess.run(["taskkill", "/F", "/IM", "SLDWORKS.exe"],
                   capture_output=True)
    time.sleep(6)

    env = dict(os.environ)
    env["SPIROBS_SW_IN"] = str(path)
    env["SPIROBS_SW_OUT"] = str(exported)
    env["SPIROBS_SW_REPORT"] = str(report)

    subprocess.Popen([SW_EXE, "/m", str(MACRO)], env=env)

    deadline = time.time() + 900
    last = None
    while time.time() < deadline:
        acted = handle_dialogs()
        if acted != last:
            for a in acted:
                print("       %s" % a)
            last = list(acted)
        if report.exists() and report.stat().st_size > 0:
            break
        time.sleep(3)

    if not report.exists():
        print("       NO REPORT")
        return None
    time.sleep(2)
    print("       the report:")
    text = report.read_text(encoding="utf-8", errors="replace")
    for line in text.splitlines():
        print("          %s" % line)
    if exported.exists():
        print("       the export: %s (%d bytes)"
              % (exported.name, exported.stat().st_size))
    else:
        print("       NO EXPORTED FILE")
    return report


def main() -> int:
    print("=" * 78)
    print("SOLIDWORKS: THE MACRO ROUTE")
    print("=" * 78)
    for label, path, stem in TARGETS:
        if not path.exists():
            print("   %-30s MISSING" % path.name)
            continue
        run_one(label, path, stem)
    print()
    print("=" * 78)
    print("DONE")
    print("=" * 78)
    return 0


if __name__ == "__main__":
    sys.exit(main())
