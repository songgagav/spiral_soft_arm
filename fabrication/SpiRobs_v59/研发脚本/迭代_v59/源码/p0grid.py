from entry import mesh,MDIR
from geom import *
import scipy.ndimage as nd
from numba import njit
P0=D/'P0复查';P0.mkdir(exist_ok=True)
origin=np.array([-161.,-161.,-245.])
@njit(cache=True)
def paint(grid,v,f):
 for ids in f:
  a,b,c=v[ids[0]],v[ids[1]],v[ids[2]]
  if min(a[2],b[2],c[2])>grid.shape[2]:continue
  n=int(max(np.linalg.norm(a-b),np.linalg.norm(b-c),np.linalg.norm(c-a))*2.2)+1
  for i in range(n+1):
   for j in range(n-i+1):
    x=int(round(a[0]+(i*(b[0]-a[0])+j*(c[0]-a[0]))/n));y=int(round(a[1]+(i*(b[1]-a[1])+j*(c[1]-a[1]))/n));z=int(round(a[2]+(i*(b[2]-a[2])+j*(c[2]-a[2]))/n))
    if 0<=x<grid.shape[0] and 0<=y<grid.shape[1] and 0<=z<grid.shape[2]:grid[x,y,z]=False
def field(cfg):
 f=TMP/(cfg+('挡块障碍.npy'if cfg==CONFIGS[0] else '底出线障碍.npy'))
 if f.exists():return np.load(f)
 q=np.ones((323,323,238),bool)
 for k,d in read(MDIR/cfg/'index.json').items():
  if d['bbox'][2]>-7:continue
  x,t=mesh(cfg,k);paint(q,x-origin,t)
 a=nd.distance_transform_edt(q).astype('f')
 np.save(f,a);return a
if __name__=='__main__':
 for cfg in CONFIGS:
  a=field(cfg);debug(cfg,a.shape)
