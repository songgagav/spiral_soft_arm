import sys, math, json
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0,".")
from v29_arm import solve
lay=solve(verbose=False)
d=json.load(open("_v29_cad.json",encoding="utf-8"))
bad=[]
for m in d["drums"]:
    u=lay.unit(m["j"])
    blen=m["bbox_x"][1]-m["bbox_x"][0]
    if abs(blen-u.length)>1e-6:
        bad.append((m["j"], u.length, blen, u.stations()))
print("the mismatching drums:", len(bad))
for j,L,bl,st in bad[:4]:
    print("  j=%2d  the layout's L=%.6f  the built's L=%.6f  (diff %+.6f)" % (j,L,bl,bl-L))
    print("     the stations:", ["%.4f"%v for v in st])
print()
u=lay.unit(0)
print("unit 0: L=%.6f cut_lo=%.6f cone_a=%.6f cone_b=%.6f cone_c=%.6f" % (u.length,u.cut_lo,u.cone_a,u.cone_b,u.cone_c))
print("  the stations:", ["%.6f"%v for v in u.stations()])
print("  outer_radius(0)=%.6f  outer_radius(L)=%.6f  r_bore=%.6f" % (u.outer_radius(0), u.outer_radius(u.length), u.r_bore))
