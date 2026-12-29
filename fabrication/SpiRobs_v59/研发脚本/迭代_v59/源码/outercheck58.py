from order import *
from model import final
from seating import annulus,ey
def verify(cfg):
 q=final(cfg)
 report={}
 for i in range(3):
  j=f'{i+1:02d}'
  origin=np.array([110.,0.,12.75])
  shell='output_cartridge_cage_'+j
  def ring(r,R,y,n):
   return rotated(annulus(origin+ey*y,ey,r,R,n),i)
  prev=[shell]
  for label,key,y,length,rin in [('C06','fixed_oil_seal_outboard_',5.,7.,5.05),('C07','fixed_labyrinth_outboard_',12.,1.50,5.5),('C08','fixed_bearing_outer_',13.5,6.,5.05)]:
   part=q[key+j]
   run=36.-y
   sweep=ring(rin,11.,y,run+length)
   # Confirm this envelope encloses the whole actual part. Stop before imposing any extra pressure.
   err=part.cut(sweep).Volume(1.e-6)
   tool=ring(9.85,10.80,y+length,38.)
   hit={k:round(sweep.intersect(q[k]).Volume(1.e-6),7) for k in prev}
   blocked={k:round(tool.intersect(q[k]).Volume(1.e-6),7) for k in prev+[key+j]}
   def coverage(k,t):
    sample=ring(9.85,10.80,t,.04)
    return round(sample.intersect(q[k]).Volume(1.e-6)/sample.Volume(1.e-6),6)
   at_stop=coverage(prev[-1],y-.04);at_tool=coverage(key+j,y+length-.04)
   value=dict(外筒=shell,零件=key+j,起始内端=36.,压入行程=run,就位深度=31-y-length,包络外残余体积=round(err,7),压入路径交叠体积=hit,压套路径交叠体积=blocked,压套环区覆盖率=at_tool,止点环区覆盖率=at_stop)
   report[label+'_'+j]=value
   debug(cfg,label,j,err,hit,blocked,at_stop,at_tool)
   assert err<1e-5 and max(hit.values())<1e-5 and max(blocked.values())<1.e-5 and min(at_tool,at_stop)>.999,(key,j)
   prev.append(key+j)
 write(D/'P0复查'/(cfg+'外轴筒逐件压套与进场.json'),report)
if __name__=='__main__':
 for c in CONFIGS:verify(c)
