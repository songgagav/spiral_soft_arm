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

def render(T, eye_dir, W=900, H=700, up=(0,0,1)):
    n=len(T)
    P=T.reshape(-1,3)
    d=np.array(eye_dir,float); d/=np.linalg.norm(d)
    upv=np.array(up,float)
    if np.linalg.norm(np.cross(d,upv))<1e-9: upv=np.array([0,1,0],float)
    r=np.cross(d,upv); r/=np.linalg.norm(r); u=np.cross(r,d)
    X=P@r; Y=P@u
    px=((X-X.min())/max(X.max()-X.min(),1e-9)*(W-1)).astype(int)
    py=((1-(Y-Y.min())/max(Y.max()-Y.min(),1e-9))*(H-1)).astype(int)
    img=np.full((H,W),1.0); zb=np.full((H,W),1e18)
    tri=T.reshape(-1,3); Zt=tri[:,2]
    for i in range(n):
        a,b,c=int(px[i*3]),int(px[i*3+1]),int(px[i*3+2])
        ay,by,cy=int(py[i*3]),int(py[i*3+1]),int(py[i*3+2])
        az,bz,cz=Zt[i*3],Zt[i*3+1],Zt[i*3+2]
        if (b-a)*(cy-ay)-(by-ay)*(c-a)<=0: continue
        xmin=max(min(a,b,c),0); xmax=min(max(a,b,c),W-1)
        ymin=max(min(ay,by,cy),0); ymax=min(max(ay,by,cy),H-1)
        if xmax<xmin or ymax<ymin: continue
        for yy in range(ymin,ymax+1):
            for xx in range(xmin,xmax+1):
                d0=(b-a)*(yy-ay)-(by-ay)*(xx-a)
                d1=(c-b)*(yy-by)-(cy-by)*(xx-b)
                d2=(a-c)*(yy-cy)-(ay-cy)*(xx-c)
                if d0<0 or d1<0 or d2<0: continue
                s=d0+d1+d2
                if s<=0: continue
                z=(az*d1+bz*d2+cz*d0)/s
                if z<zb[yy,xx]: zb[yy,xx]=z; img[yy,xx]=0.15
    return img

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
parts={}
for r in comp:
    sel=np.array([find(i)==r for i in range(N)])
    parts[r]=sel
byx={}
for r,sel in parts.items():
    byx[V[sel][:,0].min()]=r
keys=sorted(byx)

# part 0 = the one spanning the whole length
full=min(parts, key=lambda r: V[parts[r]][:,0].min())
sel_full=parts[full]
mask=np.zeros(len(T),bool)
for i,t in enumerate(T):
    idx=[vid[(round(q[0],6),round(q[1],6),round(q[2],6))] for q in t]
    if all(sel_full[i2] for i2 in idx): mask[i]=True
img=render(T[mask],(0,1,0),1000,300)
Image.fromarray((img*255).astype(np.uint8)).save("_part_core_side.png")
img=render(T[mask],(0.3,1,0.2),700,700)
Image.fromarray((img*255).astype(np.uint8)).save("_part_core_iso.png")
print("core side+iso written")

# one unit (the tip unit) and a big unit
for name,key in (("unit_tip",keys[1]),("unit_big",keys[-2])):
    r=byx[key]; sel=parts[r]
    m=np.zeros(len(T),bool)
    for i,t in enumerate(T):
        idx=[vid[(round(q[0],6),round(q[1],6),round(q[2],6))] for q in t]
        if all(sel[i2] for i2 in idx): m[i]=True
    Image.fromarray((render(T[m],(0,1,0),1000,700)*255).astype(np.uint8)).save("_part_%s_side.png"%name)
    Image.fromarray((render(T[m],(0.3,1,0.2),700,700)*255).astype(np.uint8)).save("_part_%s_iso.png"%name)
    print(name,"written  x %.3f..%.3f"%(V[sel][:,0].min(), V[sel][:,0].max()))
