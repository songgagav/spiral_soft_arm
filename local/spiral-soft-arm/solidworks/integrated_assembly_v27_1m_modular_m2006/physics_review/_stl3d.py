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

# ---- robust axis: total-least-squares on the OUTER envelope points ----
# candidate: points far from the crude centroid
cg=(sum(q[1] for q in allv)/len(allv), sum(q[2] for q in allv)/len(allv))
outer=[q for q in allv if math.hypot(q[1]-cg[0],q[2]-cg[1]) > 4.0]
# fit y = a + b*x , z = c + d*x  by least squares
def linfit(pts, i):
    n=len(pts); sx=sum(p[0] for p in pts); sy=sum(p[i] for p in pts)
    sxx=sum(p[0]*p[0] for p in pts); sxy=sum(p[0]*p[i] for p in pts)
    den=n*sxx-sx*sx
    b=(n*sxy-sx*sy)/den; a=(sy-b*sx)/n
    return a,b
ay,by=linfit(outer,1); az,bz=linfit(outer,2)
def axis_y(x): return ay+by*x
def axis_z(x): return az+bz*x
print("the axis: y = %.5f + %.6f*x ; z = %.5f + %.6f*x" % (ay,by,az,bz))

# ---- slice: the radial histogram of the OUTER profile, plus a bore check ----
N=1200
buckets=defaultdict(list)
for t in tris:
    for q in t: buckets[min(N-1,int((q[0]-x0)/(x1-x0)*N))].append(q)
prof=[]
for i in range(N):
    pts=buckets.get(i,[])
    if len(pts)<3: continue
    rr=sorted(math.hypot(q[1]-axis_y(q[0]), q[2]-axis_z(q[0])) for q in pts)
    prof.append((x0+(i+0.5)*(x1-x0)/N, len(pts), rr[-1], rr[-2], rr[len(rr)//2], rr[0]))
# print the outer profile every ~1mm
print()
print("   x       n     r_out    r_out2   r_med    r_min")
prev=None
for r in prof:
    if prev is not None and abs(r[0]-prev)>0.55:
        print("%8.3f %6d %8.3f %8.3f %8.3f %8.3f" % (r[0],r[1],r[2],r[3],r[4],r[5]))
        prev=r[0]
