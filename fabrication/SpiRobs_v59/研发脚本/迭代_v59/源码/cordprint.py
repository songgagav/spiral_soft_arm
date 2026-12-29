from entry import mesh,MDIR
from printaudit import path_map
from toolpaths import val,plates,dest
from geom import *
from numba import njit
from scipy.spatial import cKDTree
from functools import lru_cache
@njit(cache=True,boundscheck=True)
def extrusion(a):
 j=0;z=0.;x=0.;y=0.;e=0.;l=0;typ=0;th=.20;width=.45
 res=np.empty((len(a)//14,9),np.float32);n=0
 while j<a.size-16:
  k=j
  while j<a.size and a[j]!=10:j+=1
  r=j;j+=1
  if a[k]==59:
   if a[k+1]==76 and a[k+2]==65 and a[k+3]==89:l+=1
   if a[k+1]==72 and a[k+2]==69:th,_=val(a,k+8)
   if a[k+1]==87 and a[k+2]==73:width,_=val(a,k+7)
   if a[k+1]==84 and a[k+2]==89 and a[k+3]==80:
    t=a[k+6];typ=0
    if t==83 and a[k+7]==117:typ=1
    if t==83 and a[k+7]==107:typ=2
    if t==66:typ=3
    if t==79:typ=4
   continue
  if a[k]!=71:continue
  if a[k+1]==57 and a[k+2]==50:
   if a[k+4]==69:e,_=val(a,k+5)
   continue
  if a[k+1]!=49 or a[k+2]!=32:continue
  xx=x;yy=y;ee=e;k+=3
  while k<r:
   m=a[k];k+=1
   if m==88:xx,k=val(a,k)
   elif m==89:yy,k=val(a,k)
   elif m==69:ee,k=val(a,k)
   elif m==90:z,k=val(a,k)
   elif m==59:break
  if l>=1 and ee>e and (xx!=x or yy!=y):
   res[n,0]=x;res[n,1]=y;res[n,2]=xx;res[n,3]=yy;res[n,4]=z;res[n,5]=th;res[n,6]=width;res[n,7]=typ;res[n,8]=l;n+=1
  x=xx;y=yy;e=ee
 return res[:n].copy()
@njit(cache=True,boundscheck=True)
def slices(v,t):
 out=np.full((101001,4),1.e7)
 for face in t:
  for i in range(3):
   a=v[face[i]];b=v[face[i-1]]
   if abs(b[2]-a[2])<1e-8:continue
   lo=max(0,int(np.ceil(min(a[2],b[2])*100)));hi=int(max(a[2],b[2])*100)
   for j in range(lo,hi+1):
    r=(j*.01-a[2])/(b[2]-a[2]);x=a[0]+r*(b[0]-a[0]);y=a[1]+r*(b[1]-a[1])
    if x*x+y*y>49*49:continue
    out[j,0]=min(out[j,0],x);out[j,1]=min(out[j,1],y);out[j,2]=min(out[j,2],-x);out[j,3]=min(out[j,3],-y)
 return out
@lru_cache(None)
def curve(cfg,n):
 v,f=mesh(cfg,'continuous_tendon_%02d'%n)
 a=slices(v,f);m=(a[:,:2]-a[:,2:])*.5
 m[a[:,0]>1e6]=np.nan
 return m
def rot(a):
 s=np.sin(np.deg2rad(a));c=np.cos(np.deg2rad(a));return np.array([[c,s],[-s,c]])
def registration(cfg,n,v,cut=False):
 x,_=mesh(cfg,'arm_module_arm_segment_%02d'%n)
 m=read(MDIR/cfg/'index.json')['arm_module_arm_segment_%02d'%n]['bbox']
 zoff=float(v[:,2].max()-m[5])
 if cut:x=x[x[:,2]+zoff>.01]
 off=v[:,:2].min(axis=0);tree=cKDTree(v)
 sample=x[::max(1,len(x)//400)]
 loss=[]
 for a in ([75] if n==1 else list(range(0,360))):
  r=rot(a);p=sample[:,:2]@r;shift=off-(x[:,:2]@r).min(axis=0)
  if n==1:shift=(off+v[:,:2].max(0))*.5
  w=np.column_stack([p+shift,sample[:,2]+zoff])
  d=np.median(tree.query(w)[0])
  loss.append([float(d),a,shift.tolist()])
  if d<.014 and not cut:break
 return min(loss),zoff
@njit(cache=True,boundscheck=True)
def evaluate(seg,q,zoff,eps=0.):
 # Nearest extruded trace to the nominal channel centre at the bead midplane.
 test=np.full((2,int(np.max(seg[:,8]))+2,6),1.e5)
 for j in range(len(seg)):
  x,y,x1,y1,z,h,w,ty,layer=seg[j]
  dz=z-h*.5-zoff
  if dz<.01 or dz>1000:continue
  idx=int(round(dz*100))
  cx,cy=q[idx]
  if np.isnan(cx) or max(x,x1)<cx-5. or min(x,x1)>cx+5. or min(y,y1)>cy+5. or max(y,y1)<cy-5.:continue
  vx=x1-x;vy=y1-y;dx=cx-x;dy=cy-y
  d=max(0.,min(1.,(vx*dx+vy*dy)/max(1.e-9,vx*vx+vy*vy)))
  gap=math.sqrt((dx-d*vx)**2+(dy-d*vy)**2)-.5*w-.25-eps
  a=1 if ty==1. else 0;i=int(layer)
  if gap<test[a,i,0]:
   test[a,i,0]=gap;test[a,i,1]=dz;test[a,i,2]=cx;test[a,i,3]=cy;test[a,i,4]=w;test[a,i,5]=ty
 return test
def run():
 data={};aud=read(LOG/'全盘挤出路径核对.json')
 for i in [28,27,24,26,23]:
  q=extrusion(np.fromfile(dest/f'{i}.gcode',np.uint8));g=path_map(plates[i])
  debug(i,q.shape,q[:,5].min(),q[:,5].max(),q[:,6].min(),q[:,6].max())
  for k,m in g.items():
   if i==28 and k not in CONFIGS:continue
   cfg=CONFIGS[0] if i in [26,27] or k==CONFIGS[0]else CONFIGS[1]
   n=int(k[-2:])if i!=28 else (4 if cfg==CONFIGS[0] else 5)
   (err,a,shift),dz=registration(cfg,n,m.vertices,i==28)
   raisez=aud[i]['首层模型高度']-.20
   label=str(i)+'_'+k;d=data[label]=dict(模型=cfg,臂段=n,拟合中位差=err,方向=a,位置=[*shift,dz+raisez])
   for j in [1,2,3]:
    b=curve(cfg,j)@rot(a)+np.array(shift)
    result=evaluate(q,b,dz+raisez)
    for tag,z in zip(['本体','支撑'],result):
     ok=z[:,0]<1.e4;z=z[ok]
     if not len(z):continue
     w=z[np.argmin(z[:,0])];near=z[z[:,0]<0.]
     d[str(j)+tag]=dict(最小余量位置=w.round(4).tolist(),计算层=len(z),负余量层=len(near),负余量高度=near[:,1].round(3).tolist())
   debug(label,d['方向'],round(d['拟合中位差'],3),[(k,r['最小余量位置'][:2],r['负余量层'])for k,r in d.items() if isinstance(r,dict)])
   write(LOG/'腱线逐层试穿.json',data)
if __name__=='__main__':run()
