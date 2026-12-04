import struct, sys, math
import numpy as np
from scipy.spatial import cKDTree
from collections import Counter
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from PIL import Image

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
print("the core: x %.3f..%.3f, %d verts" % (x0,x1,len(cp)))
NB=120
b=np.clip(((cp[:,0]-x0)/(x1-x0)*(NB-1)).astype(int),0,NB-1)
print("  x         r_min     r_max     r_med     n")
for i in range(NB):
    s=cr[b==i]
    if len(s)>1:
        print("%9.3f %8.4f %8.4f %8.4f %5d" % (x0+(i+0.5)*(x1-x0)/NB, s.min(), s.max(), np.median(s), len(s)))
