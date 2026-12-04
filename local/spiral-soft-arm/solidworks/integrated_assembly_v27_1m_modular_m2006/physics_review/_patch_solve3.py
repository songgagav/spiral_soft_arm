import io

P = "v30_solve.py"
with io.open(P, encoding="utf-8", newline="") as f:
    s = f.read()

OLD = """    _hair = 0.001
    _n_tight = 0"""

NEW = """    # *** THE SHRINK MUST BE LARGER THAN THE TIGHTEST JOINT's ROOM. ***
    # *** The room is 0.2890 mm at the tightest joint, so a 0.001 mm
    # *** shrink leaves every joint feasible -- and the control finds
    # *** nothing. *** (The same trap as the feasibility module's
    # *** control: the control must push PAST the margin, not up to it.)
    _hair = _worst_left + 0.001
    _n_tight = 0"""

if OLD not in s:
    raise SystemExit("the hair is not there")
s = s.replace(OLD, NEW, 1)

with io.open(P, "w", encoding="utf-8", newline="") as f:
    f.write(s)
print("ok")
