import struct, sys, math
import numpy as np
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

def read_stl(path):
    with open(path,"rb") as f: data=f.read()
    n=struct.unpack("<I",data[80:84])[0]; tris=[]; off=84
    for i in range(n):
        v=struct.unpack("<12f",data[off:off+48])
        tris.append(((v[3],v[4],v[5]),(v[6],v[7],v[8]),(v[9],v[10],v[11]))); off+=50
    return np.array(tris)  # (n,3,3)

P=r"E:/Spiral_Robots/参考文件/OpenSpiRobs/02_原始论文与打印模型/打印模型/三缆软体臂_拓展模型.STL"
T=read_stl(P)
V=T.reshape(-1,3)
x0,x1=V[:,0].min(), V[:,0].max()
ay,by=-80.35451,-0.000162; az,bz=963.66966,0.000123
r = np.hypot(V[:,1]-(ay+by*V[:,0]), V[:,2]-(az+bz*V[:,0]))

# ---- 1. the outer envelope r_max(x) ----
xi = np.linspace(x0,x1,2000)
idx = np.clip(((V[:,0]-x0)/(x1-x0)*1999).astype(int),0,1999)
rmax = np.full(2000,0.0); cnt=np.zeros(2000)
np.maximum.at(rmax, idx, r)
np.add.at(cnt, idx, 1)
sel = cnt>3
xs_=xi[sel]; rs=rmax[sel]
# smooth: take the running max over a window (the outer silhouette)
print("the outer envelope, sampled every 4 mm:")
for k in range(0,len(xs_), max(1,len(xs_)//40)):
    print("   x=%9.3f  r_out=%8.3f" % (xs_[k], rs[k]))

# ---- 2. find the unit boundaries: the local MINIMA of r_out ----
# (the units pinch to a smaller radius at the joint)
w=25
sm = np.array([rs[max(0,i-w):i+w+1].max() for i in range(len(rs))])
mins=[]
for i in range(3,len(rs)-3):
    if rs[i]<=rs[i-1] and rs[i]<=rs[i+1]:
        # local min of the outer envelope
        if rs[i] < sm[i]*0.999:
            mins.append((xs_[i], rs[i]))
# merge close ones
merged=[]
for x,rr in mins:
    if merged and x-merged[-1][0] < 3.0:
        if rr<merged[-1][1]: merged[-1]=(x,rr)
    else: merged.append((x,rr))
print()
print("the local minima of the outer envelope (%d):" % len(merged))
for x,rr in merged[:40]: print("   x=%9.3f  r=%8.3f" % (x,rr))
