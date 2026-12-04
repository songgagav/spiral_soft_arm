import struct, sys, math, time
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
t0=time.time()
# weld with a 1e-4 mm tree
tree=cKDTree(V)
pairs=tree.query_pairs(r=1e-4, output_type="ndarray")
print("weld pairs:", len(pairs), "in %.1f s" % (time.time()-t0))
N=len(V); parent=np.arange(N)
def find(a):
    while parent[a]!=a:
        parent[a]=parent[parent[a]]; a=parent[a]
    return a
def union(a,b):
    ra,rb=find(a),find(b)
    if ra!=rb: parent[rb]=ra
for i,j in pairs: union(i,j)
for t in T:
    a,b,c=find(int(np.searchsorted(V[:,0],0))) if False else None,None,None
# union the triangle's own vertices (they must be connected by edges)
vid={}
for idx,p in enumerate(V):
    vid[(round(p[0],6),round(p[1],6),round(p[2],6))]=idx
for t in T:
    a,b,c=(vid[(round(q[0],6),round(q[1],6),round(q[2],6))] for q in t)
    union(find(a),find(b)); union(find(b),find(c))
comp=Counter(find(i) for i in range(N))
print("the components: %d" % len(comp))
np.save("_stl3_parent.npy", parent)
np.save("_stl3_V.npy", V)
roots=[r for r,c in comp.most_common(12)]
for r in roots:
    sel=np.array([find(i)==r for i in range(N)])
    pts=V[sel]
    print("  size %6d  x %9.3f .. %9.3f  (len %7.3f)  y %8.2f..%8.2f  z %9.2f..%9.2f"
          % (comp[r], pts[:,0].min(), pts[:,0].max(), pts[:,0].max()-pts[:,0].min(),
             pts[:,1].min(), pts[:,1].max(), pts[:,2].min(), pts[:,2].max()))
