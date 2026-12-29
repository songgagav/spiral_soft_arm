"""V59 已算运动的独立时程复核。对照 SW 位姿求路径差，张力是条件后处理。"""
from pathlib import Path
from scipy.spatial.transform import Rotation
import numpy as np, json, sys
ROOT=Path(__file__).resolve().parents[2]
D=ROOT/'迭代_v59'/'运动复查'
SRC=ROOT/'_sw_motion_studies'/'v58'
CFG=['M2006_544mm','M3508_1000mm']
CMD=dict(A=[.25,0,0],B=[0,.25,0],C=[0,0,.25],AB=[.25,.25,0],AminusB=[.25,-.25,0],DA=[1,-.5,-.5],DB=[-.5,1,-.5],DC=[-.5,-.5,1],Zero=[0,0,0])
T=np.linspace(0,1,101)
R0=np.hypot(10.26,.56/(2*np.pi))
turns=3.5-np.arccos((6.8-.75)/(10.26-.75))/(2*np.pi)
A=np.arange(3)*2*np.pi/3
EYE=np.stack([np.cos(A),np.sin(A),np.zeros(3)],-1)
def js(p,d):
 p.write_text(json.dumps(d,ensure_ascii=False,indent=1,allow_nan=False,default=lambda v:v.tolist()),encoding='utf8')
def peak(v):return float(np.max(np.abs(v)))
def load(c,k,reopen=True,dev=False):
 # dev 只读 V58 旧结果以测试分析器，严禁写入发布数据
 m=c[:5]
 pref=SRC/('solved' if dev else 'release59')/m/(('study58_' if dev else 'study59_')+k+('_reopen' if reopen else ''))
 def get(a,cols=None):
  x=np.loadtxt(str(pref)+'_'+a+'.csv',delimiter=',',usecols=cols,skiprows=1)
  assert np.isfinite(x).all()
  return x
 p=get('motion')
 h=get('chain').reshape(101,3,8)
 s=get('sections').reshape(101,4+CFG.index(c),15)
 y=get('torque',(1,2)).reshape(3,101,2).transpose(1,0,2)
 assert p.shape==(101,10)
 for a in [p[:,0],h[...,0].T,s[...,0].T,y[...,0].T]:assert peak(a-T)<1e-6,(pref,peak(a-T))
 for a in [h[:,:,1]-1,s[:,:,1]]:assert peak(a-np.arange(a.shape[-1]))==0
 return p,h,s,y[:,:,1]
def pose(p,s):
 r=s[:,:,2:11].reshape(len(s),s.shape[1],3,3)
 q=s[:,:,11:14]*1000
 assert peak(r@r.swapaxes(2,3)-np.eye(3))<1e-6 and peak(np.linalg.det(r)-1)<1e-6
 a=q[0,:,2]
 residual=peak(q[:,1:]-q[:,:-1]-np.diff(a)[None,:,None]*r[:,:-1,2,:])
 tip=q[:,-1,:]+(p[0,3]-a[-1])*r[:,-1,2,:]
 err=peak(tip-p[:,1:4])
 assert max(residual,err)<.005,(residual,err)
 w=Rotation.from_matrix((r[:,:-1]@r[:,1:].swapaxes(2,3)).reshape(-1,3,3)).as_rotvec().reshape(len(s),-1,3)
 return a[1:],w,r,q,err,residual
def length(z,w,g,b=20,order=20):
 x,weight=np.polynomial.legendre.leggauss(order)
 slope=np.array([0.,0.,1.])+g*EYE
 radius=33+g*(z[:,None]+b*x)
 speed=.75*(1-x*x)/b
 omega=np.cross(w[:,:,None,:],EYE)
 v=slope+omega[:,:,None,:,:]*(speed*radius)[None,:,:,None,None]
 dl=np.linalg.norm(v,axis=-1)-np.hypot(1,g)
 return b*np.einsum('ijkn,k->in',dl,weight)
def solve(err,pre,k,compliance):
 # 初始三腱已按 pre 预紧，u 包含初始压缩。只受拉，松弛分支逐帧切换。
 h=k*compliance
 u=pre*(1+3*h)+k*err
 total=np.maximum(0,(np.cumsum(np.sort(u,axis=1)[:,::-1],axis=1)/(1+h*np.arange(1,4))).max(axis=1))
 f=np.maximum(0,u-h*total[:,None])
 assert peak(total-f.sum(1))<1e-7 and peak(f[0]-pre)<1e-4
 return f,total*compliance
