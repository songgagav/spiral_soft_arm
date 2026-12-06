import struct, sys, math
import numpy as np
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
x0,x1=V[:,0].min(),V[:,0].max()
ay,by=-80.35451,-0.000162; az,bz=963.66966,0.000123
r=np.hypot(V[:,1]-(ay+by*V[:,0]), V[:,2]-(az+bz*V[:,0]))

# --- for every x bin, the max radius (the silhouette) ---
NB=20000
bi=np.clip(((V[:,0]-x0)/(x1-x0)*(NB-1)).astype(int),0,NB-1)
rmax=np.zeros(NB); cnt=np.zeros(NB)
np.maximum.at(rmax,bi,r); np.add.at(cnt,bi,1)
xc=x0+(np.arange(NB)+0.5)*(x1-x0)/NB

# --- a neck = a local minimum of the silhouette with material either side ---
cand=[]
for i in range(3,NB-3):
    if cnt[i] and cnt[i+1] and cnt[i-1]:
        if rmax[i]<=rmax[i-1] and rmax[i]<=rmax[i+1] and rmax[i]<0.35*max(rmax[max(0,i-60)],rmax[min(NB-1,i+60)]):
            cand.append(i)
# cluster
groups=[]
for i in cand:
    if groups and i-groups[-1][-1]<=40: groups[-1].append(i)
    else: groups.append([i])
necks=[]
for g in groups:
    i=min(g, key=lambda j: rmax[j])
    necks.append((xc[i], rmax[i]))
print("the necks: %d" % len(necks))
print("   x            r_neck")
for x,rr in necks: print("%10.3f  %8.4f" % (x,rr))

xs=np.array([n[0] for n in necks]); rs=np.array([n[1] for n in necks])
# --- fit gamma from the neck spacing ---
d=np.diff(xs)
print()
print("the spacing: %s" % " ".join("%.3f"%v for v in d))
print("the ratio of consecutive spacings: %s" % " ".join("%.5f"%(d[i+1]/d[i]) for i in range(len(d)-1)))
lg=np.log(d[:-1]); lgt=np.log(d[1:])
g_fit=np.exp(np.polyfit(lg,lgt,1)[0])
print("gamma from the spacing fit: %.6f" % g_fit)
# gamma from the neck radii
gr=np.exp(np.polyfit(np.log(xs[:-1]), np.log(rs[:-1]),1)[0])
print("gamma from the neck radii: %.6f" % gr)
print()
print("the paper's 1 m arm: gamma = 24^(1/41) = %.9f" % (24**(1/41)))
