from cradle import *
from scipy.spatial import ConvexHull
def leads(cfg,clock=70.0):
 big=cfg==CONFIGS[1];r=oem(cfg[:5]);pieces=[]
 for i in ([3,4,5,6,8] if big else [1,12,13,14,15,16]):
  v=align(r.Solids()[i] if big else cq.Solid.makeSolid(r.Shells()[i]),big)
  assert v.isValid()
  v=v.intersect(block(76,-53,-126,56,48,54)).cut(cyl([110,-29,-141],ez,21. if big else 12.2,90))
  if v.Volume()>.01:pieces.extend(v.Solids())
 # Reference leads stop at the plane 34 mm from the motor axis.
 fused=pieces[0].fuse(*pieces[1:])
 assert fused.isValid()
 return yaw(fused,clock)
def sweep_z(v,delta,margin=.05):

 p,f=v.tessellate(.02,.09)
 points=np.array([q.toTuple() for q in p])
 h=points[ConvexHull(points[:,:2]).vertices,:2]
 off=margin*np.array([[math.cos(i*math.pi/8.),math.sin(i*math.pi/8.)] for i in range(16)])/math.cos(math.pi/16.)
 allp=np.reshape(h[None,:,:]+off[:,None,:],(-1,2))
 a=allp[ConvexHull(allp).vertices]
 lo,hi=points[:,2].min()+min(delta,0),points[:,2].max()+max(delta,0)
 return cq.Workplane('XY',origin=(0,0,float(lo))).polyline(a.tolist()).close().extrude(float(hi-lo)).val()
def plates(cfg):
 P=driven(cfg);big=cfg==CONFIGS[1];src=load(cfg,['motor_plate_split_1','motor_plate_split_2'])
 ref,orig=front(cfg);mot=motor(big,orig)
 coupler=shaft_variant(P,big)
 m,sc=mount(big)
 wires=leads(cfg)
 x={};out=TMP/(cfg+'_face');out.mkdir(exist_ok=True)
 for i in range(3):
  host='motor_plate_split_'+('2' if i==0 else '1')
  old=remove_old(rotated(x.get(host,src[host]),-i),big)
  plate=old.fuse(m)
  assert len(plate.Solids())==1 and plate.isValid()
  x[host]=rotated(plate,i)
  for n,v in [('removable_motor',mot),('fixed_shaft',coupler),('motor_face_screws',sc),('motor_wire_root',wires)]:x[f'{n}_{i+1:02d}']=rotated(v,i)
 for n,v in x.items():
  debug(n,len(v.Solids()),round(v.Volume(),1))
  assert v.isValid()
  v.exportBrep(str(out/(n+'.brep')))
 P.pop('motor_clamp_M3_screws');P.pop('motor_clamp_M3_nuts')
 Q={**P,**x};B={k:np.array(a['box']) for k,a in cache(cfg)['data'].items()}
 for n,v in Q.items():
  if n not in B or n.startswith(('frame_','core_','motor_','fixed_cover','output_cartridge','fixed_output_support','cover_mount','removable_motor','fixed_shaft')):B[n]=box(v)
 report={}
 for k,q in x.items():
  info=sweepcheck(q,{n:v for n,v in Q.items() if n!=k},B)
  debug('static',k,info)
  if info:
   for n in info:debug(n,[box(s).round(2).tolist() for s in q.intersect(Q[n]).Solids()][:3])
  report['static_'+k]=info
 bench={k:v for k,v in Q.items() if k.startswith(('motor_plate_split','motor_lap','v30_C620'))}
 # Frame insertion follows wiring checks. The motor assembly carries its own cables.
 static={k:v for k,v in Q.items() if not k.startswith(('motor_plate','motor_lap','motor_wire','removable_motor','motor_D_flat','motor_face','fixed_cover','cover_mount','v30_C620','electronics_radial_port'))}
 axis_del=-210.
 r,bz,fz,t,p,d,l,count=params(big)
 for i in range(3):
  tag=f'_{i+1:02d}'
  # Both halves stay apart for fitting the motors. Check against all items on that half only.
  host='motor_plate_split_'+('2' if i==0 else '1')
  bench={k:v for k,v in Q.items() if k==host or (k.startswith('v30_C620') and (('01_envelope' in k)==(i==0)))}
  def check(key,shape,obs):
   out=sweepcheck(rotated(shape,i),obs,B)
   report[key+tag]=out
   if out:debug(key+tag,out)
  check('电机入板',cyl(OR+ez*(bz-80),ez,r+.25,fz-bz+80),bench)
  check('电机入框',cyl(OR+ez*(bz+axis_del),ez,r+.25,fz-bz-axis_del),static)
  for j,v in enumerate(wires.Solids()):
   lane=sweep_z(v,axis_del,.18)
   check(f'线端入板{j}',lane,bench);check(f'线端入框{j}',lane,static)
  cap=cyl(OR+(fz+axis_del)*ez,ez,r+.76,t-axis_del)
  if big:cap=cap.cut(yaw(block(131.01,-55.,fz+axis_del-1.,9.,52.,t-axis_del+2.),-30.))
  check('电机承盘',cap,static)
  debug('cap_gap',i,rotated(cap,i).distance(Q[f'frame_sector_{i+1}_upper']))
  for j,(a,b) in enumerate(([(69,97),(145,198)] if big else [(54,196)])):
   check(f'电机支柱{j}',arcshell(r+.65,r+4.35,bz-210,fz+t,a,b),static)
  for j,pt in enumerate(boltlocs(big)):
   check(f'端面螺钉{j}',cyl(pt,ez,3.5 if big else 2.75,100),bench)
   check(f'端面工具{j}',cyl(pt+d*ez,ez,2.25 if big else 1.75,100),bench)
   check(f'端面握持{j}',cyl(pt+(d+100)*ez,ez,22,60),bench)
   check(f'端面入框{j}',cyl(pt+axis_del*ez,ez,3.5 if big else 2.75,d-axis_del),static)
  if big:
   board=Q[f'v30_C620_controller_{i+1:02d}_envelope']

   report['电调与支柱'+tag]=sweepcheck(sweep_z(board,88),{'support':rotated(m,i)})
  report['原厂轴'+tag]={'gap':coupler.distance(ref),'overlap':coupler.intersect(ref).Volume(),'seated':mot.distance(coupler),'contact':mot.distance(P['motor_D_flat_M3x6_stop_01'])}
 debug(cfg,'alerts',[(n,r) for n,r in report.items() if r and not n.startswith('原厂轴')])
 write(LOG/(cfg+'电机端装.json'),report)
def faced(cfg):
 P=driven(cfg);P.pop('motor_clamp_M3_screws');P.pop('motor_clamp_M3_nuts')
 for f in (TMP/(cfg+'_face')).glob('*.brep'):P[f.stem]=cq.Shape.importBrep(str(f))
 return P
if __name__=='__main__':
 for c in CONFIGS:plates(c)