def check(c,k,dev=False):
 p,h,s,y=load(c,k,True,dev)
 pp,hh,ss,yy=load(c,k,False,dev)
 z,w,r,q,tiperr,seamerr=pose(p,s)
 wind=-p[:,4:7]
 gear=h[:,:,6]
 rad=np.array(CMD[k])[None,:]*T[:,None]
 errors=dict(指令rad=peak(h[:,:,2]-rad),传动rad=peak(h[:,:,2:]-h[:,:,2:3]*[1,1,-1,-1,-1,1]),
  轴读数rad=peak(h[:,:,2]-p[:,7:]),线盘收线mm=peak(wind+gear*10.25),关节连续mm=seamerr,梢端三维重建mm=tiperr,
  复算梢端与滑块mm=peak(p[:,1:7]-pp[:,1:7]),复算六转件rad=peak(h-hh),复算分段原点mm=1000*peak(s[:,:,11:14]-ss[:,:,11:14]),复算分段旋转阵=peak(s[:,:,2:11]-ss[:,:,2:11]),复算扭矩Nm=peak(y-yy))
 assert max(errors.values())<.01,(k,errors)
 g=[-.0581495580692309,-.031625][CFG.index(c)]
 dl=length(z,w,g)
 lerr=peak(dl-length(z,w,g,order=40))
 actual=-gear*R0
 drift=actual+dl
 assert lerr<1e-4
 result=dict(偏差=errors,端点坐标mm=p[-1,1:4],三轴收线mm=wind[-1],线长变化mm=dl[-1],最大几何偏差mm=peak(drift),组合位移mm=peak(np.linalg.norm(p[:,1:4]-p[0,1:4],axis=1)),
  算例三轴峰值Nm=np.abs(y).max(axis=0),最少余圈=float(turns-gear.max()/2/np.pi),最大相对转角deg=float(np.degrees(np.linalg.norm(w,axis=2).max())),
  几何积分阶数偏差mm=lerr,过渡半宽变化最大差mm=max(peak(dl-length(z,w,g,b)) for b in (10,30)))
 cases={}
 prop=json.loads((D/(c+'臂体截面与轴压.json')).read_text(encoding='utf8'))
 for label,mat,mod in [('刚性','实体截面',np.inf),('实心50','实体截面',50),('切片50','按切片体积分数折减',50),('切片20','按切片体积分数折减',20)]:
  for stiff in (2,10,20):
   for pre in (2,5,8,10,20):
    f,u=solve(drift,pre,stiff,prop[mat]['轴向柔度乘E']/mod)
    cases[f'{label}_K{stiff}_P{pre}']=dict(最小张力N=f.min(),最大张力N=f.max(),最大总张力N=f.sum(1).max(),松弛帧=int(np.any(f<=0,axis=1).sum()),
     最大轴向缩短mm=u.max(),初始缩短mm=u[0],含余量扭矩假设Nm=1.2*(f.max()*R0/1000+np.array([0.,.05,.1]))/.85)
    if label=='切片50' and stiff==10 and pre==5:ref=f,u
 result['条件扫描']=cases
 points=np.concatenate([np.zeros((101,1,3)),q[:,1:,:],p[:,None,1:4]],axis=1)
 bundle=dict(t=T,p=p,h=h,s=s,torque=y,joint=points,rotvec=w,path=dl,wind=wind,actual=actual,delta=drift,tension=ref[0],compress=ref[1])
 return result,bundle
def main(dev):
 out={}
 for c in CFG:
  out[c]={}
  for k in CMD:
   a,b=check(c,k,dev)
   print(c,k,'x y z',np.round(a['端点坐标mm'],2),'err',round(a['最大几何偏差mm'],4),'T',round(peak(b['torque']),5),flush=True)
   out[c][k]=a
   if dev:continue
   dest=D/'时程'/c
   dest.mkdir(parents=True,exist_ok=True)
   np.savez_compressed(dest/(k+'.npz'),**b)
   col=['t_s','x_mm','y_mm','z_mm']
   ar=[b['p'][:,:4]]
   for name,x in [('shaft_rad',b['h'][:,:,2]),('pinion_rad',b['h'][:,:,3]),('bevel_rad',b['h'][:,:,4]),('output_rad',b['h'][:,:,5]),('drum_rad',b['h'][:,:,6]),('SW_wind_mm',b['wind']),('SW_motor_Nm',b['torque']),('wind_est_mm',b['actual']),('dpath_est_mm',b['path']),('mismatch_est_mm',b['delta']),('F_est_N',b['tension'])]:
    col.extend(name+'_'+n for n in 'ABC')
    ar.append(x)
   np.savetxt(dest/(k+'.csv'),np.column_stack(ar+[b['compress']]),fmt='%.10g',delimiter=',',header=','.join(col+['compression_est_mm']),comments='')
 if not dev:js(D/'运动复算与条件扫描.json',out)
if __name__=='__main__':main('--dev' in sys.argv)

