import struct, sys, math
import numpy as np
from scipy.spatial import cKDTree
from collections import Counter
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from PIL import Image, ImageDraw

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

def section_pts(tris, x0):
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

def draw(name, tris, x0, scale, W=1100, H=1100):
    img=Image.new("RGB",(W,H),(255,255,255)); dr=ImageDraw.Draw(img)
    a=section_pts(tris,x0)
    if len(a)==0: return
    r=np.hypot(a[:,0],a[:,1]); th=np.degrees(np.arctan2(a[:,1],a[:,0]))%360
    for rr,tt in zip(r,th):
        X=int(W/2+rr*math.cos(math.radians(tt))*scale); Y=int(H/2-rr*math.sin(math.radians(tt))*scale)
        if 0<=X<W and 0<=Y<H: dr.point((X,Y),fill=(0,0,0))
    # the bore circle
    dr.ellipse([W/2-1.7*scale,H/2-1.7*scale,W/2+1.7*scale,H/2+1.7*scale], outline=(200,0,0))
    img.save(name); print("written",name,"x=%.3f r_max=%.3f"%(x0,r.max()))

tr=tri_of(parts[byx[19]])
tx=tr.reshape(-1,3)[:,0]
draw("_secA.png", tr, tx.min()+(tx.max()-tx.min())*0.40, 55)
draw("_secB.png", tr, tx.min()+(tx.max()-tx.min())*0.55, 55)
tr2=tri_of(parts[byx[10]])
tx2=tr2.reshape(-1,3)[:,0]
draw("_secC.png", tr2, tx2.min()+(tx2.max()-tx2.min())*0.45, 85)
