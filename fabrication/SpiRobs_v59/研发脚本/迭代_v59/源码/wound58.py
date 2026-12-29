from model import *
from spool58 import spool_compensation
from scipy.spatial import cKDTree
T0= np.array([110.,0.,12.75])
RA=10.26
LINER=.25
BEND=.75
TH0=math.acos((6.8-BEND)/(RA-BEND))
TANGENT=(RA-BEND)*math.sin(TH0)
OFFSET=-1.20
PITCH=.56
HEAD=-8.54
def pos(t,off=OFFSET):
 t=np.array(t)
 # Entry has an axial lead-in to leave the opposite knot uncovered. The drum remains smooth.
 s=(t/.64).clip(0.,1.)
 return off+1.10*(3*s**2-2*s**3)+PITCH*.64*(s**3-s**2)+PITCH*np.maximum(0.,t-.64)
def points(off=OFFSET,turns=3.,n=200):
 end=(np.pi-TH0)/(2*np.pi)+turns
 u=np.linspace(0.,end,int(end*n)+2)
 ang=2*np.pi*u+TH0
 wrap=T0+np.column_stack([RA*np.sin(ang),pos(u,off),RA*np.cos(ang)])
 x=np.linspace(HEAD,TANGENT,n)
 chord=T0+np.column_stack([x,np.full(len(x),off),np.full(len(x),6.8)])
 q=np.linspace(0.,TH0,n//3+2)
 bend=T0+np.column_stack([TANGENT+BEND*np.sin(q),np.full(len(q),off),6.8-BEND+BEND*np.cos(q)])
 s=np.linspace(0.,1.,n+1)
 y=pos(end,off)*(1.-3.*s**2+2.*s**3)+23.*PITCH/(2*np.pi*RA)*s*(1.-s)**2
 lead=np.column_stack([110.-23*s,y,12.75-RA+(RA-10.25)*(3.*s**2-2.*s**3)])
 assert np.linalg.norm(chord[-1]-bend[0])<1e-6 and np.linalg.norm(bend[-1]-wrap[0])<1e-6 and np.linalg.norm(wrap[-1]-lead[0])<1e-6
 return chord,bend,wrap,lead
def pathinfo(off,turns):
 chord,bend,wrap,lead=points(off,turns,800)
 ctr=np.vstack([chord,bend[1:],wrap[1:],lead[1:]])
 length=float(np.sum(np.linalg.norm(np.diff(ctr,axis=0),axis=1)))
 near=cKDTree(wrap).query_pairs(.68,output_type='ndarray')
 idx=near[(near[:,1]-near[:,0])>500];clear=None
 if len(idx):clear=round(float(np.linalg.norm(wrap[idx[:,0]]-wrap[idx[:,1]],axis=1).min()-2*LINER),5)
 knot=round(float(np.linalg.norm(wrap-chord[0],axis=1).min()-.8-LINER),4)
 flange=round(float(2.5-LINER-np.abs(ctr[:,1]).max()),4)
 knots=round(float(2.5-abs(off)-.8),4)
 count=float(turns+.5-TH0/(2*np.pi))
 return dict(孔中心轴向=off,包绕圈数=round(count,5),名义首段线长至X87=round(length,3),排线末端轴向=round(wrap[-1,1],4),圈间净距=clear,线对挡边净距=flange,结头对挡边净距=knots,结头对后续线最小净距=knot,保留两圈可退毫米=round((count-2.)*2*math.pi*RA,2),剩余轴宽按等节距毫米=round((2.25-wrap[-1,1])/PITCH*2*math.pi*RA,2))
def makepath():
 chord,bend,wrap,lead=points(n=55)
 end=wrap[-1]
 v0=V(*ex);v1=V(math.cos(TH0),0.,-math.sin(TH0))
 v2=V(-1.,PITCH/(2*np.pi*RA),0.).normalized()
 edges=[cq.Edge.makeLine(V(*chord[0]),V(*chord[-1])),cq.Edge.makeThreePointArc(V(*bend[0]),V(*bend[len(bend)//2]),V(*bend[-1])),cq.Edge.makeSpline([V(*p)for p in wrap],tangents=(v1,v2),scale=False,parameters=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(wrap,axis=0),axis=1))].tolist(),tol=1.e-7),cq.Edge.makeSpline([V(*p)for p in lead[::5]],tangents=(v2,V(*(-ex))),tol=1.e-7)]
 wire=cq.Wire.assembleEdges(edges)
 assert abs(wire.Length()-pathinfo(OFFSET,3)["名义首段线长至X87"])<.04,wire.Length()
 tube=cq.Workplane(cq.Plane(origin=V(*chord[0]),xDir=V(*ey),normal=V(*ex))).circle(.25).sweep(wire,isFrenet=True).val()
 debug('path',tube.isValid(),len(tube.Solids()),tube.Volume(),wire.Length(),tube.Volume()/(math.pi*.25**2))
 assert tube.isValid() and len(tube.Solids())==1 and abs(tube.Volume(1.e-6)/(.25**2*math.pi)-wire.Length())<.05
 return tube
def run(cfg):
 m=makepath()
 spool=spool_compensation(.1,.04,OFFSET)
 knot=cq.Solid.makeSphere(.80,V(*(T0+[HEAD,OFFSET,6.8])),angleDegrees1=-90.)
 P=before_wound(cfg);out={};report={}
 d=TMP/'wound58'/cfg;d.mkdir(exist_ok=True,parents=True)
 for i in range(3):
  j='_%02d'%(i+1);name='continuous_tendon'+j
  q=P[name].cut(rotated(block(87.,-20.,-6.,50.,40.,40.),i))
  debug(cfg,i,'trim',len(q.Solids()),q.isValid(),q.Volume())
  v=q.fuse(rotated(m,i))
  debug(cfg,i,'fuse',len(v.Solids()),v.isValid(),v.Volume(1e-6))
  assert len(v.Solids())==1 and v.isValid()
  out[name]=v;out['fixed_wet_spool'+j]=rotated(spool,i)
 Q={**P,**out};bb={k:box(v)for k,v in Q.items()}
 for k,v in out.items():
  hits=sweepcheck(v,{n:s for n,s in Q.items()if n!=k},bb)
  debug(k,'hit',hits);report[k]=dict(干涉=hits,体积=round(v.Volume(1.e-6),6))
  if k.startswith('continuous_tendon'):
   i=int(k[-2:])-1;n='fixed_wet_spool'+k[-3:]
   hits=sweepcheck(rotated(knot,i),{key:x for key,x in Q.items()if key!=k},bb)
   debug('knot envelope',hits);report[k]['结头包络干涉']=hits
   report[k]['圆截面折算线长']=round(v.Volume(1.e-6)/(math.pi*.25**2),3)
  v.exportBrep(str(d/(k+'.brep')))
 write(d/'index.json',report);write(D/'P0复查'/(cfg+'实绕几何.json'),report)
if __name__=='__main__':
 stats=[]
 for off in [0.,-.60,-.90,-1.2,-1.45]:
  for t in [2.,3.,4.]:
   v=pathinfo(off,t);stats.append(v);debug(off,t,v['圈间净距'],v['结头对后续线最小净距'],v['线对挡边净距'])
 write(D/'P0复查/线盘孔位与排线对比.json',stats)
 for cfg in CONFIGS:run(cfg)
