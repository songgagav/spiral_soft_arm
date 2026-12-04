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

core=parts[byx[0]]; cp=V[core]; cr=rad(cp)
x0,x1=cp[:,0].min(),cp[:,0].max()
NB=60
b=np.clip(((cp[:,0]-x0)/(x1-x0)*(NB-1)).astype(int),0,NB-1)
med=np.full(NB,np.nan); cnt=np.zeros(NB)
for i in range(NB):
    s=cr[b==i]
    if len(s)>2: med[i]=np.median(s); cnt[i]=len(s)
print("the CORE's radius vs x (the median of each bin):")
for i in range(NB):
    if cnt[i]>2: print("   x=%9.3f  r=%8.4f  n=%5d" % (x0+(i+0.5)*(x1-x0)/NB, med[i], cnt[i]))

print()
print("the units: L, r_max, r_min(bore), the gap to the previous unit")
prev=None
for k,r in enumerate(byx[1:],1):
    p=V[parts[r]]; rr=rad(p)
    a=p[:,0].min(); bmax=p[:,0].max()
    L=bmax-a
    gap = (a-prev) if prev is not None else 0.0
    print("  unit %2d: x %9.3f..%9.3f  L=%7.3f  gap=%6.3f  r_max=%7.3f  bore=%6.3f"
          % (k,a,bmax,L,gap,rr.max(), np.percentile(rr,1)))
    prev=bmax
