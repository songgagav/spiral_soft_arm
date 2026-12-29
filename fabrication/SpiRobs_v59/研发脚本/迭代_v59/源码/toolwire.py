from transit import *
def alltools(cfg):
 C,W=combine(cfg);u,l,cu,cl=banks(cfg)
 out=[]
 for r in read(LOG/(cfg+'逐钉工具空间.json')):
  s=r['步骤']
  # No harness has been laid on the frame until the two motor halves arrive.
  if s not in ['D10','D11','D13','D14','E07','F14'] and s[0] not in 'GHJ':continue
  if s[0] in 'DE':pl,wi=cu,u
  else:pl,wi=C,W
  p=np.array(r['起点']);v=np.array(r['工具向外']);v=unit(v)
  def check(l):
   obs={}
   for tag,start,stop,h in [('杆',.04,l,r['批杆直径']/2.),('握',l,l+88,22.)]:
    shape=cyl(p+v*start,v,h,stop-start);b=box(shape)
    for n,ob in pl.items():
     if overlap(b,box(ob),.5):
      g=shape.distance(ob)
      if g<.4:obs[tag+n]=round(g,3)
    for n,d in wi.items():
     q=d['p'];a=d['r']
     if not overlap(b,np.r_[q.min(axis=0),q.max(axis=0)],a+.6):continue
     g=shape.distance(CADwire(q))-a
     if g<.4:obs[tag+n]=round(g,3)
   return obs
  y=r['可选杆长']or r['杆长'];g=check(y)
  out.append(dict(步骤=s,件=r['件'],序=r['序号'],杆长=y,近邻=g,触线=any(v<.001 for v in g.values())))
  if g:debug(cfg,s,r['件'],r['序号'],g)
 write(P0/(cfg+'带线工具空间.json'),out)
 debug(cfg,len(out),sum(x['触线']for x in out))
if __name__=='__main__':
 for cfg in CONFIGS:alltools(cfg)
