import sys
from pathlib import Path
HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE.parent/'迭代_v57/源码'))
from supportmatrix import *
def trial(d):
 i,xy,z,space,ang,style=d;tag=f'T{i}-{int(xy*1000)}-{int(z*100)}-{int(space*100)}-{ang}-{style}'
 path=HERE/'临时'/tag;path.mkdir(exist_ok=True)
 base=read(dest/f'{i}.json');cmd=base['settings'][:]
 for k,v in [('xy-spacing',xy),('style',style),('contact-distance',z),('angle',ang),('interface-spacing',space)]:
  arg='--support-material-'+k
  if arg in cmd:cmd[cmd.index(arg)+1]=str(v)
  else:cmd.extend([arg,str(v)])
 g=path/f'{i}.gcode';meta=path/f'{i}.json'
 if not(g.exists() and meta.exists() and read(meta)['settings']==cmd):
  proc=subprocess.run([str(exe),*cmd,'--output',str(g),str(plates[i])],capture_output=True)
  if proc.returncode:debug(proc.stderr[-300:]);return i,None
  base['settings']=cmd;base['size']=g.stat().st_size;base['code']=0
  base['sha']=hashlib.sha256(plates[i].read_bytes()+str([str(exe)]+cmd).encode()).hexdigest();write(meta,base)
 return i,path
if __name__=='__main__':
 res={}
 trials=[(23,.45,.16,x,a,'snug')for x in [.08,.2]for a in [0,30,45,60,90]]+[(23,.45,z,s,a,'grid')for z in [.16,.2]for s,a in [(.12,0),(.20,45)]]
 with cf.ThreadPoolExecutor(2)as e:
  for i,path in e.map(trial,trials):
   if path is None:continue
   v=path/f'{i}_result.json';res[path.name]=read(v) if v.exists() else assess(i,path)
   write(HERE/'P0复查/长臂首盘支撑端面筛选.json',res)
