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
r=np.hypot(V[:,1]-(ay+by*V[:,0]), V[:,2]-(az+bz*V[:,0]))

NB=20000
bi=np.clip(((V[:,0]-x0)/(x1-x0)*(NB-1)).astype(int),0,NB-1)
rmax=np.zeros(NB); cnt=np.zeros(NB); rmin=np.full(NB,1e9)
np.maximum.at(rmax,bi,r); np.add.at(cnt,bi,1); np.minimum.at(rmin,bi,r)
xc=x0+(np.arange(NB)+0.5)*(x1-x0)/NB
print("bins with material:", int((cnt>0).sum()), "of", NB)
print("the sample spacing: %.4f mm" % ((x1-x0)/(NB-1)))
# print the silhouette in a coarse table around the tip
print()
print("   x         r_max    r_min     n")
for i in range(0, 4000, 60):
    if cnt[i]: print("%10.4f %8.3f %8.3f %6d" % (xc[i], rmax[i], rmin[i], cnt[i]))
