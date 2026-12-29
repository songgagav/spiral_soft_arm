from tpu_refine import *
def widths(d):
 i,xy,width,space,perim=d;tag=f'W{i}-{round(1000*xy)}-{round(width*1000)}-{round(space*1000)}-{round(perim*1000)}'
 path=HERE/'临时'/tag;path.mkdir(exist_ok=True)
 base=read(dest/f'{i}.json');cmd=base['settings'][:]
 for k,v in [('support-material-xy-spacing',xy),('support-material-extrusion-width',width),('support-material-interface-spacing',space),('external-perimeter-extrusion-width',perim)]:
  if v==0:continue
  arg='--'+k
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
 jobs=[(23,.45,w,s,0) for w in [.36,.38,.42,.44,.46,.48] for s in [.1,.16,.22]]+[(23,.45,0,x,0)for x in [.05,.10,.11,.13,.14,.16,.18,.24,.26]]+[(23,x,0,.12,0)for x in [.446,.447,.448,.449,.46,.47,.48]]
 with cf.ThreadPoolExecutor(2)as e:
  for i,path in e.map(widths,jobs):
   if path is None:continue
   v=path/f'{i}_result.json';res[path.name]=read(v) if v.exists() else assess(i,path)
   write(HERE/'P0复查/长臂首盘线宽筛选.json',res)
