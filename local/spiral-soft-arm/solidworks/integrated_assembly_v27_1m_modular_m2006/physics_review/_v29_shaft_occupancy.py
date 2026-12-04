"""Who actually occupies the space around each motor shaft?

The boolean flood fill says the motor chamber is TRAPPED once the
ceiling (G7) is fitted. But the top plate's openings around the
shafts are ~24 x 31 mm, not Ø7 holes — so what plugs them? If it is
only the bevel "envelope" keep-out solids, the chamber is NOT really
sealed and the whole result is a modelling artifact.
"""
from __future__ import annotations
import math, pickle, sys
from pathlib import Path
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
import cadquery as cq

HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / "diag_assembly.pkl"
SHAFT_AXES = {
    "fixed_shaft_01": (110.000, -29.000),
    "fixed_shaft_02": (-29.885, 109.763),
    "fixed_shaft_03": (-80.115, -80.763),
}


def main():
    with CACHE.open("rb") as s:
        comp = pickle.load(s)["components"]
    names = list(comp)

    for shaft, (x, y) in SHAFT_AXES.items():
        print("=" * 70)
        print(shaft, "  axis (%.2f, %.2f)" % (x, y))
        for z in (-9.0, -7.0, -4.0, -1.0, 1.0, 3.0):
            print("  z=%+5.1f" % z)
            for rr in (6.0, 10.0, 14.0, 18.0, 24.0):
                owners = []
                for d in range(0, 360, 15):
                    a = math.radians(d)
                    p = cq.Vector(x + math.cos(a) * rr, y + math.sin(a) * rr, z)
                    hit = None
                    for n in names:
                        if n == shaft:
                            continue
                        try:
                            if comp[n].isInside(p):
                                hit = n
                                break
                        except Exception:
                            continue
                    owners.append(hit)
                uniq = []
                for o in owners:
                    if o and o not in uniq:
                        uniq.append(o)
                print("     r=%4.1f : %s" % (rr, ", ".join(uniq) if uniq
                                             else "(FREE)"))


if __name__ == "__main__":
    main()
