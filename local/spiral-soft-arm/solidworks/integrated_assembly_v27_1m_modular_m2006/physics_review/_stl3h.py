import struct, sys, math
import numpy as np
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

def read_stl(path):
    with open(path,"rb") as f: data=f.read()
    n=struct.unpack("<I",data[80:84])[0]; out=np.empty((n,3,3)); off=84
    for i in range(n):
        v=struct.unpack("<12f",data[off:off+48]); off+=50
        out[i]=((v[3],v[4],v[5]),(v[6],v[7],v[8]),(v[9],v[10],v[11]))
    return out

P=r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/打印模型/三缆软体臂_拓展模型.STL"
T=read_stl(P); V=T.reshape(-1,3)
x0,x1=V[:,0].min(),V[:,0].max()
ay,by=-80.35451,-0.000162; az,bz=963.66966,0.000123
cx=V[:,1]-(ay+by*V[:,0]); cy=V[:,2]-(az+bz*V[:,0])
r=np.hypot(cx,cy); th=np.degrees(np.arctan2(cy,cx))%360

# ---- the joints: x positions where r_max is at a local sharp minimum ----
NB=3000
bi=np.clip(((V[:,0]-x0)/(x1-x0)*(NB-1)).astype(int),0,NB-1)
rmax=np.zeros(NB); cnt=np.zeros(NB)
np.maximum.at(rmax,bi,r); np.add.at(cnt,bi,1)
xc=x0+(np.arange(NB)+0.5)*(x1-x0)/NB
# a joint = a bin with a small r_max but with material on both sides
joints=[]
for i in range(2,NB-2):
    if cnt[i]>0 and cnt[i+1]>0 and cnt[i-1]>0 and rmax[i]<rmax[i-1] and rmax[i]<rmax[i+1]:
        joints.append(xc[i])
merged=[]
for x in joints:
    if merged and x-merged[-1]<2.0: continue
    merged.append(x)
print("the joint planes: %d  from %.3f to %.3f" % (len(merged), merged[0], merged[-1]))
d=np.diff(merged)
print("the spacing: %.4f .. %.4f  mean %.4f" % (d.min(), d.max(), d.mean()))
print("the first 12:", ["%.3f"%x for x in merged[:12]])

# ---- cross-sections ----
def section(xc0, nb=180):
    sel=np.abs(V[:,0]-xc0)<0.02
    if sel.sum()<4: return None
    rr=r[sel]; tt=th[sel]
    o=np.argsort(tt)
    return tt[o], rr[o]

fig,axs=plt.subplots(2,4,figsize=(20,10))
tests=[merged[0]+0.25, merged[0]+1.2, merged[1]-1.2, merged[1]-0.25,
       merged[len(merged)//2]+0.3, merged[len(merged)//2]+1.5, merged[-2]-1.5, merged[-2]-0.3]
for ax,x0t in zip(axs.ravel(),tests):
    s=section(x0t)
    if s is None: ax.set_title("x=%.2f (empty)"%x0t); continue
    tt,rr=s
    ax.plot(tt,rr,".",ms=1.5)
    ax.set_title("x = %.3f"%x0t); ax.grid(True)
    ax.set_xlim(0,360); ax.set_ylim(0, max(rr.max()*1.1,1))
plt.tight_layout(); plt.savefig("_stl3_sections.png",dpi=100)
print("written _stl3_sections.png")

# ---- how many separate solids? weld with a 0.05 mm tolerance ----
from collections import defaultdict
key=lambda p:(round(p[0]/0.05), round(p[1]/0.05), round(p[2]/0.05))
vid={}; 
for p in V:
    k=key(p)
    if k not in vid: vid[k]=len(vid)
parent=list(range(len(vid)))
def find(a):
    while parent[a]!=a: parent[a]=parent[parent[a]]; a=parent[a]
    return a
def union(a,b):
    ra,rb=find(a),find(b)
    if ra!=rb: parent[rb]=ra
for t in T:
    a,b,c=(vid[key(t[0])],vid[key(t[1])],vid[key(t[2])])
    union(a,b); union(b,c)
from collections import Counter
cnt=Counter(find(i) for i in range(len(vid)))
print()
print("the connected components (welded at 0.05 mm): %d" % len(cnt))
for rsz,c in cnt.most_common(8):
    pts=[list(vid.keys())[i] for i in range(len(vid)) if find(i)==rsz]
    xs=[p[0]*0.05 for p in pts]
    print("   size %6d  x %.2f .. %.2f  (n=%d)" % (c, min(xs), max(xs), len(pts)))
