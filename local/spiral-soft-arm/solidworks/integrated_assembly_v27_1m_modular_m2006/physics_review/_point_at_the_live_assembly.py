"""POINT THE ACTIVE SCRIPTS AT THE ASSEMBLY THE BUILD ACTUALLY PRODUCES.

The generator writes the assembly under a name that carries the arm's
own numbers -- `SpiRobs_1000mm模块化总装.step` -- because a name that
says "1m" on a 1000 mm arm is a lie, and a lie in a file name is the
hardest kind to spot.  A dozen scripts still pointed at the old
`SpiRobs_v27_1m模块化总装.step`, which is the pre-boss geometry and is
now stale.

A script that reads a stale assembly measures the wrong machine, so
the reference is corrected everywhere at once.
"""
import io
import os

OLD = "SpiRobs_v27_1m模块化总装.step"
NEW = "SpiRobs_1000mm模块化总装.step"

HERE = os.path.dirname(os.path.abspath(__file__))

changed = []
for root, dirs, files in os.walk(HERE):
    dirs[:] = [d for d in dirs if d not in (".git", "__pycache__")]
    for name in files:
        if not name.endswith(".py"):
            continue
        path = os.path.join(root, name)
        with io.open(path, encoding="utf-8") as stream:
            text = stream.read()
        if OLD not in text:
            continue
        with io.open(path, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(text.replace(OLD, NEW))
        changed.append(os.path.relpath(path, HERE))

print("the changed files = %d" % len(changed))
for name in sorted(changed):
    print("  %s" % name)
