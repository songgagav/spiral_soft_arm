from coupling59 import *
from gear import current,convert,prep,rotated,ORIGIN
from geom import debug
import numpy as np
def screen(c):
 d=D/'传动相交'/c
 d.mkdir(parents=True,exist_ok=True)
 cfg=current(c)
 res={}
 for j in range(3):
  g1,g2=prep(c,j)
  a,b=map(convert,(g1,g2))
  assert min(a.volume(),b.volume())>100
  def local(k):return rotated(cfg[k+f'_0{j+1}'],-j)
  shaft=local('fixed_output_shaft')
  # Output journal vs stationary groups, evaluated directly on the nominal solids.
  limits={}
  for k in ['fixed_oil_seal_drive_side','fixed_oil_seal_outboard','fixed_bearing_inner','fixed_bearing_outer','fixed_labyrinth_outboard','drive_seal_carrier','output_shaft_inner_sleeve','fixed_wet_spool']:
   g=local(k)
   z=g.BoundingBox()
   limits[k]=dict(间距mm=round(shaft.distance(g),6),交叠立方毫米=round(shaft.intersect(g).Volume(),8),轴段mm=[round(z.ymin,3),round(z.ymax,3)])
  res[str(j+1)]=dict(输出轴直态与名义间距=limits,齿面={})
  for k in CMD:
   p,h,s,y=load(c,k)
   deg=np.degrees(h[:,j,3:5])
   overlap=np.array([(a.rotate((0.,0.,float(x)))^b.rotate((0.,float(t),0.))).volume() for x,t in deg])
   assert np.isfinite(overlap).all()
   res[str(j+1)]['齿面'][k]=dict(最大相交立方毫米=peak(overlap),大于万分之一立方毫米帧=int((overlap>.0001).sum()))
   np.savetxt(d/(str(j+1)+'_'+k+'.csv'),np.column_stack((T,deg,overlap)),fmt='%.10g',delimiter=',',header='t_s,pinion_deg,bevel_deg,common_mm3',comments='')
  debug(c,j,max(r['最大相交立方毫米'] for r in res[str(j+1)]['齿面'].values()),[(k,limits[k]['间距mm']) for k in limits])
 js(d/'复查.json',res)
if __name__=='__main__':screen(CFG[int(sys.argv[1])])

