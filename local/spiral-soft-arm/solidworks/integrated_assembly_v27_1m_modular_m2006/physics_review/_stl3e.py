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
xs=[q[0] for q in allv]; x0,x1=min(xs),max(xs)
ay,by=-80.35451,-0.000162; az,bz=963.66966,0.000123

N=1200
buckets=defaultdict(list)
for t in tris:
    for q in t: buckets[min(N-1,int((q[0]-x0)/(x1-x0)*N))].append(q)

rows=[]
for i in range(N):
    pts=buckets.get(i,[])
    if len(pts)<3: continue
    rr=sorted(math.hypot(q[1]-(ay+by*q[0]), q[2]-(az+bz*q[0])) for q in pts)
    rows.append((x0+(i+0.5)*(x1-x0)/N, len(pts), rr[-1], rr[-2], rr[len(rr)//2], rr[0]))

print("  x        n     r_out   r_out2   r_med   r_min")
for r in rows[::8]:
    print("%8.3f %6d %8.3f %8.3f %8.3f %8.3f" % r)

# where does the section become "full disc" (r_min>0) vs "annulus" (r_min~0)?
print()
print("the sections with r_min>0.5 (a solid disc, no bore):")
for r in rows:
    if r[5] > 0.5:
        print("   x=%8.3f n=%5d r_out=%7.3f r_min=%6.3f" % (r[0],r[1],r[2],r[5]))
