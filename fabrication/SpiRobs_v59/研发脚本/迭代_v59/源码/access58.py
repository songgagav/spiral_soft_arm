from powerloom import *
from order import build
def service_probes(cfg):
 Q=final(cfg);C,W=full_outer(cfg)
 installed={k:v for k,v in Q.items() if not k.startswith(('fixed_cover_','cover_mount'))}
 stage={**installed,**C}
 bw={k:(CADwire(x['p']),x['r'])for k,x in W.items()}
 boxes={k:box(s) for k,s in stage.items()};bb={k:box(s)for k,(s,_)in bw.items()}
 results={}
 def test(tag,obj,skip=()):
  b=box(obj)
  hits=sweepcheck(obj,{n:s for n,s in stage.items()if n not in skip},boxes)
  d={}
  for k,(w,a) in bw.items():
   if k in skip or not overlap(b,bb[k],a+1.25):continue
   g=w.distance(obj)-a
   if g<1.:d[k]=round(g,4)
  val=dict(重叠体积=hits,近线=d)
  if hits or any(x<0 for x in d.values()):debug(tag,hits,{k:x for k,x in d.items()if x<0.})
  results[tag]=val
 for i in range(3):
  for power in [True,False]:
   c,d=coupling(i,power);u=face(i,power);k=('电源中接' if power else 'CAN中接')+str(i+1)
   # Lower half follows the lid. The two gripping stations include the tip of the strain relief.
   for sign in [-1,1]:
    for dz in [-8.,8.,-14.]:
     r=6.70;a,b=gripline(i,power,sign,dz,r)
     g=cyl(a,u,r,np.linalg.norm(b-a))
     label=k+f'指{sign}_{dz:g}'
     test(label,g)
     if not power and dz==-14.:results[label]['反例']=True
   if not power:
    for side in [-1,1]:
     for dz in [-4.5,4.5]:
      start,stop=gripline(i,power,side,dz,3.)
      test(k+f'尼龙窄爪{side}_{dz:g}',cyl(start,u,3.,np.linalg.norm(stop-start)))
   test(k+'手柄',cyl(c+80*u,u,21.,56.))
   btm=obb(c-ez*d[2]/4.,u,ez,d[0]+.4,d[1]+.4,d[2]*.5)
   shift=sweep_z(btm,-186.,.25)
   test(k+'降盖',shift,[k,'母线'+str(i+1),'CAN主控'+str(i+1)])
  if cfg==CONFIGS[1]:
   m=C['电机数据插接'+str(i+1)]
   bench={k:v for k,v in Q.items() if k.startswith(('motor_plate','motor_wire_root','removable_motor','motor_face','v30_C620'))}
   pre=sweep_z(m,-162.,.05)
   h=sweepcheck(pre,{k:v for k,v in bench.items()if k.startswith('motor_plate')},boxes)
   results[f'错误顺序先插7针{i+1}']=dict(重叠体积=h,反例=True)
   assert h
   results[f'电机装好再插7针{i+1}']=dict(重叠体积=sweepcheck(rotated(obb(O7+38*U7,W7,U7,12.,4.2,34.),i),bench,boxes))
   results[f'整板进框7针{i+1}']=dict(重叠体积=sweepcheck(pre,{k:v for k,v in installed.items()if k.startswith(('frame','drive_','fixed_','core_'))},boxes))
   for sign in [-1,1]:
    g=rotated(cyl(O7+22.*U7+sign*8.1*ez,U7,6.,62.),i)
    results[f'7针台架手指{i+1}侧{sign}']=dict(重叠体积=sweepcheck(g,bench,boxes))
 write(P0/(cfg+'外部插拔与手指.json'),results)
 debug(cfg,len(results),sum(bool(v['重叠体积'])and not v.get('反例') for v in results.values()),sum(any(x<0. for x in v.get('近线',{}).values())for v in results.values()if not v.get('反例')))
if __name__=='__main__':
 for cfg in CONFIGS:service_probes(cfg)
