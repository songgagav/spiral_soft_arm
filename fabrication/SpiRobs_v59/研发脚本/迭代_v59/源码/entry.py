from order import *
from numba import njit
from functools import lru_cache
@lru_cache(maxsize=536)
def mesh(cfg,k):
 with np.load(MDIR/cfg/(k+'.npz')) as f:return f['x'].astype(float),f['f']
@njit(cache=True)
def grid(v,f,w,h,factor):
 z=np.full((h,w),-1.e6,np.float32)
 for j in range(len(f)):
  x0,y0,z0=v[f[j,0]];x1,y1,z1=v[f[j,1]];x2,y2,z2=v[f[j,2]]
  det=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
  if abs(det)<1.e-9:continue
  for iy in range(max(0,int(min(y0,y1,y2))),min(h,int(max(y0,y1,y2))+1)):
   for ix in range(max(0,int(min(x0,x1,x2))),min(w,int(max(x0,x1,x2))+1)):
    a=((y1-y2)*(ix+.5-x2)+(x2-x1)*(iy+.5-y2))/det
    b=((y2-y0)*(ix+.5-x2)+(x0-x2)*(iy+.5-y2))/det
    if a<0 or b<0 or a+b>1:continue
    d=(a*z0+b*z1+(1-a-b)*z2)*factor
    if d>z[iy,ix]:z[iy,ix]=d
 return z
def ortho(u):
 z=np.array(u,dtype=float);z/=np.linalg.norm(z)
 y=np.cross(z,[1.,0,0] if abs(z[0])<.9 else [0.,1,0]);y/=np.linalg.norm(y)
 x=np.cross(y,z)
 return np.stack([x,y,z],axis=1)
def blockages(model,moving,stationary,u,coarse=.1):
 basis=ortho(u)
 v,f=model(moving);a=v@basis
 lo=a.min(axis=0);hi=a.max(axis=0)
 pitch=max(coarse,min(.16,max(hi[:2]-lo[:2])/2600))
 xy=lo[:2]-pitch*.23;a[:,:2]=(a[:,:2]-xy)/pitch
 w,h=np.ceil((hi[:2]-xy)/pitch).astype(int)
 z=None;hits=[]
 for k in stationary:
  if k.startswith('continuous_tendon'):continue
  r,t=model(k);v=r@basis
  vmin=v.min(axis=0);vmax=v.max(axis=0)
  if vmin[2]>=hi[2]-.013 or np.any(vmin[:2]>hi[:2]-.0001) or np.any(vmax[:2]<lo[:2]+.0001):continue
  if z is None:z=grid(a,f,w,h,1.)
  v[:,:2]=(v[:,:2]-xy)/pitch
  sx,sy=np.maximum(0,np.floor((vmin[:2]-xy)/pitch).astype(int))
  ex,ey=np.minimum([w,h],np.ceil((vmax[:2]-xy)/pitch).astype(int))
  v[:,:2]-=[sx,sy]
  m=grid(v,t,ex-sx,ey-sy,-1.)
  val=z[sy:ey,sx:ex]+m
  peak=val.max()
  if peak<=.03:continue
  i,j=np.unravel_index(np.argmax(val),val.shape)
  x,y=xy+(np.array([sx+j,sy+i])+.5)*pitch
  p=np.array([x,y,z[sy+i,sx+j]])@basis.T
  q=np.array([x,y,-m[i,j]])@basis.T
  hits.append(dict(obstacle=k,d=round(float(peak),3),area=round(float(np.sum(val>.03)*pitch**2),3),here=p.round(3).tolist(),there=q.round(3).tolist(),pitch=round(float(pitch),3)))
 return hits
def check(cfg):
 rows=build(cfg);test={}
 for r in rows:
  if r['mode'] in ('bench','tendon'):continue
  h={};test[r['code']]=h
  for k in r['now']:
   axis=r['axes'][k]
   shift=np.zeros(3)
   if r['code']=='B07':
    a=np.deg2rad(120*(int(k[-2:])-1));shift=[.50*np.sin(a),-.50*np.cos(a),0]
   if r['code']=='A06':shift=np.array(axis)*-12;axis=[0,0,1]
   def mm(n):
    x,t=mesh(cfg,n);return (x+shift if n==k else x),t
   impacts=blockages(mm,k,r['prev'],axis,.095 if k.startswith(('frame','v24_central','arm_module','fixed_cover','motor_plate','fixed_root')) else .056)
   h[k]=impacts
   if impacts:debug(cfg,r['code'],k,' '.join(f"{i['obstacle']}({i['d']},{i['area']})" for i in impacts))
  write(LOG/(cfg+'逐步进场投影.json'),test)
 debug(cfg,len(test),sum(1 for h in test.values() if any(h.values())))
if __name__=='__main__':
 for cfg in CONFIGS:check(cfg)
