from model import *
def baseboard():
 q=oem('C610')
 ref={i:s.translate((139.71969847,6.96,.476316)) for i,s in enumerate(q.Solids()) if i!=39}
 for i in [40,41,42]:
  ref[i]=ref[i].intersect(block(-18,-26,-10,36,51,20))
 return ref
def board(s,i,plane,shift=(0.,0.,0.)):
 # 0 and 1 put the three-phase connector at the open end. 2 and 3 reverse the power lead direction.
 v=s.rotate((0,0,0),(1,0,0),90 if plane<2 else -90)
 if plane%2:v=zrot(v,180)
 return rotated(v.translate(tuple(np.array([48.,0.,-55])+shift)),i)
def clip_to(q,big,i,P):
 if big:
  t=P[f'v30_C620_controller_0{i+1}_envelope']
  u=next(f.normalAt() for f in t.Faces() if f.Area()>1250)
  a=math.degrees(math.atan2(u.y,u.x))
  b=box(zrot(t,-a))
  v=q.rotate((0,0,0),(0,1,0),180).translate(((b[1]+b[4])/2,-b[3],-76.3))
  return zrot(v,90+a)
 return rotated(q.translate((48,-3.65,-55)),i)
def snap(P,big,i):
 host='motor_plate_split_'+('2' if i==0 else '1') if big else 'v24_central_electronics_canister'
 w,h,l=(12.9,5.75,24.7) if big else (11.,3.65,25.)
 def loc(v):return clip_to(v,big,i,P)
 # Back clearance for a 0.90 mm inward lift of the flexible hook with its root retained.
 S=P[host]
 tongue=loc(block(-3.02,-1.17,-l-3.02,6.04,1.92,l-.98))
 clear=S.cut(tongue)
 v=loc(block(-3.0,-2.05,-l-3,6,0.90,l-1.05))
 shell=loc(block(-w,.0,-l-160.,2*w,2*h,2*l+160))
 t=loc(block(-3.0,-1.15,-l-3,6.,1.85,2.7))
 n=('v30_C620' if big else 'v27_C610')+f'_controller_0{i+1}_envelope'
 board=P[n]
 boxideal=loc(block(-w,0,-l,2*w,2*h,2*l))
 return {'包络对齐差':float(np.max(abs(box(boxideal)-box(board)))),'卡舌退让重叠':v.intersect(clear).Volume(),'移开卡舌后插板重叠':shell.intersect(clear).Volume(),'未退让重叠':shell.intersect(S).Volume(),'舌端距离':t.distance(board),'卡扣净深':S.intersect(loc(block(-3.,0.,-l-3.,6.,.70,2.7))).Volume()}
def trial():
 ref=baseboard()
 for cfg in CONFIGS:
  P=final(cfg);big=cfg==CONFIGS[1]
  sk=[snap(P,big,i) for i in range(3)]
  write(LOG/(cfg+'卡扣局部.json'),sk);debug(cfg,sk)
  if big:continue
  host=P['v24_central_electronics_canister']
  for plane in range(4):
   q={i:board(v,0,plane) for i,v in ref.items()};compound=cq.Compound.makeCompound(list(q.values()))
   debug(plane,box(compound).round(2),'collisions',[(i,round(vol,4)) for i,v in q.items() if (vol:=v.intersect(host).Volume())>.00001])
   debug('connector',[box(q[i]).round(2).tolist() for i in [45,49,40]])
if __name__=='__main__':trial()
