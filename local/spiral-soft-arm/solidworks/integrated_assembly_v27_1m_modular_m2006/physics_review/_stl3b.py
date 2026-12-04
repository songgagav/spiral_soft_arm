import struct, sys, math
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from collections import defaultdict

def read_stl(path):
    with open(path,"rb") as f: data=f.read()
    n=struct.unpack("<I",data[80:84])[0]; tris=[]; off=84
    for i in range(n):
        v=struct.unpack("<12f",data[off:off+48])
        tris.append(((v[3],v[4],v[5]),(v[6],v[7],v[8]),(v[9],v[10],v[11]))); off+=50
    return tris

P=r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/打印模型/三缆软体臂_拓展模型.STL"
tris=read_stl(P)
allv=[q for t in tris for q in t]
xs=[q[0] for q in allv]
x0,x1=min(xs),max(xs)

# slice finely; per slice compute the centroid and the radial stats
N=460
buckets=defaultdict(list)
for t in tris:
    for q in t: buckets[min(N-1,int((q[0]-x0)/(x1-x0)*N))].append(q)

rows=[]
for i in range(N):
    pts=buckets.get(i,[])
    if len(pts)<6: continue
    cy=sum(q[1] for q in pts)/len(pts); cz=sum(q[2] for q in pts)/len(pts)
    rr=sorted(math.hypot(q[1]-cy,q[2]-cz) for q in pts)
    rows.append({"x":x0+(i+0.5)*(x1-x0)/N, "n":len(pts), "cy":cy,"cz":cz,
                 "rmax":rr[-1], "r90":rr[int(0.9*len(rr))], "rmin":rr[0],
                 "rmed":rr[len(rr)//2]})
print("slices:",len(rows))
print()
print("  x       n     rmax   r90    rmed   rmin")
for k in range(0,len(rows),max(1,len(rows)//40)):
    r=rows[k]
    print("%8.3f %6d %7.3f %6.3f %6.3f %6.3f" % (r["x"],r["n"],r["rmax"],r["r90"],r["rmed"],r["rmin"]))
