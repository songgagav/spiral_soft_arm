import struct, sys, math
import numpy as np
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from PIL import Image

def read_stl(path):
    with open(path,"rb") as f: data=f.read()
    n=struct.unpack("<I",data[80:84])[0]; out=np.empty((n,3,3)); off=84
    for i in range(n):
        v=struct.unpack("<12f",data[off:off+48]); off+=50
        out[i]=((v[3],v[4],v[5]),(v[6],v[7],v[8]),(v[9],v[10],v[11]))
    return out

def render(T, eye_dir, W=1500, H=700, up=(0,0,1)):
    n=len(T)
    P = T.reshape(-1,3).copy()
    # camera basis
    d = np.array(eye_dir,float); d/=np.linalg.norm(d)
    upv = np.array(up,float)
    r = np.cross(d,upv); r/=np.linalg.norm(r)
    u = np.cross(r,d)
    X = P@r; Y = P@u; Z = P@d
    sx = (X-X.min())/(X.max()-X.min()); sy=(Y-Y.min())/(Y.max()-Y.min())
    px = (sx*(W-1)).astype(int); py=((1-sy)*(H-1)).astype(int)
    img = np.full((H,W),1.0); zb=np.full((H,W),1e18)
    tri = T.reshape(-1,3)
    Zt=tri[:,2]
    for i in range(n):
        a,b,c = int(px[i*3]),int(px[i*3+1]),int(px[i*3+2])
        ay,by,cy = int(py[i*3]),int(py[i*3+1]),int(py[i*3+2])
        az,bz,cz = Zt[i*3],Zt[i*3+1],Zt[i*3+2]
        # backface cull by the signed area in screen space
        area = (b-a)*(cy-ay)-(by-ay)*(c-a)
        if area<=0: continue
        xmin=max(min(a,b,c),0); xmax=min(max(a,b,c),W-1)
        ymin=max(min(ay,by,cy),0); ymax=min(max(ay,by,cy),H-1)
        if xmax<xmin or ymax<ymin: continue
        for yy in range(ymin,ymax+1):
            for xx in range(xmin,xmax+1):
                d0=(b-a)*(yy-ay)-(by-ay)*(xx-a)
                d1=(c-b)*(yy-by)-(cy-by)*(xx-b)
                d2=(a-c)*(yy-cy)-(ay-cy)*(xx-c)
                if d0<0 or d1<0 or d2<0: continue
                w0=d1; w1=d2; w2=d0
                s=w0+w1+w2
                if s<=0: continue
                z=(az*w0+bz*w1+cz*w2)/s
                if z<zb[yy,xx]:
                    zb[yy,xx]=z; img[yy,xx]=0.15
    return img

P=r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/打印模型/三缆软体臂_拓展模型.STL"
T=read_stl(P)
print("rendering... %d tris" % len(T))
for name,d in (("side",(0,1,0)), ("top",(0,0,1)), ("iso",(0.6,1,0.6))):
    img = render(T, d)
    Image.fromarray((img*255).astype(np.uint8)).save("_stl3_%s.png"%name)
    print("  written _stl3_%s.png"%name)
