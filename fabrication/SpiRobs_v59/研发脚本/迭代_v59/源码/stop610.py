from powerloom import *
from escplate import snaps,post
def adjust(q):
 bases=legacy_final(CONFIGS[0])
 for n in ['motor_plate_split_1','motor_plate_split_2']:q[n]=bases[n]
 for i in range(3):
  host='motor_plate_split_'+('2'if i==0 else '1');old=q[host]
  # Shift the small PCB end stop off the original power cable's exit. Retain the width, leave the board's upper copper free.
  v=old.fuse(*[placed(p,i)for p in snaps()])
  assert v.isValid() and len(v.Solids())==1
  q[host]=v
 return q
def test():
 q=before_stop(CONFIGS[0]);orig=q.copy();adjust(q)
 _,w=extend(CONFIGS[0]);P=TMP/'stop610';P.mkdir(exist_ok=True);rec={}
 B={k:box(s)for k,s in q.items()}
 for i in range(3):
  host='motor_plate_split_'+('2'if i==0 else '1');v=q[host]
  ctrl=q[f'v27_C610_controller_0{i+1}_envelope']
  x=w[f'C610电源{i+1}分线0'];wire=CADwire(x['p']);stop=placed(post(-5.30,24.33,-22.9,2.8,2.3,-1.12),i)
  r=rec[i]=dict(对电源原余量=wire.distance(orig[host])-x['r'],对电源现余量=wire.distance(v)-x['r'],限位座对板距=stop.distance(ctrl),错动08后接触=stop.intersect(ctrl.translate(tuple(turn(i,D610*.80)))).Volume(),新增实体=stop.Volume(),改动净体积=v.Volume()-orig[host].Volume(),与相邻干涉=sweepcheck(v,{k:s for k,s in q.items()if k!=host},B))
  debug(i,r)
  assert r['错动08后接触']>0 and not r['与相邻干涉']
  v.exportBrep(str(P/(host+'.brep')))
 write(P0/'C610板端挡块.json',rec)
if __name__=='__main__':test()
