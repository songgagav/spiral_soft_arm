from cache52 import *
import itertools
for f in (R/'复核_v53').glob('*候选路径.json'):
 wires=[(k,cq.Wire.makePolygon([V(*p) for p in x['points']]),x['radius']) for k,x in json.loads(f.read_text('utf8')).items() if 'points' in x]
 print(f.name,len(wires),flush=True)
 for (k,a,r),(l,b,s) in itertools.combinations(wires,2):
  if not intersects(box(a)+np.r_[-np.ones(3),np.ones(3)]*(r+s+.1),box(b)):continue
  g=a.distance(b)-r-s
  if g<.1:print(k,l,round(g,4),flush=True)
 P=load(f.name.split('候选')[0])
 for n,v in P.items():
  if ('screw' in n and ('cover' in n or 'cap' in n or 'sleeve' in n)) or 'spool_drive_pin' in n:
   print(n,len(v.Solids()),round(v.Solids()[0].Volume(),2),flush=True)
