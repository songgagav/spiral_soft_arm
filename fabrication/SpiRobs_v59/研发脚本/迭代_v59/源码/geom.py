from pathlib import Path
import math,json,re,sys,hashlib
import numpy as np
import cadquery as cq
V=cq.Vector
R=Path(__file__).resolve().parents[2]
D=R/'迭代_v59'
A=R/'assembly_arm_base_review'
BASE=R/'首件_v56'/'制作'
TMP=D/'临时';LOG=D/'验证'
CONFIGS=['M2006_544mm','M3508_1000mm']
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,data):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data,ensure_ascii=False,indent=1,allow_nan=False),encoding='utf8')
def box(s):
 b=s.BoundingBox()
 return np.array([b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax])
def overlap(b,c,extra=0):
 return np.all(b[:3]<c[3:]+extra) and np.all(b[3:]>c[:3]-extra)
def cache(cfg):
 f=BASE/'试配总装'/(cfg+'试配总装.step')
 p=TMP/cfg;p.mkdir(exist_ok=True,parents=True)
 sig=hashlib.sha256(f.read_bytes()).hexdigest()
 if (p/'index.json').is_file() and read(p/'index.json')['sig']==sig:return read(p/'index.json')
 obj=cq.Assembly.load(str(f));data={}
 for c in obj.children:
  s=c.toCompound();assert c.name not in data
  s.exportBrep(str(p/(c.name+'.brep')))
  data[c.name]=dict(solids=len(s.Solids()),valid=s.isValid(),vol=s.Volume(),box=box(s).tolist())
 write(p/'index.json',dict(sig=sig,data=data));return read(p/'index.json')
def load(cfg,names=None):
 idx=cache(cfg);return {k:cq.Shape.importBrep(str(TMP/cfg/(k+'.brep'))) for k in idx['data'] if names is None or k in names}
def plan(cfg):
 return read(A/'actual_v30'/(cfg+'_plan43.json')),read(A/'manual_v56'/cfg/'目录.json')
def rotated(s,i):return s.rotate((0,0,0),(0,0,1),120*i)
def cyl(o,u,r,l):return cq.Solid.makeCylinder(float(r),float(l),V(*o),V(*u))
def debug(*args):print(*args,flush=True)
if __name__=='__main__':
 for cfg in CONFIGS:
  info=cache(cfg)['data'];debug(cfg,len(info),sum(v['solids'] for v in info.values()),[n for n,v in info.items() if not v['valid']])
