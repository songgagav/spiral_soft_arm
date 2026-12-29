from model import *
def modes(cfg):
 return [1,3] if cfg==CONFIGS[0] else [1,2,3,4]
def label(i):return f'arm_module_arm_segment_{i:02d}'
def tongue(z,r=1.45):
 profile=[(-2.,1.68),(-1.20,r),(1.20,r),(2.,1.68),(2.,1.88),(-2.,1.88)]
 ring=cq.Workplane('XZ',origin=(0.,0.,float(z))).polyline(profile).close().revolve(360.,(0.,0.),(1.,0.)).val()
 return zrot(ring,30.)
def measure(cfg):
 import time
 source=load(cfg,[label(i) for i in modes(cfg)]+[f'arm_dovetail_lock_{i:02d}' for i in modes(cfg)])
 folder=TMP/'armfit'/cfg;folder.mkdir(exist_ok=True,parents=True)
 summary={}
 for i in modes(cfg):
  n=label(i);pin=source[f'arm_dovetail_lock_{i:02d}'];b=box(pin);z=(b[2]+b[5])*.5;part=source[n]
  t=time.time();rec=summary[n]={'高度':round(z,6)}
  for desc,r in [('自由',1.45),('就位',1.5)]:
   extra=tongue(z,r)
   q=part.fuse(extra)
   vol=q.Volume(1e-6)-part.Volume(1e-6)
   nominal=(math.pi*(1.65**2-r**2)*2.40+2*math.pi*(1.65**2-(1.65**2+1.65*r+r*r)/3)*.8*(1.65-r)/(1.68-r))
   hit=extra.intersect(pin).Volume()
   good=q.isValid() and len(q.Solids())==1 and abs(vol-nominal)<.03
   debug(cfg,n,desc,round(z,4),round(vol,4),round(nominal,4),round(hit,4),good,round(time.time()-t,1))
   rec[desc]=dict(有效=good,体积变化=round(vol,6),预期=round(nominal,6),销重叠=round(hit,6))
   if good:
    q.exportBrep(str(folder/(n+desc+'.brep')))
  write(folder/'index.json',summary)
 write(D/'P0复查'/(cfg+'燕尾锁销止退带.json'),summary)
if __name__=='__main__':
 for cfg in CONFIGS:measure(cfg)
