"""Constrained smooth 3-D wire paths.  All lengths in mm. Verify the output separately on the actual CAD."""
from p0wire import *
from scipy.interpolate import BSpline
from scipy.optimize import minimize
from scipy.linalg import lstsq
@njit(cache=True)
def interp_grad(a,x):
 d=np.empty(len(x));g=np.empty((len(x),3))
 for l in range(len(x)):
  i=int(np.floor(x[l,0]));j=int(np.floor(x[l,1]));k=int(np.floor(x[l,2]))
  if i<0 or j<0 or k<0 or i>=a.shape[0]-1 or j>=a.shape[1]-1 or k>=a.shape[2]-1:
   for h in range(3):g[l,h]=max(-1.,min(1.,.5*a.shape[h]-x[l,h]))
   d[l]=-10.;continue
  u=x[l,0]-i;v=x[l,1]-j;w=x[l,2]-k
  a0=a[i,j,k];a1=a[i+1,j,k];a2=a[i,j+1,k];a3=a[i+1,j+1,k]
  b0=a[i,j,k+1];b1=a[i+1,j,k+1];b2=a[i,j+1,k+1];b3=a[i+1,j+1,k+1]
  a4=(1-u)*a0+u*a1;a5=(1-u)*a2+u*a3;b4=(1-u)*b0+u*b1;b5=(1-u)*b2+u*b3
  av=(1-v)*a4+v*a5;bv=(1-v)*b4+v*b5
  d[l]=(1-w)*av+w*bv
  g[l,0]=(1-w)*((1-v)*(a1-a0)+v*(a3-a2))+w*((1-v)*(b1-b0)+v*(b3-b2))
  g[l,1]=(1-w)*(a5-a4)+w*(b5-b4);g[l,2]=bv-av
 return d,g
def normrows(x):return np.linalg.norm(x,axis=-1)
def unit(x):return x/np.maximum(1e-10,normrows(x)[...,None])
def arc(p):return np.r_[0,np.cumsum(normrows(np.diff(p,axis=0)))]
def sample(p,d):return np.array([np.interp(d,arc(p),x) for x in p.T]).T
def length(q):return arc(q)[-1]
def splinebank(L,h=10.,dx=1.4):
 n=max(4,int(round(L/h)));h=L/n
 t=np.r_[np.zeros(3),np.linspace(0,L,n+1),np.full(3,L)]
 b=BSpline(t,np.eye(n+3),3,axis=0)
 s=np.linspace(0,L,max(17,int(np.ceil(L/dx))+1))
 return b,h,s,b(s),b(s,1),b(s,2)
def curvature(V,A):
 ss=np.einsum('ij,ij->i',V,V).clip(.01)
 w=np.einsum('ij,ij->i',V,A)/ss
 normal=A-w[:,None]*V;sn=normrows(normal).clip(1e-10)
 k=sn/ss;da=normal/(sn*ss)[:,None];dv=-w[:,None]*da-2*(k/ss)[:,None]*V
 return k,dv,da
def circrad(q,span=2.):
 d=length(q);s=np.linspace(0,d,int(d/.25)+1);m=sample(q,s);di=max(1,int(round(span/(s[1]-s[0]))))
 if len(m)<=di*2:return np.array([1e6])
 v=m[di:-di]-m[:-2*di];w=m[2*di:]-m[di:-di]
 return normrows(v)*normrows(w)*normrows(v+w)/np.maximum(2*normrows(np.cross(v,w)),1e-14)
