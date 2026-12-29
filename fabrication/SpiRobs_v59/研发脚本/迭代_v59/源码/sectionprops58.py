from entry import *
from numba import njit
from scipy.linalg import eigh
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import eigsh
from scipy.integrate import cumulative_trapezoid
from scipy.interpolate import interp1d
from land import label
MOT=D/'运动复查'
LENGTH=[543.856239841904,1000.]
@njit(cache=True)
def properties(vertices,F,h,n):
 out=np.zeros((n,7))
 for i,j,k in F:
  a=vertices[i];b=vertices[j];c=vertices[k]
  lo=max(0,int(np.floor(min(a[2],b[2],c[2])/h-.5)))
  hi=min(n-1,int(np.ceil(max(a[2],b[2],c[2])/h-.5)))
  for l in range(lo,hi+1):
   z=(l+.5)*h;x=0.;y=0.;u=0.;v=0.;both=0
   for q,r in ((a,b),(b,c),(c,a)):
    if q[2]<=z<r[2]:
     t=(z-q[2])/(r[2]-q[2]);x=q[0]+t*(r[0]-q[0]);y=q[1]+t*(r[1]-q[1]);both+=1
    elif r[2]<=z<q[2]:
     t=(z-q[2])/(r[2]-q[2]);u=q[0]+t*(r[0]-q[0]);v=q[1]+t*(r[1]-q[1]);both+=1
   if both!=2:continue
   d=x*v-y*u
   out[l,0]+=d*.5
   out[l,1]+=d*(x+u)/6
   out[l,2]+=d*(y+v)/6
   out[l,3]+=d*(x*x+x*u+u*u)/12
   out[l,4]+=d*(y*y+y*v+v*v)/12
   out[l,5]+=d*(2*x*y+x*v+u*y+2*u*v)/24
   out[l,6]=max(out[l,6],np.hypot(x,y),np.hypot(u,v))
 return out
def buckling(z,I,L,start,n=150):
 # Cantilever, dead load at free end. Rigid axial load path through the geometric composite section.
 k=lil_matrix((2*n+2,2*n+2));g=k.copy()
 c=(L-start)/n
 kg=np.array([[36,3*c,-36,3*c],[3*c,4*c*c,-3*c,-c*c],[-36,-3*c,36,-3*c],[3*c,-c*c,-3*c,4*c*c]])/(30*c)
 b=c**-3*np.array([[12,6*c,-12,6*c],[6*c,4*c*c,-6*c,2*c*c],[-12,-6*c,12,-6*c],[6*c,2*c*c,-6*c,4*c*c]])
 for j in range(n):
  idx=slice(j*2,j*2+4)
  local=1./np.mean(1./np.interp(start+c*(j+np.linspace(.025,.975,20)),z,I))
  k[idx,idx]+=local*b;g[idx,idx]+=kg
 return float(eigsh(k.tocsc()[2:,2:],M=g.tocsc()[2:,2:],sigma=0.,which='LM',k=1,return_eigenvectors=False)[0])
def calc(cfg,h=.125):
 ix=CONFIGS.index(cfg);L=LENGTH[ix];n=int(np.floor(L/h));z=(np.arange(n)+.5)*h
 props=np.zeros((n,7));effective=props.copy()
 g=read(MOT/'切片有效体积.json');report={};volumes=[]
 for j in range(1,5+ix):
  k=label(j);v,f=mesh(cfg,k)
  y=properties(v,f,h,n)
  if y[:,0].sum()<0:y[:,:6]*=-1
  assert y[:,0].min()>-1.e-4
  rate=g[cfg+'柔性臂段 %02d'%j]['体积分数']
  props[:,:6]+=y[:,:6];effective[:,:6]+=y[:,:6]*rate;props[:,6]=np.maximum(props[:,6],y[:,6])
  vol=read(MDIR/cfg/'index.json')[k]['vol']
  err=float(y[:,0].sum()*h/vol-1)
  assert abs(err)<.004,(k,err)
  volumes.append([k,round(vol,4),rate,round(err,7)])
 report['体积核对']=volumes
 results=[]
 for r in [props,effective]:
  A,x,y,ixx,iyy,ixy,_=r.T
  assert A.min()>1.e-7,(A.min(),z[np.argmin(A)])
  ixx=ixx-x*x/A;iyy=iyy-y*y/A;ixy=ixy-x*y/A
  I=.5*(ixx+iyy-np.hypot(ixx-iyy,2*ixy))
  assert I.min()>1.e-9,(I.min(),z[I.argmin()])
  J=float(h*sum(1./A))
  b=dict(最小面积=float(np.min(A)),最小截面高度=float(z[A.argmin()]),最小惯性矩=float(I.min()),轴向柔度乘E=J,总材料体积立方厘米=float(h*sum(A)/1000),悬臂欧拉特征值乘数每兆帕={})
  for st in [0.,61.86272 if ix==0 else 60.]:
   b['悬臂欧拉特征值乘数每兆帕'][str(st)]=[buckling(z,I,L,st,n=w)for w in [120,240]]
  results.append((b,A,I))
 report['实体截面']=results[0][0]
 report['按切片体积分数折减']=results[1][0]
 report['网格步距']=h
 target=cfg+('_粗'if h>.13 else '_中' if h>.04 else '')+'臂体截面与轴压'
 write(MOT/(target+'.json'),report)
 np.savez_compressed(MOT/(target+'.npz'),z=z,area=results[0][1],inertia=results[0][2],eff_area=results[1][1],eff_inertia=results[1][2],outer=props[:,6])
 debug(cfg,h,report['按切片体积分数折减'])
if __name__=='__main__':
 test=buckling(np.array([0.,1000.]),np.ones(2)*100.,1000.,0.,n=100)
 assert abs(test/(np.pi**2*100/4.e6)-1)<1.e-5,test
 for c in CONFIGS:
  for h in [.25,.125,.03125]:calc(c,h)
