"""IMPORT THE STEP, THEN RUN THE C# INTERFERENCE CHECK ON THE LIVE INSTANCE.

The interference check needs the typed interop, because
`ToolsCheckInterference2` has OUT parameters that late binding cannot
pass.  But the type library is broken, so the typed call can only be
made on a document that was reached through
`Marshal.GetTypedObjectForIUnknown`.  The document comes from the
late-bound instance, which is imported HERE, on the command line.

So this script does the import, leaves SolidWorks running with the
document open, and the caller runs `runinterference.ps1` against it.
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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from v30_sw_hardware_feasibility import (  # noqa: E402
    attach_com, get_documents, get_title, handle_dialogs, kill_solidworks,
    measure, start_solidworks, wait_for_import,
)


def main() -> int:
    step = Path(sys.argv[1]).resolve()
    kill_solidworks()
    start_solidworks(step)
    sw = attach_com()
    if sw is None:
        print("cannot attach")
        return 1
    stem = step.stem
    print(wait_for_import(sw, stem))
    print("--- the open documents ---")
    for d in get_documents(sw):
        print("  %r  the volume = %.3f mm3"
              % (get_title(d), measure(d).get("volume_mm3") or 0.0))

    print("--- the interference, through the typed interop ---")
    result = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
         "-File", str(HERE / "runinterference.ps1"), stem, str(HERE)],
        capture_output=True, text=True, errors="replace")
    print(result.stdout or "")
    if result.stderr:
        print("STDERR: %s" % result.stderr)
    kill_solidworks()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
