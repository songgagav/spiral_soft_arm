from model import *
SHELL='v24_central_electronics_canister';LID='v25_bottom_lid_with_M28_recess';ROOT='fixed_root_receiver_revised';TRAY='v24_4S_cell_carrier'
PIERS=[np.array([-18.5,h,-13.]) for h in (-22.6,22.6)]
BASES=[vector(90*j,[69.5,0,-234.]) for j in range(4)]
CAP=[vector(120*j,[47.,0,-5.]) for j in range(3)]
def union(parts):return cq.Compound.makeCompound(parts)
def make_cabinet(P):
 # Flat top at -8. The short collar registers inside the clamp. The cap is printed first.
 env=cyl([0,0,-222.1],ez,68.,201.1).fuse(cyl([0,0,-21.],ez,71.5,13.))
 env=env.fuse(cq.Solid.makeCone(75.,68.,7.,V(0,0,-222.),V(0,0,1)),cyl([0,0,-230],ez,75.,8.))
 env=env.cut(cyl([0,0,-234],ez,63.,221.)).clean()
 # USB-C boss and flat on the inner wall, through barrel, internal nut.
 env=env.fuse(cyl([0,-73,-202],ey,11.,12.))
 env=env.cut(cyl([0,-75,-202],ey,7.70,19.))
 # Smooth open passages, roofs slope at 45 deg in the print direction.
 ring=cq.Workplane('YZ',origin=(50,0,-73.)).polyline([(-11.,11.),(11.,11.),(11.,-4.),(0.,-15.),(-11.,-4.)]).close().extrude(25).val()
 # Round the corners of the section to ease handling of the harness.
 ring=ring.fillet(2.,[e for e in ring.Edges() if e.Length()>24.9 and abs((e.endPoint()-e.startPoint()).x)>24.9])
 env=env.cut(*[zrot(ring,30+120*i) for i in range(3)])
 # Holes with pilot diameters for M3, not represented as threads.
 root=P[ROOT]
 lid=P[LID];land=cyl([0,0,-240.1],ez,63.6,10.3)
 inner=lid.cut(cyl([0,0,-241.],ez,76.,11.).cut(land))
 lid=inner.fuse(cyl([0,0,-240],ez,75.,10.).cut(cyl([0,0,-241.],ez,63.5,12.))).clean()
 for p in BASES:
  env=env.cut(cyl(p+3.9*ez,ez,1.25,7.80))
  lid=lid.cut(cyl(p-6.5*ez,ez,3.25,6.5),cyl(p-.01*ez,ez,1.7,4.2))
 for p in CAP:
  env=env.fuse(cyl(p-12.3*ez,ez,5.2,4.45))
  env=env.cut(cyl(p-11.4*ez,ez,1.25,8.5))
  root=root.cut(cyl(p-3.1*ez,ez,1.70,3.2))
 tray=P[TRAY].translate((0,0,3.))
 for p in PIERS:
  env=env.cut(cyl(p-.1*ez,ez,1.70,5.2))
  tower=cyl(p-86.4*ez,ez,4.30,86.40)
  tray=tray.fuse(tower).cut(cyl(p-6.7*ez,ez,1.25,6.8))
 # Battery mock-ups are supported away from live terminals. No contact strips are implied.
 result={};cell=[]
 for i in range(1,5):
  name='v24_21700_cell_'+str(i);s=P[name].translate((0,0,3.))
  result[name]=s
  b=box(s);c=(b[:3]+b[3:])/2;c[2]=-26.30
  seat=cyl(c,ez,9.45,13.5).cut(cyl(c-ez,ez,7.15,15.5))
  cell.append(seat)
  c[2]=-101.
  tray=tray.cut(cyl(c,ez,4.4,6.))
 env=env.fuse(*cell).clean()
 # Connector thread is a schematic cylindrical envelope aligned with the original M12 opening.
 outside=P['v24_M12_USB_C_outside_flange_proxy'].fuse(cyl([0,-73.,-202],ey,7.20,5.00)).clean()
 nut=cq.Solid.makeCylinder(10.40,3.50,V(0,-61.,-202.),V(0,1,0)).cut(cyl([0,-62,-202],ey,7.3,6.))
 result.update({SHELL:env,ROOT:root,TRAY:tray,LID:lid,'v24_M12_USB_C_outside_flange_proxy':outside,'M12_inside_locknut_reference':nut,
 'cabinet_lid_M3x10_screws':union([screw(p,ez,10)for p in BASES]),
 'cabinet_root_M3x10_screws':union([screw(p,-ez,10)for p in CAP]),
 'cabinet_tray_M3x10_screws':union([screw(p+5*ez,-ez,10)for p in PIERS])})
 return result
def combined(P,X):
 return {k:s for k,s in {**P,**X}.items() if k not in ('fixed_central_shell','v30_merge_floor_ring')}
def checks(cfg,P,X):
 Q=combined(P,X);B={k:box(v) for k,v in Q.items()}
 hits={};rec={}
 for n,s in X.items():
  target={k:v for k,v in Q.items() if k!=n}
  h=sweepcheck(s,target,B)
  if h:
   debug('collision',n,h)
   for k in h:debug(k,[box(t).round(3).tolist()for t in s.intersect(Q[k]).Solids()][:6])
   hits[n]=h
  rec[n]=dict(valid=s.isValid(),solids=len(s.Solids()),volume=s.Volume(),hits=h)
 debug(cfg,len(hits),'hits')
 write(LOG/(cfg+'共用仓.json'),rec)
def run():
 P=esc_final(CONFIGS[0]);X=make_cabinet(P)
 root=TMP/'cab';root.mkdir(exist_ok=True)
 for n,v in X.items():
  debug(n,v.isValid(),len(v.Solids()),round(v.Volume(),3))
  assert v.isValid()
  if 'screws' not in n:assert len(v.Solids())==1,n
  v.exportBrep(str(root/(n+'.brep')))
 checks(CONFIGS[0],P,X)
 checks(CONFIGS[1],esc_final(CONFIGS[1]),X)
if __name__=='__main__':run()
