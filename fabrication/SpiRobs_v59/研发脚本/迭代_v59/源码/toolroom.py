from model import *
from order import build
from entry import mesh,ortho
def angle(s):
 return np.asarray(s.Center().toTuple())
def checktools(cfg):
 groups=build(cfg)
 P=final(cfg);m={};out=[];candidates={}
 def trial(point,u,r,a,b,keys):
  x=point+u*a;y=point+u*b;bb=np.r_[np.minimum(x,y)-r,np.maximum(x,y)+r]
  exact=None;hits={}
  basis=ortho(u)
  for n in keys:
   if n.startswith('continuous_tendon') or not overlap(bb,boxes[n]):continue
   verts,tri=mesh(cfg,n)
   v=(verts-point)@basis
   lo=v.min(axis=0);hi=v.max(axis=0)
   if lo[0]>r+.03 or lo[1]>r+.03 or hi[0]<-r-.03 or hi[1]<-r-.03 or lo[2]>b or hi[2]<a:continue
   outside=(v[:,0] > (r+.03)).astype(np.int16)+2*(v[:,0]<-r-.03)+4*(v[:,1]>r+.03)+8*(v[:,1]<-r-.03)+16*(v[:,2]>b)+32*(v[:,2]<a)
   if not np.any((outside[tri[:,0]] & outside[tri[:,1]] & outside[tri[:,2]])==0):continue
   if exact is None:exact=cyl(x,u,r,b-a)
   vol=exact.intersect(P[n]).Volume()
   if vol>1e-4:hits[n]=round(vol,5)
  return hits
 boxes={n:box(v) for n,v in P.items()}
 for step in groups:
  code=step['code'];keys=list(step['prev'])
  for k in step['now']:
   if 'screw' not in k.lower() and 'M3x8_stop' not in k and 'M3x6_stop' not in k and k!='guard_to_frame_M3x10' and (cfg!=CONFIGS[0] or k!='arm_dovetail_lock_02'):continue
   if step['merge']:continue
   for j,s in enumerate(P[k].Solids()):
    ss=sorted([f for f in s.Faces() if f.geomType()=='CYLINDER'],key=lambda f:-f._geomAdaptor().Cylinder().Radius())
    c=ss[0];r=c._geomAdaptor().Cylinder().Radius()
    if r<1.61:
     u=-np.array(step['axes'][k]);bit=1.05;span=110.
    else:
     u=angle(c)-angle(ss[1]);u/=np.linalg.norm(u)
     bit=1.65 if r<3.1 else 1.96 if r<4.1 else 2.60;span=145.
    top=angle(c)+u*(max(np.dot(np.array(v.toTuple()),u) for v in c.Vertices())-np.dot(angle(c),u))
    h=trial(top,u,bit,.04,span,keys);w=trial(top,u,22.,span,span+88.,keys)
    local=None
    if h or w:
     for tail in [75.,95.,125.,160.,185.,220.,265.,300.]:
      if not trial(top,u,bit,.04,tail,keys) and not trial(top,u,22.,tail,tail+88.,keys):
       local=tail;break
    rec=dict(步骤=code,件=k,序号=j+1,起点=top.round(4).tolist(),工具向外=u.round(6).tolist(),批杆直径=2*bit,杆长=span,手柄直径=44,手柄长度=88,批杆=h,握持=w,可选杆长=local)
    out.append(rec)
    if h or w:debug(cfg,code,k,j+1,h,w,local)
   keys.append(k)
  if len(out)%10==0 and len(out):write(TMP/(cfg+'toolrun.json'),out)
 write(LOG/(cfg+'逐钉工具空间.json'),out)
 debug(cfg,len(out),'unresolved',sum(bool(v['批杆'] or v['握持']) and not v['可选杆长'] for v in out))
if __name__=='__main__':
 for cfg in CONFIGS:checktools(cfg)
