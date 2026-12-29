from geom import *
from fastener import axis,hit,swept,sweepbolt
def rail(c,d,sgn,core,gap=.16):
 radial=np.cross(d,[0,0,1]);radial/=np.linalg.norm(radial)
 # z in the assembly is vertical. Cross section lies in the plane spanned by the insertion axis and ±Z.
 w=4.7 if core else 4.45
 x0=-2.35
 plane=cq.Plane(origin=V(*(c+x0*radial)),xDir=V(*d),normal=V(*radial))
 g=2.75+gap;h=4.40 if core else 4.75
 pts=[(-1.65,sgn*g),(.83,sgn*g),(1.22,sgn*(g+.39)),(1.22,sgn*(h-.32)),(.90,sgn*h),(-1.65,sgn*h)]
 return cq.Workplane(plane).polyline(pts).close().extrude(w).val()
def sweepcheck(q,tars,bbox=None):
 if bbox is None:bbox={k:box(v) for k,v in tars.items()}
 b=box(q)
 return {k:round(vol,6) for k,v in tars.items() if overlap(b,bbox[k],-.00001) and (vol:=q.intersect(v).Volume())>.0001}
def run(cfg,apply=True,gap=.16):
 P=load(cfg);B={k:box(s) for k,s in P.items()};out=TMP/(cfg+'_rail');out.mkdir(exist_ok=True)
 records=[];changed=set()
 for typ in ['core','motor']:
  core=typ=='core'
  key=typ+('_clamp_M3x14_screws' if core else '_clamp_M3_screws');nk=typ+'_clamp_M3_nuts'
  bolts=P[key].Solids();nuts=P[nk].Solids()
  for i,b in enumerate(bolts):
   c,d,fs=axis(b);d[2]=0;d/=np.linalg.norm(d)
   nut=min(nuts,key=lambda t:np.linalg.norm(np.array(t.Center().toTuple())-c))
   cn=np.array(nut.Center().toTuple())
   host='core_bridge_clamp_halves' if core else ('motor_plate_split_2' if i==0 else 'motor_plate_split_1')
   updated=P[host];old=updated;keep=updated.Solids();idx=np.argmin([nut.distance(h) for h in keep])
   a=keep[idx];sides=[rail(cn,d,s,core,gap) for s in [-1,1]]
   extra=cq.Compound.makeCompound(sides)
   conflicts=sweepcheck(extra,{k:s for k,s in P.items() if k!=host},B)
   fused=a.fuse(*sides).clean()
   valid=fused.isValid() and len(fused.Solids())==1
   debug(cfg,host,i,idx,'delta',round(fused.Volume()-a.Volume(),3),'valid',valid,'extra_hits',conflicts)
   if not valid or conflicts:continue
   keep[idx]=fused;new=cq.Compound.makeCompound(keep) if core else fused
   changed.add(host);P[host]=new;B[host]=box(new)
   # Verify actual moving parts against their bench. The halves are installed radially before the core is placed in the frame.
   bench={k:v for k,v in P.items() if k.startswith(('core_bridge_clamp','fixed_central'))} if core else {k:v for k,v in P.items() if k.startswith(('motor_plate_split','removable_motor_0','v30_C620'))}
   radial=np.cross(d,[0,0,1]);radial/=np.linalg.norm(radial)
   # approach via open radial edge, then enter along the fastener axis
   nutlane=swept(nut,-d,7)
   nutapproach=cyl(cn+d*7,radial,3.26,34) # conservative sample proxy replaced by prism below
   pl=cq.Plane(origin=V(*(cn+d*7)),normal=V(*radial),xDir=V(*d))
   nutapproach=cq.Workplane(pl).rect(2.6,5.65).extrude(33,both=False).val().translate(tuple(-3.2*radial))
   headlane=cq.Compound.makeCompound([sweepbolt(f,d,19) for f in b.Faces() if f.geomType()=='CYLINDER'])
   headapproach=cq.Workplane(cq.Plane(origin=V(*(c-d*19)),normal=V(*radial),xDir=V(*d))).center(7,0).rect(17.15,5.65).extrude(33).val().translate(tuple(-2.85*radial))
   if not core:
    # The motor clamps have a free axial insertion path.  Side loading would cross the motor.
    nutapproach=swept(nut,-d,101)
    headapproach=cq.Compound.makeCompound([sweepbolt(f,d,60) for f in b.Faces() if f.geomType()=='CYLINDER'])
   paths={k:sweepcheck(q,bench,B) for k,q in [('nut_start',nutapproach),('nut_seat',nutlane),('bolt_start',headapproach),('bolt_seat',headlane),('driver',cyl(c-d*101.5,d,1.75,100)),('grip',cyl(c-d*161.5,d,22,60))]}
   if not core:
    paths['nut_feed']=sweepcheck(cyl(cn+d*1.25,d,2.5,100),bench,B)
    paths['nut_grip']=sweepcheck(cyl(cn+d*100,d,22,60),bench,B)
   else:
    paths['nut_feed']=sweepcheck(cyl(cn+d*1.25,d,2.5,25),bench,B)
   rots={}
   for ang in [-30,-15,-10,-6,-4,0,4,6,10,15,30]:
    v=nut.rotate(tuple(cn),tuple(cn+d),ang)
    rots[ang]=round(v.intersect(fused).Volume(),6)
   rec=dict(type=typ,host=host,side=int(idx),id=i+1,added_mm3=round(fused.Volume()-a.Volume(),4),conflicts=conflicts,path=paths,rotations=rots,axis=d.tolist(),nut=cn.tolist(),head=c.tolist(),radial=radial.tolist(),gap=gap)
   debug(' test',paths,rots)
   records.append(rec)
 if apply:
  for k in changed:P[k].exportBrep(str(out/(k+'.brep')))
  write(LOG/(cfg+'防转台.json'),records)
 return records
if __name__=='__main__':
 for c in CONFIGS:run(c)
