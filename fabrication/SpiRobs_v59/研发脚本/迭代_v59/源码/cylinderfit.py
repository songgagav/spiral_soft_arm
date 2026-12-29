from model import *
from OCP.BRepAdaptor import BRepAdaptor_Surface
def radial_facts(shape,p,u,minr=0.):
 u=np.array(u,float);u/=np.linalg.norm(u);p=np.array(p);out=[]
 for face in shape.Faces():
  if face.geomType()!='CYLINDER':continue
  a=BRepAdaptor_Surface(face.wrapped).Cylinder();r=a.Radius()
  if r<minr:continue
  z=np.array(a.Axis().Direction().Coord());o=np.array(a.Location().Coord())-p
  if abs(z@u)<.999999 or np.linalg.norm(np.cross(u,o))>.02:continue
  v=(np.array([q.toTuple()for q in face.Vertices()])-p)@u
  x=face._geomAdaptor();m,n=face.normalAt(.5,.5)
  uv=np.array(n.toTuple())-p;normal=np.array(m.toTuple())
  inside=bool(uv@normal<0.)
  out.append([round(r,5),round(min(v),4),round(max(v),4),inside,round(face.Area()/(2*np.pi*r*max(1.e-6,np.ptp(v))),4)])
 return out
def run(cfg):
 P=final(cfg);bs={k:box(v)for k,v in P.items()};ref={}
 def station(tag,q,u,L,r,sel=None):
  cand={}
  b=box(cyl(np.array(q)-L*u,u,r,2*L))
  for k,s in P.items():
   if not overlap(b,bs[k],.2)or (sel and not sel(k)):continue
   facts=radial_facts(s,q,u,.8)
   if facts:cand[k]=facts
  ref[tag]=dict(中心=np.round(q,5).tolist(),轴向=u.tolist(),圆柱面=cand)
  if not tag.endswith(('2','3')):debug(tag,{k:[t[:4]for t in v]for k,v in cand.items()})
 for i in range(3):
  for name,q,u,L,r in [('输出',[110,0,12.75],ey,68.,18.),('输入',[110,-29,0.],ez,55.,15.),('传动销',[110.,0.,12.75],ex,13.,2.)]:
   station(name+str(i+1),vector(i*120.,q),vector(i*120.,u),L,r)
 for i in range(1,6 if cfg==CONFIGS[1]else 5):
  name='arm_dovetail_lock_%02d'%i
  if name not in P:continue
  p=bs[name];q=0.5*(p[:3]+p[3:]);u=vector(30.,ex)
  station('臂销'+str(i),q,u,55.,3.5,lambda k:k.startswith('arm_'))
 for prefix in ['fixed_root_dowel_','root_crush_sleeve_']:
  for k in sorted(k for k in P if k.startswith(prefix)):
   p=bs[k];q=0.5*(p[:3]+p[3:])
   station(k,q,ez,17.,5.)
 write(D/'P0复查'/(cfg+'配合圆柱面.json'),ref)
if __name__=='__main__':
 for cfg in CONFIGS:run(cfg)
