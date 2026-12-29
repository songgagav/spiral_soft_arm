import handport as hp
from handport import *
def explore():
 cfg=CONFIGS[1]
 p=final(cfg);n='frame_sector_1_lower';P={k:p[k]for k in [n,'motor_plate_split_2','v24_central_electronics_canister']};B={k:box(v)for k,v in P.items()}
 def alt(i,power):
  c,d=coupling(i,power)
  return move30(i,[u,v if power else -v-2.,-174.]),d
 def boxalt(i,power):
  c,d=alt(i,power);return obb(c,move30(i,ex),ez,*d)
 hp.coupling=alt;hp.boxproxy=boxalt
 best=[]
 for u,v,angles in [(94.,12.,[14,16,18,20,22]),(89.,12.,[12,15,18,21]),(94.,13.,[16,18,20,22,24]),(98.,13.,[14,17,20,23,26]),(93.,10.5,[10,13,16,19])]:
  for angle in angles:
   for hand in [7.,6.0]:
    reps={};q=hp.check(0,True,hand,-angle,angle,reps,(P,B))
    debug(u,v,angle,hand,q)
    if not q:best.append((u,v,angle,hand));break
 write(TMP/'插接角度优选.json',best)
if __name__=='__main__':explore()
