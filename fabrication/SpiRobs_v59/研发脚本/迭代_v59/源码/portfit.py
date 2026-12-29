from servicewire import *
def candidates(cfg):
 Q=final(cfg);p={k:s for k,s in Q.items() if k in ['frame_sector_1_lower','motor_plate_split_2','v24_central_electronics_canister']};B={k:box(v)for k,v in p.items()}
 data=[]
 for hand in [7.5,7.,6.5]:
  for u,y in [(94,14.),(97,14.),(94,15.),(97,15.),(93,16.),(91,14.),(95,13.)]:
   for angle in [14,16,18,20,22]:
    ds=[np.array([13.1,10.8,30.]),np.array([7.,6.,18.])]
    plugs=[];axis=[]
    for j,sign in enumerate([1,-1]):
     ang=-sign*angle
     c=move30(0,[u,sign*y,-174]);v=vector(30+ang,ex);w=vector(30+ang,ey)
     axis.append((c,v,w));plugs.append(obb(c,v,ez,*ds[j]))
    ok=True;clear=1e3
    for j,(c,v,w) in enumerate(axis):
     for side in [-1,1]:
      g=cyl(c-v*(ds[j][0]*.5+2)+w*side*(ds[j][1]*.5+hand+.35),v,hand,105.)
      dist=g.distance(plugs[1-j])
      if dist<.35 or sweepcheck(g,p,B):ok=False;break
      clear=min(clear,dist)
     if not ok:break
    if ok:
     data.append([hand,u,y,angle,round(clear,3)]);debug(data[-1])
   if len(data)>=12:break
  if len(data)>=12:break
 write(TMP/'手指与插头朝向.json',data)
if __name__=='__main__':candidates(CONFIGS[1])
