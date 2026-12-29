from simplify import *
MFG=R/'.worktrees/spiral-soft-arm-v27/local/spiral-soft-arm/solidworks/electronics_enclosure_v18/references/official/DJI_M3508_P19_official.stp'
def refs():
 return {'C620':TMP/'C620.STEP','M2006':next((R/'参考文件').glob('RoboMaster*M2006*.STEP')),'M3508':MFG,'C610':next((R/'参考文件').glob('RoboMaster*C610*.STEP'))}
def oem(m):
 f=refs()[m];p=TMP/(m+'REF.brep');h=hashlib.sha256(f.read_bytes()).hexdigest()
 if not p.exists() or not p.with_suffix('.sha256').exists() or p.with_suffix('.sha256').read_text()!=h:
  s=cq.Compound.makeCompound(cq.importers.importStep(str(f)).vals())
  s.exportBrep(str(p));p.with_suffix('.sha256').write_text(h)
 return cq.Shape.importBrep(str(p))
def align(v,big):
 if big:return zrot(v.translate((1.788736799,-18.268279471,-113.74099883)),-112.241266946).translate((110,-29,-37.2))
 return zrot(v.translate((13.6389387,-15.25716364,46.89520951)).rotate((0,0,0),(1,0,0),180),-45).translate((110,-29,-37.2))
def front(cfg):
 big=cfg==CONFIGS[1];r=oem(cfg[:5]);motor=align(r.Solids()[11] if big else cq.Solid.makeSolid(r.Shells()[17]),big)
 assert motor.isValid() and abs(box(motor)[5]+37.2)<.01
 part=motor.intersect(block(98,-41,-51.5,24,24,16.0))
 assert len(part.Solids())==1
 return part,motor
def bore(big):
 # Flat with tangent R1 internal blends. The complete M2006 shaft has a round base after the end of its D-cut.
 r,x,lo=(5.08,4.08,-51.35) if big else (3.08,2.58,-50.35)
 s=cyl([110,-29,lo],ez,r,-36.70-lo)
 s=s.cut(block(110+x,-39,lo-1,9,20,19)).Solids()[0]
 ed=[e for e in s.Edges() if e.geomType()=='LINE' and e.Length()>12.]
 assert len(ed)==2
 q=s.fillet(1.,ed)
 if not big:q=q.fuse(cyl([110,-29,-50.35],ez,3.22,2.35))
 return q
def newshaft(s,big):
 blank=s.cut(block(90,-45,-60,38,32,24.30))
 lower=-51.2 if big else -50.2
 blank=blank.fuse(cyl([110,-29,lower],ez,7.5,-35.55-lower)).clean()
 # Thread pilot shown in manufactured state before tapping and screw root shown in assembly.
 v=blank.cut(bore(big)).cut(cyl([110,-29,-42.2],ex,1.25,9.)).clean()
 assert v.isValid() and len(v.Solids())==1
 return v
def newmotor(old,original,big):
 # Retain the purchased motor outline for gross packaging only. Insert the actual vendor end and cross hole.
 stop=-62.5 if big else -54.2
 q=old.cut(block(101,-38,stop,18,18,27))
 v=original.intersect(block(101,-38,stop-.2,18,18,-stop-36))
 p=q.fuse(v)
 assert p.isValid() and len(p.Solids())==1
 return p
def newport(v,big):
 r=142 if big else 132
 cylwall=cyl([0,0,-52],ez,r,15).cut(cyl([0,0,-53],ez,r-4,17))
 plug=cylwall.intersect(cyl([120,-29,-47.2 if big else -46.2],ex,2.70,25))
 s=v.fuse(plug).cut(cyl([120,-29,-42.2],ex,2.40,25))
 assert s.isValid() and len(s.Solids())==1
 return s
