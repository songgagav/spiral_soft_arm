from pinprint58 import assess,plates,TMP,write,debug,read
from objectrules import testobj
import supportmatrix
import concurrent.futures as cf
import traceback
def tryone(job):
 i,xy,angle,spacing=job
 tag='销孔复切_%d_%03d_%03d_%03d'%(i,round(xy*100),angle,round(spacing*100))
 folder=TMP/tag
 if (folder/'summary.json').exists():return read(folder/'summary.json')
 opts={'support_material_xy_spacing':xy,'support_material_angle':angle,'support_material_interface_spacing':spacing}
 try:
  testobj(i,[('',opts)],tag)
  rec=assess(i,folder)
  write(folder/'pins.json',rec)
  support=sum(v['成形'].get('支撑',{}).get('疑点线段',0) for v in rec.values())
  body=sum(v['成形'].get('本体',{}).get('疑点线段',0)for v in rec.values()if not v['压紧段'])
  cord=supportmatrix.assess(i,folder)
  write(folder/'cord.json',cord)
  row=read(folder/'rows.json')['跨度']
  r=dict(参数=job,路径=tag,支撑=support,横孔侧壁=body,桥接=row['桥接最长空段'],悬垂=row['悬垂最长空段'])
  debug('PIN_MATRIX',r);write(folder/'summary.json',r)
  return r
 except Exception:
  traceback.print_exc();return dict(参数=job,异常=True)
def run():
 jobs=[(i,xx,angle,space if space is not None else .1 if i==23 else 0.) for xx,angle,space in [(.55,0,None),(.70,0,None),(.45,30,None),(.45,60,None),(.55,45,.1),(.85,0,None),(.60,90,.15),(.5,0,.2),(.45,90,.1)]for i in [27,24,23]]
 report=[]
 with cf.ThreadPoolExecutor(2)as pool:
  for v in pool.map(tryone,jobs):
   report.append(v);write(TMP/'横孔参数复切.json',report)
if __name__=='__main__':run()
