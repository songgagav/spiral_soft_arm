from geom import *
from model import final,before_datum
from functools import lru_cache
@lru_cache(maxsize=2)
def current(cfg):return before_datum(cfg) if "baseline" in sys.argv else final(cfg)
import manifold3d as md,trimesh as tm
def convert(s,ang=.08):
 v,f=s.tessellate(.012,ang)
 m=tm.Trimesh([q.toTuple() for q in v],f)
 return md.Manifold(md.Mesh(np.array(m.vertices,'float32'),np.array(m.faces,'uint32')))
ORIGIN=np.array([110.,-29.,12.75])
def prep(cfg,i,extra=False):
 j=f'_{i+1:02d}';names=['fixed_bevel_input_envelope','fixed_bevel_output_envelope']
 if extra:names+=['fixed_shaft','fixed_output_shaft','M3x8_stop_0','M3x8_stop_1']
 p=current(cfg)
 return [rotated(p[n+j],-i).translate(tuple(-ORIGIN)) for n in names]
def rot(s,k,a):return s.rotate((0,0,0),k,a)
def test():
 allrows={}
 for cfg in CONFIGS:
  for i in range(3):
   name=cfg+'_'+str(i+1)
   gs=prep(cfg,i)
   a,b=map(convert,gs)
   assert not a.is_empty() and not b.is_empty() and a.status()==b.status()==md.Error.NoError
   debug(name,[x.Volume() for x in gs],a.num_tri(),b.num_tri())
   rows=[]
   for t in range(720):
    u=t*.5;x=a.rotate((0,0,u));y=b.rotate((0,-u,0));vol=(x^y).volume()
    rows.append([u,vol])
   debug(name,'max',max(rows,key=lambda x:x[1]),'interferences',sum(v>.0001 for t,v in rows))
   allrows[name]=rows;write(LOG/('原轮位齿面一周.json' if 'baseline' in sys.argv else '齿面一周初筛.json'),allrows)
 if allrows:
  gs=prep(CONFIGS[0],0)
  for ang in [0,max(next(iter(allrows.values())),key=lambda x:x[1])[0],3.,8.,11.]:
   x=rot(gs[0],(0,0,1),ang);y=rot(gs[1],(0,1,0),-ang)
   debug(ang,'exact',x.intersect(y).Volume(),x.distance(y))
if __name__=='__main__':test()
