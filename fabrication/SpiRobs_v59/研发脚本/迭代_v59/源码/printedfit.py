from pinprint58 import *
from scipy.spatial import ConvexHull
def needles(i,folder=dest):
 q=extrusion(np.fromfile(folder/f'{i}.gcode',np.uint8)).astype(float)
 out={};angles=np.radians(np.arange(0,360,1))
 axes=np.array([np.cos(angles),np.sin(angles)])
 for n,m in path_map(plates[i]).items():
  num=int(n[4:6])if n[4].isdigit()else int(n.split('_')[0][-2:])
  x,y,z=m.bounds.mean(0);keep=q[(abs(q[:,1]-y)<3.)&(q[:,7]!=1)&(q[:,7]!=2)]
  assert len(keep)
  # Convex outer support of the deposited lines on the cross-section, evaluated every degree.
  pts=[]
  for j in (1,3):
   for s in [-1,1]:
    pos=np.column_stack([keep[:,j]-y+s*np.maximum(0.,keep[:,6]-keep[:,5])*.5,keep[:,4]-keep[:,5]*.5-z,keep[:,5]*.5])
    pts.extend(pos)
  pts=np.unique(np.round(np.array(pts),5),axis=0)
  h=((pts[:,:2]@axes)+pts[:,2,None]).max(0)
  out[num]=h
  debug(i,n,round(h.min(),4),round(h.max(),4),round((h+np.roll(h,180)).max(),4))
 return out
def band(q,xlo,xhi,z):
 f=q[(np.abs(q[:,4]-z)<3.)&(q[:,7]!=1)&(q[:,7]!=2)&(np.maximum(q[:,0],q[:,2])>=xlo)&(np.minimum(q[:,0],q[:,2])<=xhi)]
 a=f[:,0];d=f[:,2]-a;u=(xlo-a)/np.where(abs(d)<1.e-8,1.,d);v=(xhi-a)/np.where(abs(d)<1.e-8,1.,d)
 i0=np.where(abs(d)<1.e-8,0.,np.minimum(u,v).clip(0,1));i1=np.where(abs(d)<1.e-8,1.,np.maximum(u,v).clip(0,1))
 y=f[:,1];dy=f[:,3]-y
 l=np.minimum(y+i0*dy,y+i1*dy)-np.maximum(0.,f[:,6]-f[:,5])*.5
 r=np.maximum(y+i0*dy,y+i1*dy)+np.maximum(0.,f[:,6]-f[:,5])*.5
 mid=f[:,4]-f[:,5]*.5-z;rad=f[:,5]*.5
 return np.unique(np.round(np.column_stack([l,r,mid,rad]),5),axis=0)
def against(b,h):
 # For each rounded bead segment the best separating axis gives a conservative clearance.
 # Half-degree angular quantization applies only to the convex projected support, not exact FDM deformation.
 b=b[np.hypot(np.maximum(np.maximum(0.,b[:,0]),-b[:,1]),b[:,2])-b[:,3]<1.95]
 ang=np.radians(np.arange(360));cx=np.cos(ang);sy=np.sin(ang)
 q=np.where(cx>=0,b[:,0,None],b[:,1,None])*cx+b[:,2,None]*sy-b[:,3,None]
 return np.array([np.min(np.max(q-np.roll(h,i),axis=1))for i in range(360)])
def main(folder=dest):
 s={};out={}
 for i in [25,22]:
  s[i]=needles(i,folder)
 for i in [26,27,23,24]:
  data=extrusion(np.fromfile(dest/f'{i}.gcode',np.uint8));cfg=CONFIGS[int(i in (23,24))]
  for n,idx,a,(x,y,z),iv,island in paths(i,plates[i]):
   q=data[np.abs(data[:,4]-z)<3.5].astype(float)
   for j in [0,2]:q[:,j:j+2]=(q[:,j:j+2]-[x,y])@rot(-a)
   b=band(q,*iv,z)
   h=s[22 if cfg==CONFIGS[1]else 25].get(idx,np.full(360,1.5))
   g=against(b,h);k=cfg+'销'+str(idx)
   r=out.setdefault(k,dict(模型=cfg,销序=idx,检具='切片圆边凸包'if idx%2 else'名义金属圆销',最大外包直径=round(float(np.max(h+np.roll(h,180))),5),最小外包直径=round(float(np.min(h+np.roll(h,180))),5),各段=[]))
   r['各段'].append(dict(臂段=n,止退段=island,范围=iv.tolist(),各转位余量=g.round(5).tolist()))
 for k,d in out.items():
  sides=np.min([q['各转位余量']for q in d['各段']if not q['止退段']],axis=0)
  seats=np.min([q['各转位余量']for q in d['各段']if q['止退段']],axis=0)
  optimum=int(np.argmax(sides))
  d.update(侧孔最差相位间隙=float(sides.min()),侧孔最佳相位间隙=float(sides.max()),最佳相位度=optimum,止退处估算径向变形范围=[float(-seats.max()),float(-seats.min())])
  debug(k,sides.min(),sides.max(),optimum,-seats.max(),-seats.min())
 write((D/'P0复查' if folder==dest else folder)/'锁销与横孔双侧切片匹配.json',out)
 return out
if __name__=='__main__':main()
