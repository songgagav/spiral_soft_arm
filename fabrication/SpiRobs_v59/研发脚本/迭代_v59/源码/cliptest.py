from escplate import *
def c610():
 cfg=CONFIGS[0];Q=final(cfg);q=p610();B={n:box(v) for n,v in Q.items()}
 parts=snaps()
 res={}
 # The four seats slope outwards above z=-2.15. A board descending vertically
 # first passes the two deflected snap lips and then stops at the seats.
 for j,v in enumerate(parts):
  sign=(-1 if j==2 else 1)
  h=0. if j not in [2,5] else 1.16
  shift=v.translate((h*sign,0.,0.))
  rec=dict(静态净距=v.distance(q),移开后间隙=shift.distance(q),入座穿透=shift.intersect(q).Volume())
  if h:
   envelope=block(-14.1 if sign<0 else 11.36,2.5,-5.,2.74,4.8,6.4)
   fixed=Q['motor_plate_split_2'].cut(placed(v,0))
   rec['释放背隙穿透']=placed(envelope,0).intersect(fixed).Volume()
  res[f'座{j}']=rec;debug(j,rec)
 for tag,u in [('向上',ez),('向下',-ez),('前',-ey),('后',ey),('左',-ex),('右',ex)]:
  vol=[round(t.intersect(q.translate(tuple(.80*u))).Volume(),5) for t in parts]
  res['约束'+tag]=vol;debug(tag,vol)
 # Rotation of flexible contacts requires a physical trial. Nominal simplified cantilever estimate.
 E=[900.,1500.,2200.];L=[17.,21.];delta=1.16;b=4.80;t=1.32
 res['弹性估算']=[dict(E=e,有效长=l,名义端力N=e*b*t**3*delta/(4*l**3),最大表面应变=1.5*t*delta/l**2) for e in E for l in L]
 raw=oem('C610').Solids()[42]
 plug=raw.intersect(block(-160,307.,-7.,30.,25.,12.));res['原厂电源头']=box(plug).tolist()
 for i in range(3):
  tang=rotated(cyl([41,0,-76],ex,6.10,69),i)
  obs={k:v for k,v in Q.items() if not k.startswith(('motor_','removable_motor','v27_C610','fixed_cover','cover_mount','v27_STM','v24_21700','v24_4S','v25_bottom'))}
  res[f'拉头通过{i}']=sweepcheck(tang,obs,B)
  # Pressure applied to the insulated board edge on a separate plate before motor installation.
  bench={k:v for k,v in Q.items() if k.startswith(('motor_plate_split',))}
  for j,s in enumerate((-1,1)):
   t1=placed(cyl([s*10,5.,1.55],ez,6.,70.),i)
   t2=placed(cyl([s*14.9,5.,-.5],ez,1.4,96.),i)
   for tag,o in [('压板边',t1),('释放卡舌',t2)]:
    res[f'{tag}{i}_{j}']=sweepcheck(o,bench,B)
  for tag,o in [('三相',block(-11.75,-42.,-3.45,13.5,17.,6.3)),('反馈',block(1.95,-42.,-.76,8.7,20.95,4.60))]:
   t=placed(o,i);obs={n:s for n,s in Q.items() if not n.startswith('v27_C610')}
   res[f'{tag}插头外廓假设{i}']=sweepcheck(t,obs,B)
 debug([(n,x)for n,x in res.items() if isinstance(x,dict) and not n.startswith('座') and x])
 write(LOG/'C610扣入与止退.json',res)
if __name__=='__main__':c610()
