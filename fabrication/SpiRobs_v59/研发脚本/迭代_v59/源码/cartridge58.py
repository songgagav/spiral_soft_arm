from model import *
from seating import annulus
def make(cfg,Q):
 out={};log={}
 s=TMP/'cartridge58'/cfg;s.mkdir(exist_ok=True,parents=True)
 for i in range(3):
  name='output_cartridge_cage_%02d'%(i+1)
  part=Q[name]
  pt=np.array([110.,0.,12.75])
  def loc(q):return rotated(q,i)
  # Remove the two 0.01 mm radial steps and seat the three members against the same axial datum.
  material=loc(annulus(pt+4.90*ey,ey,8.8,11.30,15.3))
  stock=part.fuse(material)
  finalbore=loc(cyl(pt+5.*ey,ey,11.,26.2))
  relief=loc(cyl(pt+19.75*ey,ey,11.20,11.7))
  lead=loc(cq.Solid.makeCone(11.,11.20,.25,V(*(pt+19.5*ey)),V(*ey)))
  mouth=loc(cq.Solid.makeCone(11.20,11.58,.38,V(*(pt+30.70*ey)),V(*ey)))
  new=stock.cut(finalbore).cut(relief).cut(lead).cut(mouth).clean()
  assert new.isValid()and len(new.Solids())==1
  new.exportBrep(str(s/(name+'.brep')));out[name]=new
  q=log[name]=dict(原体积=round(part.Volume(),4),新体积=round(new.Volume(),4))
  q['压入轨迹']={}
  for k,y,r in [('C06',5.,5.05),('C07',12.,5.5),('C08',13.5,5.05)]:
   test=loc(annulus(pt+ey*y,ey,r,11.,54.-y))
   x=test.intersect(new).Volume()
   q['压入轨迹'][k]=round(x,7)
   assert x<.0001,(k,x)
  q['承托环']=round(loc(annulus(pt+4.95*ey,ey,9.,10.95,.05)).intersect(new).Volume()/(np.pi*(10.95**2-9**2)*.05),6)
  assert q['承托环']>.999
 P={**Q,**out};bb={k:box(y)for k,y in P.items()}
 for k,v in out.items():
  h=sweepcheck(v,{n:x for n,x in P.items()if n!=k},bb)
  log[k]['重叠']=h;debug(cfg,k,log[k])
  assert not h
 write(s/'index.json',log);write(D/'P0复查'/(cfg+'外轴筒三件同孔.json'),log)
if __name__=='__main__':
 from model import before_cartridge
 for cfg in CONFIGS:make(cfg,before_cartridge(cfg))
