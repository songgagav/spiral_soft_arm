from motorwire import *
@njit(cache=True)
def repel(q,r):
 # Point-to-segment distance. Adjacent branches emerge from the same connector.
 n=q.shape[0];m=q.shape[1];g=np.zeros_like(q);energy=0.
 for a in range(n):
  for b in range(a+1,n):
   for j in range(m):
    low=max(0,j-14);high=min(m-1,j+14)
    for k in range(low,high):
     x=q[b,k+1,0]-q[b,k,0];y=q[b,k+1,1]-q[b,k,1];z=q[b,k+1,2]-q[b,k,2]
     u=q[a,j,0]-q[b,k,0];v=q[a,j,1]-q[b,k,1];w=q[a,j,2]-q[b,k,2]
     t=max(0.,min(1.,(u*x+v*y+w*z)/max(x*x+y*y+z*z,1.e-12)))
     u-=x*t;v-=y*t;w-=z*t
     d2=u*u+v*v+w*w
     if d2>=r*r:continue
     dd=math.sqrt(max(1.e-15,d2));e=dd-r
     energy+=e*e
     for l,dx in enumerate((u,v,w)):
      rhs=2*e*dx/dd;g[a,j,l]+=rhs;g[b,k,l]-=(1-t)*rhs;g[b,k+1,l]-=t*rhs
 return energy,g
def groupfit(a,seeds,L,r,R,d0,d1,h,clear=0.7,eps=.5):
 b,h,s,M,V,A=splinebank(L,h,1.25);ds=s[1];n=len(seeds);count=M.shape[1]
 ctrl=np.zeros((n,count,3))
 targets=np.array([sample(p,s/L*length(p))for p in seeds])
 ctrl[:,0]=targets[:,0];ctrl[:,-1]=targets[:,-1]
 ctrl[:,1]=ctrl[:,0]+h/3*unit(np.asarray(d0))
 ctrl[:,-2]=ctrl[:,-1]-h/3*unit(np.asarray(d1))
 pinv=np.linalg.pinv(M[:,2:-2]);ctrl[:,2:-2]=pinv@(targets-M@ctrl)
 need=(r+clear)*np.minimum(1,np.minimum(s,L-s)/4.)
 def fun(x):
  ctrl[:,2:-2]=x.reshape(n,-1,3)
  q=M@ctrl;v=V@ctrl;acc=A@ctrl
  da,gg=interp_grad(a,q.reshape(-1,3)-origin)
  bend=acc.reshape(-1,3);vel=v.reshape(-1,3)
  eg=np.minimum(da.reshape(n,-1)-need,0.);Gq=2.*wt*eg[:,:,None]*gg.reshape(q.shape);E=wt*np.sum(eg**2)
  diff=q-targets;E+=attract*np.sum(diff**2);Gq+=2.*attract*diff
  energy,out=repel(q,2*r+eps);Gq+=wt*out;E+=wt*energy
  speeds=normrows(v).clip(.001);ev=speeds-1.
  E+=sw*np.sum(ev*ev);Gv=2*sw*(ev/speeds)[:,:,None]*v
  integ=speeds.copy();integ[:,[0,-1]]*=.5;dl=integ.sum(1)*ds-L
  E+=lw*dl@dl;Gv+=2*lw*ds*(dl[:,None]*integ/(speeds**2))[:,:,None]*v
  resist=.24*R**2;E+=resist*np.sum(bend**2);Ga=2*resist*acc
  k,dv,dk=curvature(vel,bend);ek=np.maximum(0.,k-1./R)
  E+=kw*R**2*(ek@ek);w=2*kw*R**2*ek[:,None]
  Gv+=(w*dv).reshape(v.shape);Ga+=(w*dk).reshape(v.shape)
  gc=M.T@Gq+V.T@Gv+A.T@Ga
  return E,gc[:,2:-2].ravel()
 for wt,sw,lw,kw,attract in [(5.,18.,1.,1.,.025),(35.,75.,6.,18.,.014),(180.,160.,60.,120.,.009)]:
  z=minimize(fun,ctrl[:,2:-2].ravel(),jac=True,method='L-BFGS-B',options={'maxiter':430,'ftol':2e-10,'maxcor':14})
  ctrl[:,2:-2]=z.x.reshape(n,-1,3)
 z=np.linspace(0,L,int(np.ceil(L/.3))+1);q=b(z)@ctrl
 meta=dict(长度=[round(length(p),3)for p in q],最小弯曲半径=[round(1/curvature(b(z,1)@p,b(z,2)@p)[0].max(),3)for p in ctrl],障碍粗筛=round(errdist(a,q,r,4.,4.),3),相间隙=round(min(cKDTree(q[i]).query(q[j])[0].min() for i in range(n)for j in range(i+1,n))-2*r,3))
 return q,meta
def matching(cfg,n=3):
 a=field(cfg);big=cfg==CONFIGS[1];src=read(TMP/(cfg+'电机路径初步.json'));data={}
 for i in range(n):
  name=str(i+1);kk=('七芯'if big else '四芯')+name
  info=src[kk]
  # Reference feedback ribbon, checked later as a continuous rectangular swept ribbon.
  signals=np.array(info['路径'])
  for t in signals:reserve(a,t,info['引线半径'])
  data[kk]=info
  base=src['三相'+name];w=np.array(base['路径'])
  def put(key,paths,r,z):
   debug(cfg,key,z)
   data[key+name]=dict(引线半径=r,分支=z,路径=np.round(paths,5).tolist())
   for path in paths:reserve(a,path,r)
  if not big:
   for idx,cable in enumerate(w):
    cable[0]=turn(i,motorpt(76,-29.8769+(idx-1)*3.50,-82.25))
    cable[-1]=turn(i,pt610(-4.99+(idx-1)*3.50,-35.29,-.63))
   paths,z=groupfit(a,w,135.5,.90,12.,turn(i,UM),turn(i,D610),8.)
   put('三相',paths,.90,z)
  else:
   q=w[1];o,e=sample(q,[78.6,97.6]);u=unit(e-o);center=(o+e)*.5
   t=sample(w[2],[78.6,97.6]).mean(0)-center
   x=rotax(unit(t-u*(t@u)),u,np.deg2rad(9.));o=center-9.5*u;e=center+9.5*u
   starts=o+np.arange(-1,2)[:,None]*4.*x;ends=e+np.arange(-1,2)[:,None]*4.*x
   wire1=[np.vstack([p[arc(q)<78.],st]) for p,st in zip(w,starts)]
   wire2=[np.vstack([end,p[arc(q)>98.]]) for p,end in zip(w,ends)]
   d=turn(i,unit(motorpt(60,-24.8,-107.85)-motorpt(76,-26.14685,-107.85)))
   for idx,cable in enumerate(wire1):
    cable[0]=turn(i,motorpt(76,-26.14685+(idx-1)*4.01405,-107.85))
    wire2[idx][-1]=turn(i,pt620(i,(idx-1)*4.,3.4,31.7))
   paths,z=groupfit(a,wire1,78.6,1.25,11.5,d,u,6.5)
   put('电机三相',paths,1.25,z)
   paths,z=groupfit(a,wire2,27.95,1.25,9.0,u,ez,4.,clear=.54,eps=.36)
   put('电调三相',paths,1.25,z)
   data['插合区'+name]=dict(位置=center.tolist(),宽向=x.tolist(),轴向=u.tolist(),尺寸=[12.30,5.30,19.0])
 write(TMP/(cfg+'电机路径配长.json'),data)
if __name__=='__main__':
 for cfg in CONFIGS:matching(cfg)
