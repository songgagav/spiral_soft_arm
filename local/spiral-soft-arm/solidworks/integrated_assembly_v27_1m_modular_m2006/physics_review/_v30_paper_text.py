"""THE PAPER's TEXT, EXTRACTED, AND SEARCHED FOR THE MECHANISM.

*** WHY. *** THE MEASUREMENT ON THE AUTHOR's 3-CABLE STL SAYS: *** THE
*** CORE IS ROUND, IT PASSES THROUGH EVERY UNIT, IT IS A **PRESS FIT**
*** IN THE DRUM (THE BORE IS 0.28 % .. 0.43 % TIGHTER), AND THE GAP IS
*** `2*r_core*tan(dTheta/2)` TO WITHIN 2.7 %. ***

*** *** AND THAT COMBINATION IS A **CONTRADICTION**: *** IF THE CORE IS
*** FUSED TO THE DRUM ALONG ITS WHOLE LENGTH, *** AND THE GAP IS THE
*** AUTHOR's OWN `2*r_core*tan(Theta/2)`, *** THEN THE CORE's SURFACE
*** STRAIN IN THE GAP IS

***     eps = kappa*r = (Theta/g)*r = Theta/(2*tan(Theta/2))

*** *** WHICH IS **INDEPENDENT OF THE CORE's SIZE** *** AND IS **0.977
*** AT 30 deg** -- *** A ~100 % STRAIN, *** WHICH NO PRINTED TPU
*** SURVIVES. *** *** SO THE AUTHOR's ARM CANNOT BE BENDING ITS CORE
*** IN THE GAP AT 30 deg PER JOINT, *** AND THE PAPER'S OWN TEXT IS
*** THE ONLY THING THAT CAN SETTLE IT. ***

*** SO THIS MODULE READS THE PAPER. *** IT DOES NOT GUESS.
"""

import io
import re
import sys
import zlib
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
#: (2026-12-05) AND THE WRAPPER IS **HELD**, *** SO IT IS **NOT
#: *** GARBAGE-COLLECTED**: *** A `TextIOWrapper` **OWNS** ITS BUFFER
#: *** AND **CLOSES** IT WHEN COLLECTED, *** AND THAT BUFFER IS
#: *** `sys.stdout`'s OWN, *** SO THE COLLECTING CLOSES **THE CONSOLE**
#: *** FOR **EVERY MODULE THAT IMPORTS THIS ONE**. *** SEE
#: *** [[a-silent-return-is-a-degradation-nobody-counts]].
_THE_STDOUT = sys.stdout
PDF = Path(r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/"
           r"SpiRobs原始论文及补充说明.pdf")
OUT = Path(r"E:/Spiral_Robots/.worktrees/spiral-soft-arm-v27/local/spiral-soft-arm/"
           r"solidworks/integrated_assembly_v27_1m_modular_m2006/physics_review/"
           r"_v30_paper_text.txt")


def the_streams(data):
    for m in re.finditer(rb"stream\r?\n", data):
        s = m.end()
        e = data.find(b"endstream", s)
        if e < 0:
            continue
        try:
            yield zlib.decompress(data[s:e])
        except Exception:
            continue


def the_text(stream):
    """THE TEXT SHOW OPERATORS, IN ORDER."""
    out = []
    for m in re.finditer(rb"\((?:[^()\\]|\\.)*\)", stream):
        out.append(m.group(0)[1:-1])
    return b" ".join(out).decode("latin-1", errors="replace")


def main():
    data = PDF.read_bytes()
    chunks = []
    for st in the_streams(data):
        if b"TJ" not in st and b"Tj" not in st:
            continue
        t = the_text(st)
        if len(t) > 20:
            chunks.append(t)
    text = "\n\n=== PAGE ===\n\n".join(chunks)
    OUT.write_text(text, encoding="utf-8")
    print("wrote %s   %d chars, %d pages" % (OUT.name, len(text), len(chunks)))

    # *** THE SEARCH: THE MECHANISM's WORDS. ***
    terms = ["elastic axis", "elastic layer", "tendon", "cable", "10%",
             "5%", "bend", "joint", "unit", "deform", "stretch",
             "thickness", "TPU", "Tendon", "spring"]
    low = text.lower()
    print()
    for t in terms:
        n = low.count(t.lower())
        if n:
            print("  %-14s %d" % (t, n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
