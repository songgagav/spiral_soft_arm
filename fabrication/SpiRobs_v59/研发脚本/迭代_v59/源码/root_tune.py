import sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE.parent/'迭代_v57/源码'))
from supportmatrix import *
def trial(d):
 i,xy,angle,support,iface=d;tag='R%d-%s-%d-%d-%d'%(i,round(1000*xy),angle,support,iface)
 path=HERE/'临时'/tag;path.mkdir(exist_ok=True)
 base=read(dest/f'{i}.json');cmd=base['settings'][:]
 for k,v in [('xy-spacing',xy),('threshold',support),('interface-layers',iface)]:
  cmd[cmd.index('--support-material-'+k)+1]=str(v)
 cmd[cmd.index('--bridge-angle')+1]=str(angle)
 g=path/f'{i}.gcode';meta=path/f'{i}.json'
 if not(g.exists() and meta.exists() and read(meta)['settings']==cmd):
  proc=subprocess.run([str(exe),*cmd,'--output',str(g),str(plates[i])],capture_output=True)
  assert proc.returncode==0,proc.stderr[-300:]
  base['settings']=cmd;base['size']=g.stat().st_size;base['code']=0
  base['sha']=hashlib.sha256(plates[i].read_bytes()+str([str(exe)]+cmd).encode()).hexdigest();write(meta,base)
 debug('sliced',tag)
 return i,path
if __name__=='__main__':
 res={}
 trials=[(23,x,90,55,3)for x in (.425,.43,.435,.44,.445)] + [(23,.45,a,t,u) for a,t,u in [(45,55,3),(0,55,3),(90,65,3),(90,50,3),(90,55,2),(90,55,4)]]
 with cf.ThreadPoolExecutor(2)as e:
  for i,path in e.map(trial,trials):
   v=path/f'{i}_result.json';res[path.name]=read(v) if v.exists() else assess(i,path)
   write(HERE/'P0复查/长臂首盘支撑参数筛选.json',res)
