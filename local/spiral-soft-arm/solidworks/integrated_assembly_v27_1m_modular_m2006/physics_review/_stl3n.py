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
parts=[]
for r,c in comp.items():
    sel=np.array([find(i)==r for i in range(N)])
    pts=V[sel]; parts.append({"pts":pts,"x0":pts[:,0].min(),"x1":pts[:,0].max()})
parts.sort(key=lambda p:p["x0"])

ay,by=-80.35451,-0.000162; az,bz=963.66966,0.000123
def rad(pts): return np.hypot(pts[:,1]-(ay+by*pts[:,0]), pts[:,2]-(az+bz*pts[:,0]))

def profile(pts, nbin=24, label=""):
    x0,x1=pts[:,0].min(),pts[:,0].max()
    r=rad(pts)
    b=np.clip(((pts[:,0]-x0)/max(x1-x0,1e-9)*(nbin-1)).astype(int),0,nbin-1)
    rmax=np.zeros(nbin); rmin=np.full(nbin,1e9); cnt=np.zeros(nbin)
    np.maximum.at(rmax,b,r); np.minimum.at(rmin,b,r); np.add.at(cnt,b,1)
    print("  %s: x %.3f..%.3f" % (label,x0,x1))
    for i in range(nbin):
        if cnt[i]:
            print("     x=%9.3f  r_max=%8.4f  r_min=%8.4f  n=%5d" % (x0+(i+0.5)*(x1-x0)/nbin, rmax[i], rmin[i], cnt[i]))

print("=== the CORE (part 0) ===")
profile(parts[0]["pts"], 26, "core")
print()
print("=== the tip unit (part 1) ===")
profile(parts[1]["pts"], 24, "unit1")
print()
print("=== the last unit (part 20) ===")
profile(parts[20]["pts"], 20, "unit20")
