from model import *
import time
def color(k):
 if k.startswith(('motor_wire_root','continuous_tendon')):return cq.Color(.075,.51,.83)
 if k.startswith(('removable_motor','v27_C610','v30_C620')):return cq.Color(.22,.26,.32)
 if k.startswith(('fixed_shaft','fixed_output_shaft','fixed_bevel','fixed_wet_spool','fixed_bearing','fixed_input_bearing')):return cq.Color(.84,.64,.32)
 if 'screw' in k or 'nut' in k or 'stop' in k:return cq.Color(.38,.43,.49)
 if k.startswith(('arm_module','arm_dovetail')):return cq.Color(.75,.81,.85) if k.startswith('arm_module') else cq.Color(.93,.53,.18)
 if k.startswith(('core_','motor_plate','frame_','fixed_tendon','fixed_root')):return cq.Color(.26,.61,.60)
 if k.startswith('fixed_cover'):return cq.Color(.78,.85,.9)
 return cq.Color(.61,.67,.71)
def save(cfg):
 P=final(cfg);t=time.time()
 q=OUT/'试配总装'/(cfg+'试配总装.step');q.parent.mkdir(exist_ok=True,parents=True)
 a=cq.Assembly(name='SpiRobs_v59_'+cfg)
 for k,v in P.items():a.add(v,name=k,color=color(k))
 a.export(str(q))
 debug(cfg,'export',round(time.time()-t,1),q.stat().st_size)
 p=cq.Assembly.load(str(q));S={k.name:k.toCompound() for k in p.children}
 assert len(S)==len(p.children)==len(P) and set(S)==set(P)
 rec={}
 for n,item in S.items():
  src=P[n];vi=item.Volume();v0=src.Volume()
  ok=item.isValid() and len(item.Solids())==len(src.Solids()) and abs(vi-v0)<max(.01,.0001*v0)
  rec[n]=dict(valid=item.isValid(),solids=len(item.Solids()),volume=round(vi,6),original=round(v0,6),ok=bool(ok))
  if not ok:debug(cfg,n,rec[n])
 write(LOG/(cfg+'回读总装.json'),dict(top=len(S),solids=sum(len(s.Solids()) for s in S.values()),checks=rec))
 debug(cfg,'roundtrip',len(S),sum(len(s.Solids()) for s in S.values()),'failures',sum(not v['ok'] for v in rec.values()),'s',round(time.time()-t,1))
if __name__=='__main__':
 for cfg in CONFIGS:save(cfg)
