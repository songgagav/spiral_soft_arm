from p0grid import *
from scipy.spatial import cKDTree
import heapq
@njit(cache=True)
def route(a,start,end,rad):
 shape=a.shape;X=shape[1]*shape[2];Y=shape[2];arr=a.ravel()
 s=start[0]*X+start[1]*Y+start[2];e=end[0]*X+end[1]*Y+end[2]
 dist={s:0.};prev={s:s};nodes=[(0.,0.,s)]
 while len(nodes):
  _,g,k=heapq.heappop(nodes)
  if g>dist[k]:continue
  if k==e:
   z=[e]
   while z[-1]!=s:z.append(prev[z[-1]])
   return z
  if len(dist)>750000:break
  i=k//X;j=k%X//Y;l=k%Y
  for u in (-1,0,1):
   for v in (-1,0,1):
    for w in (-1,0,1):
     ix=i+u;iy=j+v;iz=l+w
     if ix<1 or ix>=shape[0]-1 or iy<1 or iy>=shape[1]-1 or iz<2 or iz>=shape[2]-1:continue
     y=k+X*u+Y*v+w
     if arr[y]<rad:continue
     h=math.sqrt(u*u+v*v+w*w)
     d=g+h*(1+.50/(.35+arr[y]-rad))+(0. if y-k==k-prev[k] else .45)
     if d<dist.get(y,1e9):
      dist[y]=d;prev[y]=k
      heapq.heappush(nodes,(d+1.25*math.sqrt((ix-end[0])**2+(iy-end[1])**2+(iz-end[2])**2),d,y))
 return [s]
def turn(i,x):
 a=np.deg2rad(120*i);c=np.cos(a);s=np.sin(a)
 return np.array(x,float)@np.array([[c,s,0],[-s,c,0],[0,0,1]])
def reserve(a,path,r):
 lo=np.maximum(0,np.floor(path.min(0)-r-9-origin).astype(int));hi=np.minimum(a.shape,np.ceil(path.max(0)+r+9-origin).astype(int))
 sl=tuple(slice(i,j)for i,j in zip(lo,hi));q=a[sl]
 b=np.indices(q.shape).reshape(3,-1).T+lo+origin
 np.minimum(q,cKDTree(path).query(b,distance_upper_bound=r+9)[0].reshape(q.shape)-r,out=q)
def densify(p,dx=.5):
 d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
 return np.column_stack([np.interp(np.linspace(0,d[-1],int(d[-1]/dx)+2),d,x)for x in np.asarray(p).T])
def planw(cfg):
 a=field(cfg);big=cfg==CONFIGS[1];old=read(R/'复核_v53'/(cfg+'候选路径.json'));paths={}
 def add(k,p,r):
  v=densify(p);reserve(a,v,r);paths[k]=dict(radius=r,points=v.round(4).tolist())
 for k,d in old.items():
  if 'points'in d and not k.startswith(('电机','电调','CAN')):add(k,d['points'],d['radius'])
 for typ in ['相线','供电','CAN']:
  for i in range(3):
   k=typ+str(i+1);prefix='电调电源' if typ=='供电'else 'CAN'
   if typ=='相线':
    r=3.5 if big else 2.5
    way=turn(i,[[94,-66,-108],[90,-77,-108],[94,3,-122],[94,3,-113]] if big else [[97,-67,-83],[93,-75,-83],[78,-22,-88],[80,-15,-88]])
   else:
    power=typ=='供电';r=2.5 if power else 1.5
    start=([90,3,-39] if power else [89,11,-52]) if big else ([96,43,-87] if power else [113,39,-89])
    pts=turn(i,[start,[59,30,-73]if power else [55,38,-73]])
    way=np.vstack([pts,old[prefix+str(i+1)]['points'][-1]])
   indices=[]
   for x in way:
    o=np.rint(x-origin).astype(int);sl=tuple(slice(j-6,j+7)for j in o);cells=np.argwhere(a[sl]>=r+.82)+o-6
    if not len(cells):break
    indices.append(cells[np.argmin(np.linalg.norm(cells+origin-x,axis=1))])
   if len(indices)!=len(way):debug('blocked',cfg,k);continue
   raw=[]
   for x,y in zip(indices,indices[1:]):
    t=route(a,x,y,r+.82)
    if len(t)<2:break
    raw.extend((np.array(np.unravel_index(t[::-1],a.shape)).T+origin).tolist())
   if len(t)<2:debug('no path',cfg,k);continue
   q=densify(raw)
   for spread in [17,12,9,6,4,2,1]:
    v=nd.gaussian_filter1d(q,spread,axis=0,mode='nearest');v+=np.linspace(q[0]-v[0],q[-1]-v[-1],len(v))
    if nd.map_coordinates(a,(v-origin).T,order=1).min()>r+.45:break
   add(k,v,r);debug(cfg,k,round(len(v)*.5),spread,np.round(v[[0,-1]],1).tolist())
 write(P0/(cfg+'路径.json'),paths)
if __name__=='__main__':
 for cfg in CONFIGS:planw(cfg)
