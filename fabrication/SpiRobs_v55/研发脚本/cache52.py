from scene_manual_v43 import *
import sys
out=R/'试配_v52/缓存'
def load(cfg):
 path=out/cfg;path.mkdir(exist_ok=True,parents=True)
 if not (path/'index.json').exists():
  a=cq.Assembly.load(str(R/'试配_v51/制作/总装'/(cfg+'.step')))
  p={re.sub(r'^fixed_bevel_(input|output)_(\d+)$',r'fixed_bevel_\1_envelope_\2',c.name):c.toCompound() for c in a.children}
  for n,t in p.items():t.exportBrep(str(path/(n+'.brep')))
  (path/'index.json').write_text(json.dumps({n:len(t.Solids()) for n,t in p.items()}))
  return p
 return {n:cq.Shape.importBrep(str(path/(n+'.brep'))) for n in json.loads((path/'index.json').read_text())}
if __name__=='__main__':
 for cfg in sys.argv[1:]:
  p=load(cfg);print(cfg,len(p),sum(len(s.Solids()) for s in p.values()),[n for n,s in p.items() if not s.isValid()],flush=True)

