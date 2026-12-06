import struct, sys, math
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from collections import defaultdict

def read_stl(path):
    with open(path, "rb") as f: data=f.read()
    n = struct.unpack("<I", data[80:84])[0]
    tris=[]; off=84
    for i in range(n):
        v = struct.unpack("<12f", data[off:off+48])
        tris.append(((v[3],v[4],v[5]),(v[6],v[7],v[8]),(v[9],v[10],v[11])))
        off+=50
    return tris

P=r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/打印模型/三缆软体臂_拓展模型.STL"
tris = read_stl(P)
allv=[q for t in tris for q in t]
xs=[q[0] for q in allv]; ys=[q[1] for q in allv]; zs=[q[2] for q in allv]
print("triangles:", len(tris))
print("x: %.3f .. %.3f" % (min(xs),max(xs)))
print("y: %.3f .. %.3f" % (min(ys),max(ys)))
print("z: %.3f .. %.3f" % (min(zs),max(zs)))

# The arm's axis: fit a line? Use the fact that x is the axial direction
# (the STL spans 231 in x, 28-31 in y/z) -> the axis is ~ along x.
# Find, for each x slice, the max radius from the axis (assumed y=z=c).
cy=sum(ys)/len(ys); cz=sum(zs)/len(zs)
print("the centroid y,z: %.3f %.3f" % (cy,cz))

# slice by x, compute the max radius and the min radius (the bore)
NB=120
x0,x1=min(xs),max(xs)
slices=defaultdict(list)
for t in tris:
    for q in t:
        slices[min(NB-1,int((q[0]-x0)/(x1-x0)*NB))].append(q)
print()
print(" x_mid   r_max   r_min_in_section   n")
rows=[]
for i in range(NB):
    pts=slices.get(i,[])
    if len(pts)<4: continue
    rr=[math.hypot(q[1]-cy,q[2]-cz) for q in pts]
    rows.append((x0+(i+0.5)*(x1-x0)/NB, max(rr), min(rr), len(pts)))
for k in range(0,len(rows), max(1,len(rows)//24)):
    xm,rmax,rmin,n = rows[k]
    print("%8.3f %8.3f %8.3f %6d" % (xm,rmax,rmin,n))
