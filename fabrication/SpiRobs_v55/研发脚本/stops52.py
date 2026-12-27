from cache52 import *
D=R/'试配_v52';O=D/'制作'
def make(P):
 lid='v25_bottom_lid_with_M28_recess';s=P[lid]
 # lateral rails on carrier, local tabs on the end opposite the insertion opening
 tabs=[(-31.7,24,-225.4,1.4,19,4),(30.3,24,-225.4,1.4,19,4),(-16,18.3,-225.4,32,1.4,4),(-24,-20.7,-225.4,20,1.4,4),(17,-38,-217.5,.7,3,4),(44,32,-165.8,7,2,1.5),(26.4,23,-170,5,2,1.65),(26.4,-24,-170,8,6,1.65),(-44.3,-39,-203.8,5,78,.8),(8.6,-24,-198.9,12,48,.9)]
 B={n:box(v) for n,v in P.items()}
 paths=[]
 for f in (R/'首件优化_v44/线束').glob('*坐标.json'):
  for k,x in json.loads(f.read_text('utf8')).items():
   if 'points' in x:paths.append((k,cq.Wire.makePolygon([V(*p) for p in x['points']]),x['radius']))
 for i,t in enumerate(tabs):
  q=cq.Solid.makeBox(*t[3:],V(*t[:3]));b=box(q);h=[]
  for n,v in P.items():
   if n!=lid and intersects(b,B[n]) and hit_volume(q,v)>.001:h.append(n)
  w=[k for k,p,r in paths if q.distance(p)<r+.25]
  a=s.fuse(q).clean();print(i,len(a.Solids()),h,w,flush=True)
  if not h and not w and len(a.Solids())==1 and a.isValid():s=a
 s.exportBrep(str(D/'lid.brep'))
make(load('M2006_544mm'))

