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
tree=cKDTree(V); pairs=tree.query_pairs(r=1e-4, output_type="ndarray")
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

ay,by=-80.35451,-0.000162; az,bz=963.66966,0.000123
def rad(pts):
    return np.hypot(pts[:,1]-(ay+by*pts[:,0]), pts[:,2]-(az+bz*pts[:,0]))

parts=[]
for r,c in comp.most_common():
    sel=np.array([find(i)==r for i in range(N)])
    pts=V[sel]
    parts.append({"n":c,"pts":pts,"x0":pts[:,0].min(),"x1":pts[:,0].max()})
parts.sort(key=lambda p:p["x0"])
print("the parts: %d" % len(parts))
for i,p in enumerate(parts):
    rr=rad(p["pts"])
    print("  part %2d: n=%6d  x %9.3f..%9.3f L=%7.3f  r_max=%7.3f  r_min=%7.3f"
          % (i,p["n"],p["x0"],p["x1"],p["x1"]-p["x0"],rr.max(),rr.min()))

# identify the core: the part spanning nearly the whole length
core = max(parts, key=lambda p:p["x1"]-p["x0"])
print()
print("the CORE: x %.3f..%.3f" % (core["x0"], core["x1"]))
cp=core["pts"]; cr=rad(cp)
NB=80
b=np.clip(((cp[:,0]-core["x0"])/(core["x1"]-core["x0"])*(NB-1)).astype(int),0,NB-1)
rmax=np.zeros(NB); cnt=np.zeros(NB)
np.maximum.at(rmax,b,cr); np.add.at(cnt,b,1)
xc=core["x0"]+(np.arange(NB)+0.5)*(core["x1"]-core["x0"])/NB
print("  the core's radius along its length:")
for i in range(NB):
    if cnt[i]: print("     x=%9.3f  r=%7.4f" % (xc[i], rmax[i]))
