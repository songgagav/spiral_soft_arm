"""独立于 SW 的连续几何重建。接口附近所有零件同一刚体变换。"""
from coupling59 import *
from scipy.integrate import cumulative_trapezoid
def flex(c,p,s,step=1,b=55.,guard=16.):
 z,w,r,q,_,_=pose(p,s)
 L=p[0,3]
 assert min(np.diff(z))>2*b and L-z[-1]>b and z[0]>b and b>guard
 u=np.linspace(0,L,int(np.ceil(L/step))+1)
 a=np.zeros((101,len(u),3,3))
 a[:]=np.eye(3)
 g=[-.0581495580692309,-.031625][CFG.index(c)]
 dl=np.zeros((101,3))
 for j,x in enumerate(z):
  d=u-x
  seg=(abs(d)<b)
  t=((abs(d[seg])-guard)/(b-guard)).clip(0,1)
  alpha=.5+np.sign(d[seg])*.25*(1-np.cos(t*np.pi))
  M=Rotation.from_rotvec((w[:,j,None,:]*alpha[None,:,None]).reshape(-1,3)).as_matrix().reshape(101,-1,3,3)
  a[:,seg]=r[:,j,None,:,:].transpose(0,1,3,2)@M
  a[:,d>=b]=r[:,j+1,None,:,:].transpose(0,1,3,2)
  nodes,wt=np.polynomial.legendre.leggauss(24)
  v=(nodes+1)*.5
  rate=np.pi*np.sin(v*np.pi)/(4*(b-guard))
  cross=np.cross(w[:,j,None,:],EYE)
  for sign in [1,-1]:
   rad=33+g*(x+sign*(guard+v*(b-guard)))
   diff=np.array([0.,0.,1.])+g*EYE+cross[:,None,:,:]*(rad*rate)[None,:,None,None]
   dl+=(b-guard)*.5*np.einsum('ijk,j->ik',np.linalg.norm(diff,axis=-1)-np.hypot(1,g),wt)
 t=a[:,:,:,2]
 ctr=cumulative_trapezoid(t,u,axis=1,initial=0)
 # t(z1) 点乘两截面上任意两点的差。中心线项下界 cos(sum |w|) dz，偏心项绝对值上界 91 max|dt/dz| dz。
 bound=np.linalg.norm(w,axis=2)
 assert bound.sum(axis=1).max()<np.pi/2
 kappa=bound.max(axis=1)*np.pi/(4*(b-guard))
 cert=np.cos(bound.sum(axis=1))-91*kappa
 start=np.searchsorted(u,z-guard)
 stop=np.searchsorted(u,z+guard)
 for lo,hi in zip(start,stop):
  assert peak(a[:,lo:hi]-a[:,lo:lo+1])<1e-10
  assert peak((ctr[:,hi-1]-ctr[:,lo])-(u[hi-1]-u[lo])*t[:,lo])<1e-8
 return dict(center=ctr,u=u,frame=a,path=dl,sep=cert,curve=kappa)
def main(dev):
 out={}
 for c in CFG:
  j=CFG.index(c)
  zz=json.loads((D/(c+'臂体截面与轴压.json')).read_text(encoding='utf8'))['按切片体积分数折减']['轴向柔度乘E']
  out[c]={}
  for k in CMD:
   p,h,s,y=load(c,k,True,dev)
   res=flex(c,p,s)
   tip=res['center'][:,-1,:]
   coarse=flex(c,p,s,2.)
   drift=-h[:,:,6]*R0+res['path']
   f,comp=solve(drift,5,10,zz/50)
   check=dict(最小截面投影分离系数=res['sep'].min(),最大曲率每毫米=res['curve'].max(),终点mm=tip[-1],
    两种离散末端最大差mm=peak(tip-coarse['center'][:,-1,:]),最大梢端偏差mm=np.linalg.norm(tip-p[:,1:4],axis=1).max(),
    最大线长偏差mm=peak(drift),假设松弛帧=int((f==0).any(axis=1).sum()),假设最大单腱张力N=f.max(),假设最大轴向压缩mm=comp.max())
   out[c][k]=check
   print(c,k,*(round(float(check[t]),5) for t in ['最小截面投影分离系数','最大梢端偏差mm','两种离散末端最大差mm','最大线长偏差mm']),flush=True)
   if not dev:
    assert check['两种离散末端最大差mm']<.005
    d=D/'保留接口的连续重建'/c
    d.mkdir(exist_ok=True,parents=True)
    chosen=np.unique(np.r_[np.arange(0,len(res['u']),5),len(res['u'])-1])
    np.savez_compressed(d/(k+'.npz'),z=res['u'][chosen],pos=res['center'][:,chosen],frame=res['frame'][:,chosen].astype('f'))
    np.savetxt(d/(k+'.csv'),np.column_stack([T,tip,p[:,1:4],res['sep'],res['curve'],res['path'],drift,f,comp]),delimiter=',',fmt='%.10g',header='time_s,x_mm,y_mm,z_mm,SW_x_mm,SW_y_mm,SW_z_mm,projection_bound,curvature_limit_per_mm,dA_mm,dB_mm,dC_mm,errorA_mm,errorB_mm,errorC_mm,fA_N,fB_N,fC_N,compression_mm',comments='')
 if not dev:js(D/'连续重建.json',out)
if __name__=='__main__':main('--dev' in sys.argv)

