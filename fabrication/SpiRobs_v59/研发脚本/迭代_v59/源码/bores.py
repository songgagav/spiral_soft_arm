from geom import *
from OCP.BRepAdaptor import BRepAdaptor_Surface
def rings(s):
 for f in s.Faces():
  if f.geomType()!='CYLINDER':continue
  z=BRepAdaptor_Surface(f.wrapped).Cylinder()
  yield np.array(z.Location().Coord()),np.array(z.Axis().Direction().Coord()),z.Radius(),np.array([w.Center().toTuple() for w in f.Vertices()])
def unit(a):return a/np.linalg.norm(a)
def run(cfg,P):
 stack=[]
 for k,s in P.items():
  if not ('screw' in k or 'pin_' in k or 'M3x8_stop' in k or 'dowel' in k or 'dovetail_lock' in k):continue
  for i,item in enumerate(s.Solids()):
   fs=sorted(list(rings(item)),key=lambda x:-x[2])
   if not fs:continue
   a,d,r,V=fs[0]
   if len(fs)>1 and 'screw' in k and abs(fs[1][1]@d)>.999:
    c=a+d*((V@d).mean()-a@d);b,e,rad,U=fs[1]
    d=unit(b+e*((U@e).mean()-b@e)-c)
    headlength=np.ptp(V@d);bodylength=np.ptp(U@d)
    o=c+d*headlength/2
   else:
    o=a+d*((V@d).min()-a@d);headlength=0;rad=r;bodylength=np.ptp(V@d)
    if 'set_screw' in k or 'stop' in k:
     o+=bodylength*d;d=-d
   stack.append(dict(name=k,no=i+1,origin=o,axis=d,r=rad,l=bodylength,rh=r,h=headlength,holes=[]))
 x=np.array([b['origin'] for b in stack]);u=np.array([b['axis'] for b in stack])
 for k,s in P.items():
  if 'screw' in k or 'pin_' in k or 'M3x8_stop' in k:continue
  for a,d,r,V in rings(s):
   if r>7.5:continue
   diff=np.linalg.norm(np.cross(x-a,d),axis=1)
   for j in np.flatnonzero((diff<.12)&(np.abs(u@d)>.99999)):
    b=stack[j];px=(V-x[j])@u[j];mn,mx=px.min(),px.max()
    if mn>b['l']+8 or mx<-b['h']-5:continue
    b['holes'].append([k,*[round(float(w),4) for w in (2*r,mn,mx,diff[j])]])
 for b in stack:
  for k in ('origin','axis'):b[k]=b[k].round(6).tolist()
  for k in ('r','l','rh','h'):b[k]=round(b[k],5)
  b['holes'].sort(key=lambda x:x[2])
  if b['no']==1 and not b['name'].endswith(('_02','_03','_04','_05','_06')):debug(b['name'],b['l'],[(n,r,start,end) for n,r,start,end,e in b['holes']])
 write(LOG/(cfg+'同轴孔.json'),stack);return stack
if __name__=='__main__':
 for cfg in CONFIGS:run(cfg,load(cfg))
