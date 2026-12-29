from process import *
from fastener import sweepbolt
ex=np.array([1.,0.,0.]);ey=np.array([0.,1.,0.]);ez=np.array([0.,0.,1.])
def vector(rot,a):
 t=rot*math.pi/180
 return np.array([[math.cos(t),-math.sin(t),0],[math.sin(t),math.cos(t),0],[0,0,1]])@a
def zrot(s,angle):return s.rotate((0,0,0),(0,0,1),angle)
def hexprism(o,u,l,flat=5.50,through=False):
 normal=np.array(u);xaxis=ex if abs(u[2])>.9 else ey
 s=cq.Workplane(cq.Plane(origin=V(*o),xDir=V(*xaxis),normal=V(*normal))).polygon(6,flat*2/math.sqrt(3)).extrude(l).val()
 return s.cut(cyl(o-normal*.1,u,1.5,l+.2)) if through else s
def jobs(cfg):
 rad=132 if cfg==CONFIGS[0] else 142
 for i,angle in enumerate([60,180,300]):
  for j,sgn in enumerate([-1,1]):
   host=f'frame_sector_{(i+j)%3+1}_'
   yield 'top',angle,j,host+'upper',np.array([118,12*sgn,3]),-ez,9.,12.
   for k,z in enumerate([-97,-83]):
    yield 'side',angle,2*j+k,host+['lower','upper'][k],np.array([rad+4,10*sgn,z]),-ex,8.60,12.
 for j,y in enumerate([-96.,96.]):
  yield 'lap',0,j,'motor_plate_split_2',np.array([5,y,(-108 if cfg==CONFIGS[0] else -141.6)-.5]),ez,6.5,10.
def make_parts(cfg,P):
 change={};groups={};jobsout=[]
 for n,a,j,host,o,u,z,L in jobs(cfg):
  if n=='top':
   boss=cyl(o+u*3,u,5.15,8.0)
   pocket=hexprism(o+u*z,u,5.,flat=5.89)
   bore=cyl(o+u*2.9,u,1.65,z-2.8)
   v=change.get(host,P[host])
   v=v.fuse(zrot(boss,a)).cut(zrot(pocket,a),zrot(bore,a))
   assert v.isValid() and len(v.Solids())==1,host
   change[host]=v
  if n=='side':
   # deepen the screw entry and restore the previously recessed material; retain access from the inner wall
   boss=cyl(o+u*4.96,u,4.85,7.19)
   pocket=hexprism(o+u*z,u,4.1,flat=5.89)
   bore=cyl(o+u*3.82,u,1.65,z-3.70)
   v=change.get(host,P[host])
   v=v.fuse(zrot(boss,a)).cut(zrot(pocket,a),zrot(bore,a))
   assert v.isValid() and len(v.Solids())==1,host
   change[host]=v
  nu=hexprism(o+z*u,u,2.4,through=True)
  sc=screw(o,u,L,1.47)
  items={'screw':sc,'nut':nu}
  if n=='lap':items['washer']=cyl(o,u,3.5,.5).cut(cyl(o-.1*u,u,1.6,.7))
  tag='frame_'+n+'_'+str(a) if n!='lap' else 'motor_lap'
  for k,v in items.items():groups.setdefault(tag+'_'+k+'s',[]).append(zrot(v,a))
  jobsout.append((n,a,j,host,o,u,z,L,items,tag))
 for k,q in groups.items():change[k]=cq.Compound.makeCompound(q)
 return change,jobsout
def review(cfg):
 P=readmodel(cfg);change,work=make_parts(cfg,P)
 Q={**P,**change};B={k:np.array(a['box']) for k,a in cache(cfg)['data'].items()}
 out=TMP/(cfg+'_bridge');out.mkdir(exist_ok=True)
 for n,v in change.items():
  assert v.isValid(),n
  B[n]=box(v);v.exportBrep(str(out/(n+'.brep')))
 info={}
 for n,v in change.items():
  q=v if n not in P else v.cut(P[n])
  info[n]=sweepcheck(q,{k:t for k,t in Q.items() if k!=n},B)
  if info[n]:debug(cfg,'static',n,info[n])
 tests=[]
 for n,a,j,host,o,u,z,L,items,tag in work:
  if n=='lap':obs={k:v for k,v in Q.items() if k.startswith(('motor_plate_split','removable_motor_0','motor_clamp','v30_C620','motor_lap')) and not k.startswith(tag)}
  else:obs={k:v for k,v in Q.items() if k.startswith(('frame_','core_','fixed_central')) and not k.startswith(tag)}
  s=zrot(Q[host],-a)
  under=items['nut'].translate(tuple(-.05*u));test=under.intersect(s).Volume()
  target=under.cut(cyl(o,u,1.70 if n=='lap' else 1.65,z+3)).Volume()*.05/2.4
  shadow=items['nut'].translate(tuple(-.05*u)).cut(cyl(o,u,1.65,z+3))
  # entrance to the nut pocket is from the inside. 24 mm is required to orient part before seating.
  travel=24 if n!='lap' else 65
  qs={'nut':hexprism(o+z*u,u,2.4+travel,through=True),
      'feed':cyl(o+(z+2.4)*u,u,2.5,travel),
      'bolt':cyl(o-u*115,u,2.75,115),
      'shaft':cyl(o-u*88,u,1.5,88+L),
      'driver':cyl(o-u*103,u,1.75,100),
      'grip':cyl(o-u*163,u,22,60)}
  if n=='lap':
   qs['socket']=cyl(o+(z+.01)*u,u,4.3,24)
   qs['washer']=cyl(o-u*60,u,3.5,60.5)
  paths={key:chk for key,q in qs.items() if (chk:=sweepcheck(zrot(q,a),obs,B))}
  record=dict(group=n,angle=a,idx=j,host=host,origin=vector(a,o).tolist(),axis=vector(a,u).tolist(),seat=z,length=L,contact_percent=round(100*test/target,3),path=paths)
  tests.append(record)
  debug(cfg,n,a,j,host,record['contact_percent'],paths)
 write(LOG/(cfg+'桥接搭接.json'),dict(hits=info,checks=tests))
def linked(cfg):
 P=readmodel(cfg)
 for f in (TMP/(cfg+'_bridge')).glob('*.brep'):P[f.stem]=cq.Shape.importBrep(str(f))
 return P
if __name__=='__main__':
 for cfg in CONFIGS:review(cfg)
