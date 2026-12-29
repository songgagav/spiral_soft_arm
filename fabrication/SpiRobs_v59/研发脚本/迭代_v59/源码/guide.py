from model import *
def guide():
 stock=block(66,-6,-5.1,18,12,9.4)
 h=[.500,.500,.500,.530,.6491,.8871,1.2576,1.6994,2.0816,2.3329,2.4329]
 # Cross sections follow the original cord path. Vertical printing keeps the lumen open.
 rings=[]
 for j in range(-10,11):
  x=75+j;z=h[abs(j)];r=1.1+{8:.04,9:.32,10:.70}.get(abs(j),0.)
  rings.append(cq.Wire.makeCircle(r,V(x,0,z),V(1,0,0)))
 bore=cq.Solid.makeLoft(rings,ruled=False)
 v=stock.cut(bore)
 assert v.isValid() and len(v.Solids())==1
 return v
def trial():
 v=guide();v.exportBrep(str(TMP/'guide.brep'))
 for cfg in CONFIGS:
  P=final(cfg);B={n:box(s) for n,s in P.items()};rep=[]
  for i in range(3):
   tag='%02d'%(i+1);name=f'fixed_tendon_guide_{tag}';q=rotated(v,i);w=P[f'continuous_tendon_{tag}']
   hits=sweepcheck(q,{n:s for n,s in P.items() if n!=name},B)
   old=P[name]
   report={'外形差':float(np.max(np.abs(box(q)-box(old)))),'体积':q.Volume(),'实体穿透':hits,'线侧间隙':q.distance(w),'压环间隙':q.distance(P['root_top_clamp'])}
   debug(cfg,tag,report)
   rep.append(report)
  write(LOG/(cfg+'导向块.json'),rep)
if __name__=='__main__':trial()