def compute(cfg):
 P=simplified(cfg);big=cfg==CONFIGS[1];ref,m=front(cfg);flat=4. if big else 2.5
 shaft=newshaft(P['fixed_shaft_01'],big);motor=newmotor(P['removable_motor_01'],m,big)
 # Flat point contact diameter 2.0; reference screw root diameter 2.4 inside M3 threaded region.
 point=np.array([110+flat,-29,-42.2])
 stop=cyl(point,ex,1.00,.20).fuse(cyl(point+.2*ex,ex,1.20,5.80))
 debug(cfg,'shaft',box(shaft),shaft.Volume(),'tip',ref.Volume(),'stop',stop.distance(motor))
 d=TMP/(cfg+'_drive');d.mkdir(exist_ok=True)
 record=[];changes={}
 for i in range(3):
  k=f'_{i+1:02d}';frame=f'frame_sector_{i+1}_upper'
  changes[frame]=rotated(newport(rotated(P[frame],-i),big),i)
  changes['fixed_shaft'+k]=rotated(shaft,i)
  changes['removable_motor'+k]=rotated(motor,i)
  changes['motor_D_flat_M3x6_stop'+k]=rotated(stop,i)
  del P['removable_motor_cross_pin'+k]
 Q={**P,**changes}
 B={k:np.array(a['box']) for k,a in cache(cfg)['data'].items()}
 for n,v in Q.items():
  if n not in B or n.startswith(('frame_','core_','motor_','fixed_cover','output_cartridge','fixed_output_support','cover_mount','removable_motor','fixed_shaft')):B[n]=box(v)
 for n,v in changes.items():
  v.exportBrep(str(d/(n+'.brep')))
  q=v if not n.startswith('frame') else v.cut(P[n])
  hits=sweepcheck(q,{k:t for k,t in Q.items() if k!=n},B)
  debug('static',n,hits)
  record.append(dict(part=n,hits=hits))
 detail=[]
 for i in range(3):
  refi=rotated(ref,i)
  tag=f'_{i+1:02d}'
  s=Q['fixed_shaft'+tag]
  old=P['fixed_shaft'+tag]
  stop=Q['motor_D_flat_M3x6_stop'+tag]
  m=Q['removable_motor'+tag]
  entry={str(a):round(vol,7) for a in np.arange(0,15.1,.25) if (vol:=s.intersect(refi.translate((0,0,-a))).Volume())>.000001}
  rotor=rotated(cyl([110,-29,-43.7],ez,flat+6.25,3.),i)
  static={k:t for k,t in Q.items() if k not in ('fixed_shaft'+tag,'removable_motor'+tag,'motor_D_flat_M3x6_stop'+tag)}
  tests={'rotation':sweepcheck(rotor,static,B)}
  tests.update({k:sweepcheck(rotated(v,i),{n:q for n,q in Q.items() if not n.startswith(('fixed_cover_','motor_D_flat_M3x6'))},B) for k,v in {
   'screw':cyl(point+.02*ex,ex,1.20,113.0),
   'driver':cyl(point+6*ex,ex,1.75,100),
   'grip':cyl(point+106*ex,ex,22,60)}.items()})
  rec=dict(lane=i+1,old_overlap=old.intersect(refi).Volume(),new_overlap=s.intersect(refi).Volume(),oem_gap=s.distance(refi),seating=entry,tip_contact=stop.distance(m),tip_overlap=stop.intersect(m).Volume(),tool=tests)
  debug(cfg,rec)
  detail.append(rec)
 write(LOG/(cfg+'原厂轴对接.json'),dict(reference=refs()[cfg[:5]].name,sha256=hashlib.sha256(refs()[cfg[:5]].read_bytes()).hexdigest(),static=record,detail=detail))
def driven(cfg):
 P=simplified(cfg)
 for i in range(3):del P[f'removable_motor_cross_pin_{i+1:02d}']
 for f in (TMP/(cfg+'_drive')).glob('*.brep'):P[f.stem]=cq.Shape.importBrep(str(f))
 return P
if __name__=='__main__':
 for cfg in CONFIGS:compute(cfg)
