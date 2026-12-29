from servicewire import *
def checkaccess(cfg,report):
 p=final(cfg);B={k:box(v)for k,v in p.items()}
 q={k:v for k,v in p.items() if not k.startswith(('fixed_cover','cover_mount','v25_bottom_lid','cabinet_lid'))}
 big=cfg==CONFIGS[1]
 records={}
 for i in range(3):
  def check(key,v,obs):
   h=sweepcheck(v,obs,B)
   records[str(i+1)+key]=h
   if h:debug(cfg,i,key,h)
  for power in [True,False]:
   name='电源' if power else 'CAN'
   c,d=coupling(i,power);s=boxproxy(i,power)
   btm=obb(c-ez*d[2]/4.,move30(i,ex),ez,d[0]+1,d[1]+1,d[2]*.5)
   check(name+'随盖进退',sweep_z(btm,-185.,.35),q)
   up=obb(c+ez*(d[2]/4+6.),move30(i,ex),ez,d[0]+1,d[1]+1,d[2]*.5+12.)
   check(name+'上端拔出12',up,q)
   u=move30(i,ex);t=move30(i,ey)
   for side in [-1,1]:
    # Split the jaws to either side of the boot, with the grip outside the frame.
    for offset in [-d[2]/4,d[2]/4]:
     for rad in [6.0,3.0]:
      o=c+offset*ez+side*(d[1]/2+rad)*t
      tool=cyl(o-4*u,u,rad,110)
      check(name+f'进场{side}_{offset}_{rad}',tool,q)
  if big:
   m=rotated(obb(O7+23*U7,W7,U7,12.,4.2,4.),i)
   bench={k:v for k,v in p.items()if k.startswith(('motor_plate','motor_wire_root','removable_motor','motor_face','v30_C620'))}
   pre=sweep_z(m,-162.,.05)
   h=sweepcheck(pre,{k:v for k,v in bench.items() if k.startswith('motor_plate')},B)
   records[str(i+1)+'预先插入反例']=h
   check('电机落板后插7芯',rotated(obb(O7+38*U7,W7,U7,12.,4.2,34.),i),bench)
   check('整板带插进入',pre,{k:v for k,v in q.items()if k.startswith(('frame','drive_','fixed_','fixed_root','core_'))})
   for side in [-1,1]:
    for rad in [6.,3.]:
     check(f'7针手指{side}_{rad}',rotated(cyl(O7+22.*U7+side*(rad+2.1)*ez,U7,rad,62.),i),bench)
 debug(cfg,len(records),len([v for k,v in records.items()if v and '反例'not in k]))
 report[cfg]=records;write(P0/'外侧插接试探.json',report)
if __name__=='__main__':
 rec={}
 for cfg in CONFIGS:checkaccess(cfg,rec)
