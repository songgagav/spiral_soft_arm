"""OPEN THE V29 IN SOLIDWORKS, AND LEAVE IT ON SCREEN.

WHY A SEPARATE SCRIPT
----------------------
`_sw_roundtrip.py` opens a file, measures it, exports it back and
CLOSES SolidWorks. That is right for a verification run, and wrong
for what the user asked for: "打开最新的版本给我" -- they want to LOOK
at the model, in their own SolidWorks, and keep it there.

So this does the minimum: kill every instance, start ONE with the
V29's assembly on the command line, answer the modals by clicking
their buttons by text (the start-up template page, the import-options
dialog), and then LEAVE IT ALONE.

THE TWO MODALS
---------------
  * 「使用空白模板 / 选择模板」 -- the start-up page. It is modal and
    it blocks the import. WM_CLOSE aborts the import running behind
    it, so its button has to be CLICKED.
  * 「系统选项(S) - 普通」 and 「系统选项(S) - 装配体」 -- the
    import-options dialog. The import never completes without 确定.

WHY NOT COM. pywin32 late binding cannot marshal SolidWorks' optional
VARIANTs: OpenDoc6 raises a type-mismatch, and OpenDoc6 returns
2097152 ("the file type is invalid") because it dispatches by
extension rather than to the importer. And `GetActiveObject` on this
machine raises TYPE_E_ELEMENTNOTFOUND on a fresh instance. So the
file is handed over on the COMMAND LINE to the one instance, and the
document is detected by the MAIN FRAME'S TITLE.

Run: python _sw_open_v29.py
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
import pythoncom

HERE = Path(__file__).resolve().parent
ASSEMBLY = HERE.parent
SW_EXE = r"D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\SLDWORKS.exe"

#: the file to open. The V29's whole assembly -- this is the "latest
#: version" the user asked for, and it is the one whose arm is a
#: straight cone of 42 drums rather than the V27's revolved solid.
TARGET = ASSEMBLY / "SpiRobs_v29_1m模块化总装.step"


#: the buttons to click, in order of preference. 「使用空白模板」
#: (use a blank template) is the start-up page's default; 「确定」
#: (OK) is the import-options dialog's.
THE_BUTTONS = ["使用空白模板", "确定", "不保存", "是", "OK", "&OK"]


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
        out.append((child, win32gui.IsWindowVisible(child),
                    win32gui.GetClassName(child),
                    win32gui.GetWindowText(child)))
    win32gui.EnumChildWindows(hwnd, callback, None)
    return out


def handle_dialogs(verbose=True):
    """Click the modal dialogs' buttons, by TEXT.

    The buttons are found by their text rather than by their control
    id, because the ids differ between the start-up page and the
    import-options dialog, and between the Chinese and the English
    installations.
    """
    acted = []
    for hwnd, visible, cls, title in all_windows():
        if not visible:
            continue
        if cls not in ("#32770", "Dialog", "MsoCommandBar"):
            continue
        text = title or ""
        if not any(word in text for word in
                   ("SolidWorks", "SOLIDWORKS", "系统选项", "模板",
                    "Open", "选项", "Import")):
            continue
        for child, cvisible, ccls, ctitle in children(hwnd):
            if not cvisible:
                continue
            label = (ctitle or "").strip()
            if label in THE_BUTTONS or label.replace("&", "") in THE_BUTTONS:
                win32gui.PostMessage(child, 0x00F5, 0, 0)   # BM_CLICK
                acted.append("%s -> %s" % (text, label))
                time.sleep(0.6)
                break
    if verbose and acted:
        for a in acted:
            print("       %s" % a)
    return acted


def frames():
    """The main frame's titles."""
    out = []
    for hwnd, visible, cls, title in all_windows():
        if visible and " - [" in title and "SOLIDWORKS" in title:
            out.append(title)
    return out


def main() -> int:
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else TARGET
    if not target.exists():
        print("MISSING: %s" % target)
        return 1

    print("=" * 78)
    print("SOLIDWORKS: OPEN THE V29, AND LEAVE IT")
    print("=" * 78)
    print("   the file: %s" % target.name)
    print("   the size: %.1f MB" % (target.stat().st_size / 1e6))
    print()

    # ONLY ONE INSTANCE MAY RUN. A second one cannot write the log
    # file and sits behind a modal.
    subprocess.run(["taskkill", "/F", "/IM", "SLDWORKS.exe"],
                   capture_output=True)
    time.sleep(6)

    print("   starting SOLIDWORKS with the file ...")
    subprocess.Popen([SW_EXE, str(target)])
    time.sleep(20)

    # answer the modals for as long as it takes
    deadline = time.time() + 1800
    opened = None
    last = None
    while time.time() < deadline:
        acted = handle_dialogs(verbose=False)
        if acted and acted != last:
            print("       %s" % "; ".join(acted))
            last = list(acted)
        for title in frames():
            if " - [" in title:
                opened = title
                break
        if opened:
            break
        time.sleep(3)

    # a few more rounds: the import-options dialog can appear AFTER
    # the frame appears
    for _ in range(20):
        handle_dialogs(verbose=False)
        time.sleep(2)

    print()
    if opened:
        print("   THE DOCUMENT IS OPEN: %s" % opened)
        print("   SolidWorks is left running with it.")
        return 0

    print("   THE DOCUMENT DID NOT OPEN.")
    for hwnd, visible, cls, title in all_windows():
        if visible and title:
            print("      %-16s %s" % (cls, title))
    return 1


if __name__ == "__main__":
    sys.exit(main())