def smooth(a,seed,L,r,R,d0=None,d1=None,h=10.,end=0.,start=0.,extra=.94,stiff=(),dx=1.4,guide=(),verbose=False,initial=None,maxiter=330,stay=0.):
 p=np.asarray(seed,float)
 b,h,s,M,V,A=splinebank(L,h,dx);speed=s[1]-s[0];count=M.shape[1]
 goal=sample(p,s/L*length(p));ctrl=np.zeros((count,3))
 ctrl[0]=p[0];ctrl[-1]=p[-1]
 ctrl[1]=ctrl[0]+h/3*unit(np.array(d0 if d0 is not None else p[1]-p[0]))
 ctrl[-2]=ctrl[-1]-h/3*unit(np.array(d1 if d1 is not None else p[-1]-p[-2]))
 free=slice(2,-2)
 ctrl[free]=lstsq(M[:,free],goal-M@ctrl)[0] if initial is None else initial[free]
 r=np.array(r(s) if callable(r) else r,float);r=np.broadcast_to(r,s.shape)
 wanted=r+extra
 if start>0:wanted=np.minimum(wanted,(s/start).clip(0.,1.)*(r+extra))
 if end>0:wanted=np.minimum(wanted,((L-s)/end).clip(0.,1.)*(r+extra))
 limit=np.full(s.shape,1./R);resist=np.full(s.shape,.33*R**2)
 for l,u in stiff:
  sel=(s>=l)&(s<=u);limit[sel]=.001;resist[sel]=80.*R**2
 def fun(flat):
  ctrl[free]=flat.reshape(-1,3)
  q=M@ctrl;v=V@ctrl;acc=A@ctrl
  d,g=interp_grad(a,q-origin);e=np.minimum(d-wanted,0.)
  wgt=wt*e
  E=wgt@e;Gq=2*wgt[:,None]*g
  speeds=normrows(v).clip(.01);ev=speeds-1.
  E+=sw*(ev@ev);Gv=2*sw*(ev/speeds)[:,None]*v
  # Include a separate integral length constraint.
  integ=speeds.copy();integ[[0,-1]]*=.5;dl=integ.sum()*speed-L
  E+=lw*dl*dl;Gv+=2*lw*dl*speed*(integ/(speeds**2))[:,None]*v
  E+=np.einsum('ij,ij,i->',acc,acc,resist);Ga=2*resist[:,None]*acc
  k,dv,da=curvature(v,acc);ek=np.maximum(0.,k-limit)
  E+=kw*R**2*(ek@ek);w=2*kw*R**2*ek[:,None]
  Gv+=w*dv;Ga+=w*da
  if aligncost>0:
   diff=q-goal;E+=aligncost*np.sum(diff*diff);Gq+=2*aligncost*diff
  for u,x,weight in guide:
   j=np.argmin(abs(s-u));y=q[j]-x;E+=weight*y@y;Gq[j]+=2.*weight*y
  gc=M.T@Gq+V.T@Gv+A.T@Ga
  return E,gc[free].ravel()
 for wt,sw,lw,kw,aligncost in [(3.,18.,.3,1.5,.015+stay),(30.,95.,5.,20.,stay),(180.,155.,35.,110.,stay)]:
  res=minimize(fun,ctrl[free].ravel(),jac=True,method='L-BFGS-B',options={'maxiter':maxiter,'ftol':2e-10,'maxcor':15})
  ctrl[free]=res.x.reshape(-1,3)
  if verbose:debug('solve',res.nit,round(res.fun,2),round((interp_grad(a,M@ctrl-origin)[0]-wanted).min(),2),round(1./curvature(V@ctrl,A@ctrl)[0].max(),2))
 z=np.linspace(0,L,max(10,round(L/.35)+1));q=b(z)@ctrl;k=curvature(b(z,1)@ctrl,b(z,2)@ctrl)[0];g=interp_grad(a,q-origin)[0]
 margin=g-np.interp(z,s,wanted)
 details={'L':round(length(q),3),'minR':round(1./k.max(),3),'sR':round(z[k.argmax()],2),'field':round(margin.min(),3),'sG':round(z[margin.argmin()],2),'minspeed':round(normrows(b(z,1)@ctrl).min(),3)}
 return q,details,ctrl
def rotax(p,n,theta):
 return (p*np.cos(theta)+np.cross(n,p)*np.sin(theta)+n*np.dot(n,p)*(1-np.cos(theta)))
def ribbon(q,u0,u1,way=0):
 axes=unit(np.gradient(q,axis=0))
 def norm(u,a):return unit(u-(a@u)*a)
 f=norm(u0,axes[0]);along=[f]
 for a,b in zip(axes[:-1],axes[1:]):
  g=np.cross(a,b);c=a@b
  f=f+np.cross(g,f)+np.cross(g,np.cross(g,f))/max(1e-6,1.+c);along.append(f)
 u=norm(u1,axes[-1]);ang=np.arctan2(np.dot(axes[-1],np.cross(f,u)),f@u)
 if way==1 and ang<0:ang+=2*np.pi
 if way==-1 and ang>0:ang-=2*np.pi
 theta=ang*(arc(q)/length(q))[:,None]
 return np.cos(theta)*along+np.sin(theta)*np.cross(axes,along)
if __name__=='__main__':
 a=field(CONFIGS[0]);q,z,c=smooth(a,[[98,-65,-85],[93,-82,-86],[65,-90,-85],[47,-80,-84],[50,-60,-83],[78,-41,-88],[78,-20,-88]],136.,4.45,16,[-.342,-.94,0],[.327,.945,0],h=9,start=6.,end=5.,verbose=True)
 debug(z,q[::40].round(2).tolist())
