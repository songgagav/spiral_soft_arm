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

def section_pts(tris,x0):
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
    return np.array(out)

for idx,label in ((19,"the big unit"),(10,"the mid unit")):
    tr=tri_of(parts[byx[idx]]); tx=tr.reshape(-1,3)[:,0]
    x0=tx.min()+(tx.max()-tx.min())*0.50
    a=section_pts(tr,x0)
    r=np.hypot(a[:,0],a[:,1]); th=np.degrees(np.arctan2(a[:,1],a[:,0]))%360
    NB=72
    b=np.clip((th/360*NB).astype(int),0,NB-1)
    rmax=np.zeros(NB); rmin=np.full(NB,1e9); cnt=np.zeros(NB)
    np.maximum.at(rmax,b,r); np.minimum.at(rmin,b,r); np.add.at(cnt,b,1)
    print("%s at x=%.3f" % (label,x0))
    print("   theta   r_max   r_min    n")
    for i in range(NB):
        if cnt[i]: print("   %5.1f %8.3f %8.3f %5d" % (i*5.0, rmax[i], rmin[i], cnt[i]))
    print()
