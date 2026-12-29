from pinmatrix import *
from objectrules import configure,exe,subprocess,dest,spans,audit,hashlib
def settings(i,mode=0):
 entries={23:[1,4],24:[2,3,5],27:[2,3,4]}[i]
 rules=[]
 for n in entries:
  base=(i,n)in [(23,1),(27,3)]
  xy=.45 if base else (.7 if mode in [0,1,2,3] else .66)
  sa=0 if base else [0,45,0,30,90,45][mode]
  spacing=.1 if i==23 or (not base and mode in [1,2,3,4,5]) else .0
  opts=dict(support_material_xy_spacing=xy,support_material_angle=sa,support_material_interface_spacing=spacing)
  if i==23 and n==4:opts['bridge_angle']=[180,0,135,45,180,0][mode]
  rules.append(('柔性臂段 %02d'%n,opts))
 return rules
def trial(job):
 i,mode=job
 tag='锁孔新方案_%d_%d'%job;folder=TMP/tag
 if (folder/'summary.json').exists():return read(folder/'summary.json')
 opts=settings(i,mode)
 try:
  testobj(i,opts,tag)
  rec=assess(i,folder)
  write(folder/'pins.json',rec)
  support=sum(v['成形'].get('支撑',{}).get('疑点线段',0) for v in rec.values())
  body=sum(v['成形'].get('本体',{}).get('疑点线段',0)for v in rec.values()if not v['压紧段'])
  cord=supportmatrix.assess(i,folder)
  write(folder/'cord.json',cord)
  row=read(folder/'rows.json')['跨度']
  r=dict(参数=job,对象=opts,路径=tag,支撑=support,横孔侧壁=body,桥接=row['桥接最长空段'],悬垂=row['悬垂最长空段'],腱孔内=sum(v['孔内']for k,v in cord.items()if '臂段'in k),孔边=sum(v['孔边']for k,v in cord.items()if '臂段'in k))
  debug('RETEST',job,support,body,r['桥接'][0],r['悬垂'][0],r['腱孔内'],r['孔边']);write(folder/'summary.json',r)
  return r
 except Exception:
  traceback.print_exc();return dict(参数=job,异常=True)
def compare():
 jobs=[(i,m) for m in [0,1,2,3,4,5] for i in [23,27,24] if not(i in [24,27] and m in [2,3])]
 data=[]
 with cf.ThreadPoolExecutor(2)as pool:
  for v in pool.map(trial,jobs):
   data.append(v);write(TMP/'锁孔按件复切.json',data)
if __name__=='__main__':compare()
