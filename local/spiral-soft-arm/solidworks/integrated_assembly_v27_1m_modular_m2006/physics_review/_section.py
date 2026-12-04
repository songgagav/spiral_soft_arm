import struct, sys, math
import numpy as np
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from PIL import Image
from scipy.spatial import cKDTree
from collections import Counter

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

def section_x(pts, x0, halfwidth=0.03):
    cy=ay+by*x0; cz=az+bz*x0
    d=np.hypot(pts[:,1]-cy, pts[:,2]-cz)
    sel=d<halfwidth
    if sel.sum()<3: return None
    th=np.degrees(np.arctan2(pts[sel,2]-cz, pts[sel,1]-cy))%360
    rr=d[sel]
    o=np.argsort(th)
    return th[o], rr[o]

def plot_section(sel, name, xs, scale=14):
    W=1000; H=1000
    img=Image.new("L",(W,H),255)
    px=img.load()
    for x0 in xs:
        pts=V[sel]
        s=section_x(pts,x0)
        if s is None: continue
        th,rr=s
        for t,r in zip(th,rr):
            X=int(W/2 + r*math.cos(math.radians(t))*scale)
            Y=int(H/2 - r*math.sin(math.radians(t))*scale)
            if 0<=X<W and 0<=Y<H:
                px[X,Y]=0
    img.save(name)
    print("written",name)

# the tip unit
u=byx[1]
pts=V[parts[u]]
x0,x1=pts[:,0].min(),pts[:,0].max()
print("the tip unit: x %.3f..%.3f" % (x0,x1))
xs=[x0+0.03, x0+0.4, x0+(x1-x0)*0.3, x0+(x1-x0)*0.5, x0+(x1-x0)*0.8, x1-0.3]
plot_section(parts[u], "_sec_unit_tip.png", xs)

# the big unit
u=byx[-2]
pts=V[parts[u]]
x0,x1=pts[:,0].min(),pts[:,0].max()
print("the big unit: x %.3f..%.3f" % (x0,x1))
xs=[x0+0.05, x0+(x1-x0)*0.25, x0+(x1-x0)*0.5, x0+(x1-x0)*0.75, x1-0.05]
plot_section(parts[u], "_sec_unit_big.png", xs, scale=10)

# the core
full=byx[0]
pts=V[parts[full]]
x0,x1=pts[:,0].min(),pts[:,0].max()
print("the core: x %.3f..%.3f" % (x0,x1))
xs=[x0+1, x0+(x1-x0)*0.25, x0+(x1-x0)*0.5, x0+(x1-x0)*0.75, x1-1]
plot_section(parts[full], "_sec_core.png", xs, scale=10)
