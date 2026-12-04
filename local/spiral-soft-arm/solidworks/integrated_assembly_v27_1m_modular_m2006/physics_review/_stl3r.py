import struct, sys, math
import numpy as np
from scipy.spatial import cKDTree
from collections import Counter
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def read_stl(path):
    with open(path,"rb") as f: data=f.read()
    n=struct.unpack("<I",data[80:84])[0]; out=np.empty((n,3,3)); off=84
    for i in range(n):
        v=struct.unpack("<12f",data[off:off+48]); off+=50
        out[i]=((v[3],v[4],v[5]),(v[6],v[7],v[8]),(v[9],v[10],v[11]))
    return out

P=r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/打印模型/三缆软体臂_拓展模型.STL"
T=read_stl(P); V=T.reshape(-1,3)
tree=cKDTree(V); pairs=tree.query_pairs(r=1e-4,output_type="ndarray")
N=len(V); parent=np.arange(N)
def find(a):
    while parent[a]!=a: parent[a]=parent[parent[a]]; a=parent[a]
    return a
def union(a,b):
    ra,rb=find(a),find(b)
    if ra!=rb: parent[rb]=ra
for i,j in pairs: union(i,j)
vid={}
for idx,p in enumerate(V): vid[(round(p[0],6),round(p[1],6),round(p[2],6))]=idx
for t in T:
    a,b,c=(vid[(round(q[0],6),round(q[1],6),round(q[2],6))] for q in t)
    union(find(a),find(b)); union(find(b),find(c))
comp=Counter(find(i) for i in range(N))
parts={r:np.array([find(i)==r for i in range(N)]) for r in comp}
byx=sorted(parts, key=lambda r: V[parts[r]][:,0].min())
ay,by=-80.35451,-0.000162; az,bz=963.66966,0.000123

def tri_of(comp):
    out=[]
    for t in T:
        ii=[vid[(round(q[0],6),round(q[1],6),round(q[2],6))] for q in t]
        if all(comp[i] for i in ii): out.append(t)
    return np.array(out)

def section(tris, x0):
    out=[]
    for t in tris:
        xs=t[:,0]
        for i in range(3):
            j=(i+1)%3
            if (xs[i]-x0)*(xs[j]-x0)<0:
                f=(x0-xs[i])/(xs[j]-xs[i]); p=t[i]+f*(t[j]-t[i])
                out.append((p[1]-(ay+by*x0), p[2]-(az+bz*x0)))
            elif abs(xs[i]-x0)<1e-9:
                p=t[i]; out.append((p[1]-(ay+by*x0), p[2]-(az+bz*x0)))
    if not out: return np.array([])
    a=np.array(out); return np.hypot(a[:,0],a[:,1])

for idx,name in ((1,"the tip unit"),(10,"the mid unit"),(19,"the big unit")):
    tr=tri_of(parts[byx[idx]])
    tx=tr.reshape(-1,3)[:,0]
    lo,hi=tx.min(),tx.max()
    print("%s: x %.3f..%.3f  (L=%.3f)" % (name, lo, hi, hi-lo))
    for f in (0.02,0.08,0.2,0.35,0.5,0.65,0.8,0.92,0.98):
        x0=lo+f*(hi-lo)
        r=np.sort(section(tr,x0))
        if len(r):
            print("   f=%.2f x=%9.3f  r_max=%8.4f r_90=%8.4f r_50=%8.4f r_10=%8.4f r_min=%8.4f n=%d"
                  % (f,x0,r[-1], r[int(.9*len(r))], np.median(r), r[int(.1*len(r))], r[0], len(r)))
    print()

# ---- the core law ----
ct=tri_of(parts[byx[0]]); cx=ct.reshape(-1,3)[:,0]
lo,hi=cx.min(),cx.max()
pts=[]
for f in np.linspace(0.03,0.99,40):
    x0=lo+f*(hi-lo)
    r=section(ct,x0)
    if len(r): pts.append((x0, np.median(r)))
pts=np.array(pts)
# fit r = m*(x+l_vtip)
from scipy.optimize import curve_fit
def f(x,m,lv): return m*(x+lv)
popt,_=curve_fit(f, pts[:,0], pts[:,1], p0=[0.006,40])
res=f(pts[:,0],*popt)-pts[:,1]
print("the core's law r = m*(x+l_vtip):  m=%.7f  l_vtip=%.4f  (rms %.5f mm)"
      % (popt[0],popt[1], np.sqrt((res**2).mean())))
for x,rr in pts[::4]: print("   x=%9.3f  r=%8.4f" % (x,rr))
