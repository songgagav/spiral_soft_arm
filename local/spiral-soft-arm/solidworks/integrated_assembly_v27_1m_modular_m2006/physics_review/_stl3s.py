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
def rad(p): return np.hypot(p[:,1]-(ay+by*p[:,0]), p[:,2]-(az+bz*p[:,0]))

units=[]
prev=None
for k,r in enumerate(byx[1:],1):
    p=V[parts[r]]; rr=rad(p)
    a=p[:,0].min(); b=p[:,0].max()
    units.append({"k":k,"x0":a,"x1":b,"L":b-a,"gap":(a-prev) if prev is not None else 0.0,
                  "rmax":rr.max(),"bore":np.percentile(rr,1),
                  "mid":0.5*(a+b)})
    prev=b

print("=== THE AUTHOR'S OWN 1 m THREE-CABLE ARM (the tip quarter) ===")
print(" unit   x0       x1        L      gap   r_max   bore    L/prev   r_max/prev")
for i,u in enumerate(units):
    pr = units[i-1] if i>0 else None
    print("  %2d %9.3f %9.3f %7.3f %6.3f %7.3f %6.3f  %7.4f %8.4f"
          % (u["k"],u["x0"],u["x1"],u["L"],u["gap"],u["rmax"],u["bore"],
             (u["L"]/pr["L"] if pr else 0), (u["rmax"]/pr["rmax"] if pr else 0)))
Ls=np.array([u["L"] for u in units]); Rs=np.array([u["rmax"] for u in units])
print()
print("the length ratio (u_k/u_0):", " ".join("%.4f"%v for v in Ls[:6]))
print("the radius ratio (u_k/u_0):", " ".join("%.4f"%v for v in Rs[:6]))
g=np.exp(np.polyfit(np.log(Ls[:-1]),np.log(Ls[1:]),1)[0])
print("gamma from the lengths: %.6f" % g)
gr=np.exp(np.polyfit(np.log(Rs[:-1]),np.log(Rs[1:]),1)[0])
print("gamma from the radii:   %.6f" % gr)
print("gamma = 24^(1/41) = %.9f  (the 1 m robot's full-arm ratio)" % (24**(1/41)))
print("gamma = 1.0938^(1/...) hmm")
