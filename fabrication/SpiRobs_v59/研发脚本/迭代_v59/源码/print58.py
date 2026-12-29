from objectrules import *
from sliceplates import job
from toolpaths import main as all_audit
import cordprint, boreprint, printaudit, shutil
def addprops(i):
 off={'support_material':0,'support_material_enforce_layers':0}
 opts=dict(support_material_xy_spacing=.95,support_material_enforce_layers=0,support_material_spacing=1.,support_material_threshold=15,dont_support_bridges=1)
 if i in [23,24,27]:
  from pincandidate import settings
  rules=settings(i,0)
 elif i in [0,29]:rules=[('光筒线盘',opts),('固定导向块',off)]
 else:
  opt=dict(support_material_xy_spacing=.45)
  if i==23:opt['support_material_interface_spacing']=.10
  rules=[('',opt)]+([('燕尾横孔',off)] if i==28 else [])
 p=plates[i]
 dst=configure(i,rules,TMP/('production'+str(i)));source=path_map(p);target=path_map(dst)
 assert set(source)==set(target)
 for k,x in source.items():
  assert np.array_equal(x.vertices,target[k].vertices)and np.array_equal(x.faces,target[k].faces)
 if i in [23,24,26,27]:
  import blockpaint
  painted=dst.parent/'painted.3mf'
  blockpaint.paint(i,painted,src=dst)
  dst=painted
  reloaded=path_map(dst)
  for k,x in source.items():
   assert np.array_equal(x.vertices,reloaded[k].vertices)and np.array_equal(x.faces,reloaded[k].faces)
 shutil.copyfile(dst,p)
 return rules
def checkspool(i):
 q=extrusion(np.fromfile(dest/f'{i}.gcode',np.uint8))
 from windingprint import radial
 items={}
 for j in range(3 if i==0 else 1):
  x=144+39*j;y=230;z=3.5;rec=items[f'线盘{j+1}']={}
  for k,t,r,l in [('穿线孔',-6.8,.25,7.8),('承力销孔',0.,1.25,10.15)]:
   rec[k]=radial(q,x-l,x+l,y+t,z-(1.20 if k=='穿线孔'else 0.),r)
  h=[.50,.50,.50,.53,.6491,.8871,1.2576,1.6994,2.0816,2.3329,2.4329]
  vals=np.arange(1900)*.01;ctr=np.full((1900,2),np.nan)
  ctr[:1801,0]=22+36*j+4.3-np.interp(np.abs(vals[:1801]-9.),np.arange(11),h)
  ctr[:1801,1]=230.
  rec['导向块']={}
  for title,v in zip(['本体','支撑'],evaluate(q[q[:,4]<=18.],ctr,0.)):
   w=v[np.argmin(v[:,0])]
   if w[0]<999.:rec['导向块'][title]=[round(float(w[0]),4),int(sum(v[:,0]<0.))]
  debug('孔道',i,j,[(k,[(s,y['矩形料道余量'])for s,y in rec[k].items()])for k in ['穿线孔','承力销孔']],rec['导向块'])
 return items
def run(refresh=True):
 specs={}
 if refresh:
  for i in [0,23,24,26,27,28,29]:specs[plates[i].name+str(i)]=addprops(i)
  write(LOG/'按对象支撑设置.json',specs)
 with cf.ThreadPoolExecutor(2)as ex:data=list(ex.map(job,enumerate(plates)))
 assert all(x['code']==0 for x in data)
 write(LOG/'切片参数.json',data)
 printaudit.check()
 all_audit()
 info=[spans(dest,i)for i in range(len(plates))]
 write(LOG/'逐层承托复核.json',info)
 cordprint.run();boreprint.inspect()
 report={}
 for i in [23,24,26,27,28]:
  report[info[i]['盘']]=assess(i,dest)
 for i in [0,29]:
  res=checkspool(i)
  report['通用01'if i==0 else '刚性试片']=dict(通孔=res,复切=dict(跨度=info[i],打印路径=read(LOG/'全盘挤出路径核对.json')[i]))
  debug(i,info[i])
 write(LOG/'最终支撑方案.json',report)
 for k,v in report.items():
  if '通孔' in v:
   for d in v['通孔'].values():
    assert d['导向块']['本体'][1]==0 and '支撑'not in d['导向块']
    assert all(a['疑点线段']==0 for o in ['穿线孔','承力销孔']for a in d[o].values())
  else:assert all(a['孔内']==0 and a['本体不通']==0 for a in v.values()if isinstance(a,dict)and '孔内'in a)
 debug('复切通过',len(plates))
if __name__=='__main__':run()
