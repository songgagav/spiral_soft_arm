from geom import *
def axis(s):
 fs=sorted([f for f in s.Faces() if f.geomType()=='CYLINDER'],key=lambda f:-f._geomAdaptor().Cylinder().Radius())
 head,shaft=fs[:2]
 c=np.array(head.Center().toTuple())
 d=np.array(shaft.Center().toTuple())-c;d/=np.linalg.norm(d)
 return c,d,[(f._geomAdaptor().Cylinder().Radius(),np.array(f.Center().toTuple())) for f in [head,shaft]]
def swept(s,d,L):
 fs=[f for f in s.Faces() if f.geomType()=='PLANE' and f.normalAt().dot(V(*d))>.999]
 assert len(fs)==1,(len(fs),box(s))
 f=fs[0]
 return cq.Solid.extrudeLinear(f.outerWire(),f.innerWires(),V(*(-d*(L+2.4))))
def hit(q,targets):
 result={}
 for k,t in targets.items():
  if not overlap(box(q),box(t),-.00001):continue
  vol=q.intersect(t).Volume()
  if vol>1e-4:result[k]=round(vol,5)
 return result
def sweepbolt(f,d,travel):
 verts=np.array([v.Center().toTuple() for v in f.Vertices()]);z=verts@d
 r=f._geomAdaptor().Cylinder().Radius();p=np.array(f.Center().toTuple())
 return cyl(p+d*(z.min()-p@d-travel),d,r,z.max()-z.min()+travel)
def run(cfg):
 pp=load(cfg,[k for k in cache(cfg)['data'] if k.startswith(('core_','motor_clamp','motor_plate','removable_motor_0','v30_C620','fixed_central_shell','frame_sector','v24_central','fixed_bearing','v24_4S','v24_21700','v27_C610'))])
 results=[]
 for typ in ['core','motor']:
  screw=pp[typ+('_clamp_M3x14_screws' if typ=='core' else '_clamp_M3_screws')]
  nuts=pp[typ+'_clamp_M3_nuts'].Solids()
  obs={k:v for k,v in pp.items() if (k.startswith(('core_bridge_clamp','fixed_central')) if typ=='core' else k.startswith(('motor_plate_split','v30_C620','removable_motor_0')))}
  for i,s in enumerate(screw.Solids()):
   origin,d,fs=axis(s);nut=min(nuts,key=lambda t:np.linalg.norm(np.array(t.Center().toTuple())-origin))
   cn=np.array(nut.Center().toTuple())
   rec=dict(type=typ,index=i+1,axis=d.round(6).tolist(),head=origin.round(4).tolist(),nut=cn.round(4).tolist())
   for j,f in enumerate(sorted([f for f in s.Faces() if f.geomType()=='CYLINDER'],key=lambda f:-f._geomAdaptor().Cylinder().Radius())):
    rec['head_path' if j==0 else 'rod_path']=hit(sweepbolt(f,d,60),obs)
   rec['nut_path']=hit(swept(nut,-d,40),obs)
   rec['short_tool']=hit(cyl(origin-d*26.5,d,1.5,25),obs)
   rec['long_tool']=hit(cyl(origin-d*101.5,d,1.75,100),obs)
   rec['grip']=hit(cyl(origin-d*161.5,d,22,60),obs)
   rec['nut_socket']=hit(cyl(cn-d*1.15,d,4.25,35),obs)
   rec['nut_socket_outside']=hit(cyl(cn+d*1.2,d,4.25,35),obs)
   rec['nut_jaws']=hit(cyl(cn+d*1.2,d,3.3,20),obs)
   rec['nut_small']=hit(cyl(cn+d*1.2,d,2.5,35),obs)
   debug(cfg,typ,i,{k:v for k,v in rec.items() if v and isinstance(v,dict)})
   results.append(rec)
  if typ=='core':
   halves=pp['core_bridge_clamp_halves'].Solids()
   for i,m in enumerate(halves):
    d=np.array([-.5,3**.5/2,0]);d*=-np.sign(np.array(m.Center().toTuple())@d)
    obs={'shell':pp['fixed_central_shell'],'other':halves[1-i]}
    def move(u):
     return {str(l):h for l in [.3,1,3,6,10,20,30,50,70,90,110,130,150] if (h:=hit(m.translate(tuple(-u*l)),obs))}
    rec=dict(type='half',index=i+1,axis=d.tolist(),path=move(d));debug(cfg,i,'halves',rec)
    results.append(rec)
 write(LOG/(cfg+'紧固件.json'),results)
if __name__=='__main__':
 for cfg in CONFIGS:run(cfg)
