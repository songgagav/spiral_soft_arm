from supportmatrix import *
def job(p):
 i,xy,sp,style=p
 label=f'root{int(round(100*xy))}_{int(round(10*sp))}_{style}'
 path=TMP/label;path.mkdir(exist_ok=True)
 base=read(dest/f'{i}.json');cmd=base['settings'][:]
 for k,v in [('xy-spacing',xy),('spacing',sp),('style',style)]:
  cmd[cmd.index('--support-material-'+k)+1]=str(v)
 g=path/f'{i}.gcode';meta=path/f'{i}.json'
 if not(g.exists() and meta.exists()):
  a=subprocess.run([str(exe),*cmd,'--output',str(g),str(plates[i])],capture_output=True)
  assert a.returncode==0,a.stderr[-390:]
  base['settings']=cmd;base['size']=g.stat().st_size;base['code']=0
  base['sha']=hashlib.sha256(plates[i].read_bytes()+str([str(exe)]+cmd).encode()).hexdigest()
  write(meta,base)
 debug('done',label,i)
 return i,path
if __name__=='__main__':
 choices=[(.32,1.6,'snug'),(.37,1.6,'snug'),(.40,1.6,'snug'),(.42,1.6,'snug'),(.45,1.,'snug'),(.4,1.,'snug'),(.45,1.2,'snug'),(.38,1.2,'snug')]
 res={}
 with cf.ThreadPoolExecutor(2)as e:
  for i,p in e.map(job,[(23,*k)for k in choices]):
   res[p.name]=assess(i,p);write(LOG/'长臂根部支撑优化.json',res)
