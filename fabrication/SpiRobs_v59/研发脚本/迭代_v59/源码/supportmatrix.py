from boreprint import *
from sliceplates import s as exe
from span import check as spans
from toolpaths import audit
import concurrent.futures as cf,subprocess,time
PROFILE=[
 ('wide45',.45,55,17,False,False),
 ('wide60',.60,55,17,False,False),
 ('wide80',.80,55,17,False,False),
 ('wide52',.52,47,5,False,False),
 ('wide70',.70,45,0,True,False),
 ('floor40',.40,55,17,False,True),
 ('wide100',1.,50,0,False,False),
 ('floor60',.60,48,0,False,True),
]
def slicejob(job):
 i,prof=job
 label,xy,ang,enf,no_bridge,bed=prof
 path=TMP/('support_'+label);path.mkdir(exist_ok=True)
 base=read(dest/f'{i}.json')
 cmd=base['settings'][:]
 cmd[cmd.index('--support-material-xy-spacing')+1]=str(xy)
 cmd[cmd.index('--support-material-threshold')+1]=str(ang)
 cmd[cmd.index('--support-material-enforce-layers')+1]=str(enf)
 if no_bridge:cmd[cmd.index('--no-dont-support-bridges')]='--dont-support-bridges'
 if bed:cmd.append('--support-material-buildplate-only')
 g=path/f'{i}.gcode';meta=path/f'{i}.json'
 if not (g.exists() and meta.exists() and read(meta)['settings']==cmd and read(meta)['code']==0):
  a=subprocess.run([str(exe),*cmd,'--output',str(g),str(plates[i])],capture_output=True)
  assert a.returncode==0,(str(cmd),a.stderr[-420:])
  base['settings']=cmd;base['size']=g.stat().st_size;base['code']=a.returncode
  base['sha']=hashlib.sha256(plates[i].read_bytes()+str([str(exe)]+cmd).encode()).hexdigest()
  write(meta,base)
 debug('done',label,i)
 return i,path
def assess(i,path):
 q=extrusion(np.fromfile(path/f'{i}.gcode',np.uint8))
 report={};rows=read(LOG/'腱线逐层试穿.json');mods=path_map(plates[i])
 step=spans(path,i)
 loc=audit(path/f'{i}.gcode',plates[i])
 for k,m in mods.items():
  if i==28 and k not in CONFIGS:continue
  a=rows[str(i)+'_'+k];cfg=a['模型']
  dx,dy,z=a['位置'];rise=read(LOG/'全盘挤出路径核对.json')[i]['首层模型高度']-.20
  d=report[k]=dict(孔内=0,孔边=0,开放=0,本体间隙=999.,本体不通=0,高度=[])
  for j in [1,2,3]:
   b=curve(cfg,j)@rot(a['方向'])+np.array([dx,dy]);res=evaluate(q,b,z)
   d['本体间隙']=min(d['本体间隙'],round(float(res[0,:,0].min()),4))
   d['本体不通']+=int(np.sum(res[0,:,0]<0.))
   zs=np.sort(res[1,:,1][res[1,:,0]<0]);zs=zs[zs>0]
   if len(zs)==0:continue
   centers=b[np.rint(zs*100).astype(int)]
   hits=nearby(m.vertices,m.faces,centers,zs,rise-z)
   cover=(hits<1.).sum(axis=1);interior=cover>=22;partial=cover>=8
   d['孔内']+=int(sum(interior));d['孔边']+=int(sum(partial&~interior));d['开放']+=int(sum(~partial));d['高度'].extend(zs[interior].round(2).tolist())
 report.update(跨度=step,左下区=loc['左下区'],越界=loc['越界'],最小床面余量=min(x['含辅助首层余量']for x in loc['首层'].values()),参考用料=loc['耗材米'])
 debug(path.name,i,'gap',[(k,r['孔内'],r['孔边'],r['开放'],r['本体间隙'])for k,r in report.items() if k in mods and '孔内'in r],step['桥接最长空段'][0],step['悬垂最长空段'][0],loc['耗材米'])
 write(path/f'{i}_result.json',report)
 return report
def main():
 result={}
 jobs=[(26,pr) for pr in PROFILE] if len(sys.argv)==1 else [(int(sys.argv[1]),pr)for pr in PROFILE if pr[0]in sys.argv[2:]]
 with cf.ThreadPoolExecutor(2)as e:
  for i,p in e.map(slicejob,jobs):
   result[p.name]=assess(i,p)
   write(LOG/('支撑参数对比'+str(i)+'.json'),result)
if __name__=='__main__':main()
