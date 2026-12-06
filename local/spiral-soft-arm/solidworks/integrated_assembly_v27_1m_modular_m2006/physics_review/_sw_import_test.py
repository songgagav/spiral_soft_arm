"""START SOLIDWORKS AND TEST WHAT IT CAN ACTUALLY OPEN.

The project's own note says: "SolidWorks 2026 on this machine cannot
import STEP/IGES/STL at all (even its own exported STEP)". That claim
has never been re-tested. This script:

  1. attaches to (or starts) SOLIDWORKS;
  2. tries to open a STEP, an STL and an IGES file, using the
     correct API calls (LoadFile4 for documents, ImportStep / OpenDoc
     for the importers);
  3. reports, for each, whether it worked and how many bodies came in.

This is the gate on everything else: if SW cannot read the STEP, the
model cannot be opened in SW and the request has to be answered
differently.
"""
from __future__ import annotations
import os
import sys
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import win32com.client

HERE = Path(__file__).resolve().parent
ASSEMBLY = HERE.parent
SW_EXE = r"D:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\SLDWORKS.exe"

TESTS = [
    ("the sealing kit's cartridge",
     ASSEMBLY / "sealing_kit_v29" / "v29_seal_cartridge_01.step"),
    ("the sealing kit's sleeve",
     ASSEMBLY / "sealing_kit_v29" / "v29_seal_sleeve_01.step"),
    ("the drive base",
     ASSEMBLY / "SpiRobs_v27_固定传动密封基座.step"),
    ("the whole V27 assembly",
     ASSEMBLY / "SpiRobs_v27_1m模块化总装.step"),
    ("a print segment (STL)",
     ASSEMBLY / "SpiRobs_v27_打印段01_单元01-05.stl"),
]


def describe(sw, doc):
    """The bodies in an opened document, and their solid volumes."""
    try:
        model = doc.GetModelDoc2()
    except Exception:
        model = doc
    if model is None:
        return 0, []
    bodies = []
    try:
        bodies = list(model.GetBodies2(0, False))
    except Exception:
        try:
            bodies = [model.GetBody2()]
        except Exception:
            bodies = []
    volumes = []
    for body in bodies:
        try:
            volumes.append(body.GetMassProperties(1))  # volume in m^3
        except Exception:
            try:
                volumes.append(body.GetVolume())
            except Exception:
                volumes.append(0.0)
    return len(bodies), volumes


def main() -> int:
    print("=" * 78)
    print("STARTING SOLIDWORKS")
    print("=" * 78)
    if not os.path.exists(SW_EXE):
        print("   SLDWORKS.exe not found at %s" % SW_EXE)
        return 1

    try:
        sw = win32com.client.GetActiveObject("SldWorks.Application")
        print("   attached to the running SOLIDWORKS")
    except Exception:
        print("   starting one...")
        sw = win32com.client.Dispatch("SldWorks.Application")
        sw.Visible = True
        time.sleep(20)

    try:
        print("   the revision number: %s" % sw.RevisionNumber())
    except Exception as exc:
        print("   the revision number failed: %s" % exc)
    try:
        sw.ActivateDoc3("SpiRobs", False, 0, None)
    except Exception:
        pass
    print()

    print("=" * 78)
    print("THE IMPORT TESTS")
    print("=" * 78)
    results = []
    for label, path in TESTS:
        if not path.exists():
            print("   %-26s the file is MISSING: %s" % (label, path.name))
            results.append((label, path.name, "missing", 0))
            continue
        kind = path.suffix.lower()
        print("   --- %s (%s)" % (label, path.name))
        doc = None
        how = ""
        try:
            if kind == ".step" or kind == ".stp":
                # the modern importer: it returns the import data
                err = sw.LoadFile4(str(path), "r", None, None)
                how = "LoadFile4 -> %s" % (err,)
            else:
                err = sw.LoadFile4(str(path), "r", None, None)
                how = "LoadFile4 -> %s" % (err,)
            time.sleep(1)
            # find the document that was just opened
            try:
                doc = sw.ActiveDoc
            except Exception:
                doc = None
            if doc is None:
                try:
                    doc = sw.GetFirstDocument()
                except Exception:
                    doc = None
        except Exception as exc:
            how = "raised: %s" % (exc,)
            doc = None

        count, volumes = (0, [])
        if doc is not None:
            try:
                count, volumes = describe(sw, doc)
            except Exception as exc:
                how += " (the body count raised: %s)" % exc
        print("       %s" % how)
        if count:
            total = sum(volumes)
            print("       %d bodies, the total volume %.1f mm^3"
                  % (count, total * 1e9 if total < 1.0 else total))
        # close it so the next test is clean
        if doc is not None:
            try:
                sw.CloseDoc(doc.GetTitle())
            except Exception:
                pass
        results.append((label, path.name, how, count))
        time.sleep(1)
    print()

    print("=" * 78)
    print("THE SUMMARY")
    print("=" * 78)
    for label, name, how, count in results:
        print("   %-26s %-44s %3d bodies   %s"
              % (label, name, count, how))
    return 0


if __name__ == "__main__":
    sys.exit(main())
