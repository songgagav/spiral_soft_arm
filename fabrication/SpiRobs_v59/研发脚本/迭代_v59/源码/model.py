from motorface import *
OUT=D/'制作'
def prepanel(cfg):
 Q=faced(cfg)
 if cfg==CONFIGS[0]:
  for n in ['motor_lap_screws','motor_lap_washers','motor_lap_nuts','motor_plate_split_1','motor_plate_split_2']:
   Q[n]=cq.Shape.importBrep(str(TMP/'flat'/(n+'.brep')))
 for i in range(3):
  if cfg==CONFIGS[1]:
   name=f'frame_sector_{i+1}_upper'
   v=Q[name]
   # Remove the eight completely sealed nut-shaped voids left over from the former panel fastening design.
   assert len(v.Solids())==1 and len(v.Shells())==9
   q=cq.Solid.makeSolid(max(v.Shells(),key=lambda h:h.Area()))
   assert q.isValid() and 629.<q.Volume()-v.Volume()<631.
   Q[name]=q
  cable='continuous_tendon_%02d'%(i+1)
  end=Q.pop('tip_tendon_exit_%02d'%(i+1))
  Q[cable]=Q[cable].fuse(end)
  assert Q[cable].isValid() and len(Q[cable].Solids())==1
  if cfg==CONFIGS[0]:
   n='fixed_cover_upper_panel_%02d'%([6,2,4][i])
   tool=rotated(cyl([123.8,-42.8,38.9],ez,3.45,3.8),i)
   q=Q[n].cut(tool)
   assert q.isValid() and len(q.Solids())==1
   Q[n]=q
 return Q
def legacy_final(cfg):
 Q=prepanel(cfg)
 for i in range(1,7):
  for k in ['upper','lower']:
   n=f'fixed_cover_{k}_panel_{i:02d}';Q[n]=cq.Shape.importBrep(str(TMP/(cfg+'_panel')/(n+'.brep')))
 return Q
def esc_final(cfg):
 Q=legacy_final(cfg)
 for i in range(3):Q['fixed_tendon_guide_%02d'%(i+1)]=rotated(cq.Shape.importBrep(str(TMP/'guide.brep')),i)
 if cfg==CONFIGS[0]:
  for i in range(3):Q.pop('electronics_radial_port_sleeve_%02d'%(i+1))
  for f in (TMP/'esc').glob('*.brep'):Q[f.stem]=cq.Shape.importBrep(str(f))
 else:
  for f in (TMP/'esc620').glob('*.brep'):Q[f.stem]=cq.Shape.importBrep(str(f))
 return Q
def chamber_final(cfg):
 Q=esc_final(cfg)
 for n in ('fixed_central_shell','v30_merge_floor_ring'):Q.pop(n,None)
 files=list((TMP/'cab').glob('*.brep'))
 assert len(files)==13
 for f in files:Q[f.stem]=cq.Shape.importBrep(str(f))
 return Q
def before_relief(cfg):
 Q=chamber_final(cfg)
 for n in ('core_bridge_clamp_halves','core_clamp_M3_nuts','core_clamp_M3x14_screws'):Q.pop(n)
 files=list((TMP/(cfg+'_receiver')).glob('*.brep'))
 assert len(files)==6
 for f in files:Q[f.stem]=cq.Shape.importBrep(str(f))
 return Q
def before_case(cfg):
 Q=before_relief(cfg)
 if cfg==CONFIGS[1]:
  from powerrelief import chamfer
  for i in range(3):
   n=f'frame_sector_{i+1}_upper'
   v=Q[n]
   s=v.cut(chamfer(i,4.0))
   assert len(s.Solids())==1 and s.isValid() and 206 < v.Volume()-s.Volume() < 209
   Q[n]=s
 return Q
def before_stop(cfg):
 Q=before_case(cfg)
 data=list((TMP/'case58').glob('*.brep'))
 assert len(data)==5
 for f in data:Q[f.stem]=cq.Shape.importBrep(str(f))
 return Q
def prior_seats(cfg):
 from spool58 import spool_compensation
 Q=before_stop(cfg)
 spool=spool_compensation(.10,.04)
 for i in range(3):
  key=f'fixed_wet_spool_{i+1:02d}'
  repl=rotated(spool,i)
  assert np.allclose(box(repl),box(Q[key]),atol=.0001) and 6.<Q[key].Volume()-repl.Volume()<7.
  Q[key]=repl
 if cfg==CONFIGS[0]:
  files=list((TMP/'stop610').glob('*.brep'))
  assert len(files)==2
  for f in files:Q[f.stem]=cq.Shape.importBrep(str(f))
 return Q
def before_datum(cfg):
 from land import modes,label
 Q=prior_seats(cfg)
 root=TMP/'seats'/cfg
 for name in read(root/'index.json')['数据']:
  Q[name]=cq.Shape.importBrep(str(root/(name+'.brep')))
 for j in [1,2]:Q.pop('fixed_root_dowel_%02d'%j)
 for i in modes(cfg):
  n=label(i)
  Q[n]=cq.Shape.importBrep(str(TMP/'armfit'/cfg/(n+'就位.brep')))
 return Q
def before_cartridge(cfg):
 Q=before_datum(cfg);d=TMP/'datum58'/cfg
 idx=read(d/'index.json')
 assert len(idx)==15 and all(not v['干涉']for v in idx.values())
 for k in idx:Q[k]=cq.Shape.importBrep(str(d/(k+'.brep')))
 return Q
def before_wound(cfg):
 Q=before_cartridge(cfg);d=TMP/'cartridge58'/cfg
 idx=read(d/'index.json')
 assert len(idx)==3 and all(not a['重叠']for a in idx.values())
 for k in idx:Q[k]=cq.Shape.importBrep(str(d/(k+'.brep')))
 return Q
def before_tip59(cfg):
 Q=before_wound(cfg);d=TMP/'wound58'/cfg
 ref=read(d/'index.json')
 assert len(ref)==6 and all(not r['干涉'] and not r.get('结头包络干涉')for r in ref.values())
 for n in ref:Q[n]=cq.Shape.importBrep(str(d/(n+'.brep')))
 return Q
def validate(cfg):
 Q=final(cfg)
 for i in range(3):
  c=Q['fixed_cover_upper_panel_%02d'%[6,2,4][i]];s=Q['service_cap_m3_screws_%02d'%(i+1)]
  u=vector(-30+120*i,ex)
  debug(cfg,i,'cable',Q['continuous_tendon_%02d'%(i+1)].Volume(),'cover',c.distance(s),[round(c.translate(tuple(u*L)).distance(s),4) for L in [.2,.5,1.,1.5,3.,6.,10.]])
if __name__=='__main__':
 for c in CONFIGS:validate(c)







def final(cfg):
 Q=before_tip59(cfg)
 key='arm_module_arm_segment_0'+str(4+CONFIGS.index(cfg))
 v=cq.Shape.importBrep(str(TMP/'ends59'/(cfg+'.brep')))
 assert v.isValid() and len(v.Solids())==1
 Q[key]=v
 return Q
