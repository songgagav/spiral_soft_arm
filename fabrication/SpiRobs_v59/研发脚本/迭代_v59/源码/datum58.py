from seating import *
from outshift import shift
def adapt(P):
 # Nominal pilot values, before adding production tolerances. Preserve shaft flats and all stock screws.
 Q=shift(P,.125)
 O=np.array([110.,-29.,0.]);T=np.array([110.,0.,12.75]);out={}
 for i in range(3):
  def apply(s):return rotated(s,i)
  key=lambda s:s+'_%02d'%(i+1)
  def join(k,s):
   x=Q[k]
   y=x.fuse(apply(s)).clean()
   assert len(y.Solids())==1 and y.isValid(),(k,x.Volume(),y.Volume())
   debug(k,round(y.Volume(1e-6)-x.Volume(1e-6),5))
   Q[k]=y
  def collar(base,u,length):
   return annulus(base,u,4.01,4.18,length).cut(block(113.32,-80.,-23.,12.,75.,50.))
  # Only the overlapping cylindrical pilot is tightened. Keep the through D flat and the radial screw path clear.
  n=key('fixed_bevel_input_envelope')
  join(n,collar(O-12.125*ez,ez,14.10))
  join(n,annulus(O-22.95*ez,ez,5.11,6.12,.20))
  join(key('fixed_shaft'),annulus(O-35.32*ez,ez,4.90,6.12,.295))
  # Sleeve 7.00 mm overall. 0.98 mm shoulder set back 0.02 mm from the end of the inboard bearing.
  join(key('output_shaft_inner_sleeve'),annulus(T-54.98*ey,ey,4.94,6.12,.20))
  # Leave the lead-in relief at the round portion of the output shaft untouched.
  n=key('fixed_bevel_output_envelope')
  join(n,collar(T-54.*ey,ey,9.375))
  for root in ['fixed_bevel_input_envelope','fixed_bevel_output_envelope','M3x8_stop_1','fixed_shaft','output_shaft_inner_sleeve']:
   out[key(root)]=Q[key(root)]
 return Q,out
def run(cfg):
 P=before_datum(cfg);Q,out=adapt(P)
 bb={k:box(y)for k,y in Q.items()}
 meta={}
 folder=TMP/'datum58'/cfg;folder.mkdir(parents=True,exist_ok=True)
 for k,v in out.items():
  assert v.isValid() and len(v.Solids())==1
  h=sweepcheck(v,{n:x for n,x in Q.items()if n!=k},bb)
  if h:debug('HIT',k,h)
  v.exportBrep(str(folder/(k+'.brep')))
  meta[k]=dict(干涉=h,前体积=round(P[k].Volume(),6),体积=round(v.Volume(),6),范围=bb[k].round(5).tolist())
 write(folder/'index.json',meta)
 write(D/'P0复查'/(cfg+'轮位与轴肩.json'),meta)
 debug(cfg,'done',len(meta),sum(bool(r['干涉']) for r in meta.values()))
if __name__=='__main__':
 for cfg in CONFIGS:run(cfg)
