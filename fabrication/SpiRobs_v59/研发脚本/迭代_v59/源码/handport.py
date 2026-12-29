from powerloom import *
def grip(i,power,hand,sign,offset,theta,delta=0.):
 c,d=coupling(i,power)
 # Aiming from the centre of the window towards the connector. The gap is normal to the hand's axis.
 t=np.deg2rad(theta)
 u=move30(i,np.array([np.cos(t),np.sin(t),0.]))
 v=move30(i,np.array([-np.sin(t),np.cos(t),0.]))
 width=(abs(d[0]*np.sin(t))+d[1]*np.cos(t))/2.
 m=c+sign*(width+hand+.25)*v+ez*offset
 return cyl(m-u*(3.+d[0]*.5),u,hand,110.)
def check(i,big,hand,thetaP,thetaC,report,parts):
 cfg=CONFIGS[int(big)];P,B=parts
 index=f'{i+1}_{hand}_{thetaP}_{thetaC}';rec={};report[index]=rec
 for power,theta in [(True,thetaP),(False,thetaC)]:
  c,d=coupling(i,power)
  other=boxproxy(i,not power)
  for offset in [-d[2]/4,d[2]/4]:
   for sign in [-1,1]:
    g=grip(i,power,hand,sign,offset,theta)
    h=sweepcheck(g,P,B);a=g.distance(other)
    if a<.01:h['邻插']=round(g.intersect(other).Volume(),3)
    if h:rec[('P'if power else 'C')+f'_{sign}_{offset}']=h
 return len(rec)
def run():
 for cfg in CONFIGS[::-1]:
  P={n:s for n,s in final(cfg).items() if n.startswith(('frame_sector_','motor_plate','motor_lap','motor_face','cabinet_','v24_central'))}
  B={n:box(v)for n,v in P.items()};big=cfg==CONFIGS[1];records={}
  for angle in [0,-5,-10,-15,-18,-20,-25]:
   for h in [6,7,8]:
    total=check(0,big,h,angle,-angle,records,(P,B))
    debug(cfg,angle,h,total,list(records.values())[-1] if h==6 else '')
  write(TMP/(cfg+'握持窗.json'),records)
if __name__=='__main__':run()
