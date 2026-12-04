import struct, sys, math
import numpy as np
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import matplotlib
matplotlib.use("Agg")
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
r=np.hypot(V[:,1]-(ay+by*V[:,0]), V[:,2]-(az+bz*V[:,0]))

# --- the silhouette: r_max in fine x bins ---
NB=4000
bi=np.clip(((V[:,0]-x0)/(x1-x0)*(NB-1)).astype(int),0,NB-1)
rmax=np.zeros(NB); cnt=np.zeros(NB)
np.maximum.at(rmax,bi,r); np.add.at(cnt,bi,1)
xc=x0+(np.arange(NB)+0.5)*(x1-x0)/NB

# --- find the joint minima: r_max dips sharply ---
mins=[]
i=1
while i<NB-1:
    if rmax[i]>0 and rmax[i]<=rmax[i-1] and rmax[i]<=rmax[i+1] and cnt[i]>2:
        # extend the local minimum
        lo=i
        while lo>0 and rmax[lo-1]<=rmax[lo]: lo-=1
        hi=i
        while hi<NB-1 and rmax[hi+1]<=rmax[hi]: hi+=1
        mins.append((xc[lo], rmax[lo], rmax[hi], cnt[lo]))
        i=hi+1
    else: i+=1
# merge
merged=[]
for m in mins:
    if merged and m[0]-merged[-1][0] < 2.0:
        if m[1]<merged[-1][1]: merged[-1]=m
    else: merged.append(list(m) if False else (m[0],m[1],m[2],m[3]))
print("the joint minima (%d):" % len(merged))
prevx=None
for x,rl,rh,c in merged:
    print("  x=%9.3f  r_min=%6.3f  r_flank=%7.3f  n=%d" % (x,rl,rh,c))

# the unit boundaries are midway between the minima
bnd=[0.5*(merged[k][0]+merged[k+1][0]) for k in range(len(merged)-1)]

# --- the outer radius at the unit's mid ---
print()
print("the units (between the joint minima):")
for k in range(len(merged)):
    a=merged[k][0]; b=merged[k+1][0] if k+1<len(merged) else x1
    if b-a < 1.0: continue
    mid=0.5*(a+b); sel=(xc> a+0.15*(b-a))&(xc<b-0.15*(b-a))
    rr=rmax[sel]
    print("  unit %2d: x %9.3f..%9.3f  L=%7.3f  r_max=%7.3f  r_at_joint=%.3f"
          % (k, a, b, b-a, rr.max() if len(rr) else 0, merged[k][1]))

# --- the radial profile at a few stations ---
fig,axs=plt.subplots(2,1,figsize=(16,10))
axs[0].plot(xc,rmax,lw=0.8)
axs[0].set_yscale("log"); axs[0].grid(True,which="both")
axs[0].set_xlabel("x (mm)"); axs[0].set_ylabel("r_max (mm)")
axs[0].set_title("the 3-cable arm: the outer silhouette")
for x,rl,rh,c in merged: axs[0].axvline(x,color="r",lw=0.4,alpha=0.5)
plt.savefig("_stl3_silhouette.png",dpi=110)
print("written _stl3_silhouette.png")
