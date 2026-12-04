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

# joint planes: x where the SECTION is a thin neck (r_max small) 
NB=2000
bi=np.clip(((V[:,0]-x0)/(x1-x0)*(NB-1)).astype(int),0,NB-1)
rmax=np.zeros(NB); cnt=np.zeros(NB)
np.maximum.at(rmax,bi,r); np.add.at(cnt,bi,1)
xc=x0+(np.arange(NB)+0.5)*(x1-x0)/NB
ok=cnt>=3
# smooth rmax with a running max over +-20 bins (~2.3mm) to ignore single-bin noise
k=20
rmx=np.array([rmax[max(0,i-k):i+k+1].max() for i in range(NB)])
joints=[]
for i in range(NB):
    if ok[i] and rmax[i] < 0.6*rmx[i] and rmax[i]>0:
        joints.append(xc[i])
m=[]
for x in joints:
    if m and x-m[-1]<2.5: continue
    m.append(x)
print("the neck planes: %d" % len(m))
if m:
    print("  from %.3f to %.3f" % (m[0], m[-1]))
    d=np.diff(m); print("  spacing %.3f .. %.3f mean %.3f" % (d.min(),d.max(),d.mean()))
    print("  ", ["%.3f"%x for x in m])
np.save("_stl3_joints.npy", np.array(m))
np.save("_stl3_axis.npy", np.array([ay,by,az,bz]))

fig,ax=plt.subplots(2,1,figsize=(16,9))
ax[0].plot(xc,rmax,lw=0.9,label="r_max per bin")
ax[0].plot(xc,rmx,lw=0.9,label="running max")
ax[0].set_yscale("log"); ax[0].grid(True,which="both"); ax[0].legend()
for x in m: ax[0].axvline(x,color="r",lw=0.5,alpha=0.6)
ax[0].set_title("the 3-cable arm's silhouette")
ax[1].plot(xc[np.argsort(r)], np.arange(len(r)), lw=0.9)
ax[1].set_xlabel("r"); ax[1].set_ylabel("x"); ax[1].grid(True)
plt.tight_layout(); plt.savefig("_stl3_sil2.png",dpi=100)
print("written _stl3_sil2.png")
