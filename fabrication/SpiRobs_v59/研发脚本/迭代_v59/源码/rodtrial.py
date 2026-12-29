from printedfit import *
from supportmatrix import exe,subprocess,audit,spans
def run():
 report=[]
 for z0,z,w in [(.1,.1,0.),(.15,.15,0.),(.12,.12,0.),(.1,.1,-.02),(.1,.1,-.04),(.1,.1,-.015),(.12,.12,-.02)]:
  folder=TMP/f'横销_{z0}_{z}_{w}';folder.mkdir(exist_ok=True)
  for i in [22,25]:
   opt=read(dest/f'{i}.json')['settings'][:]
   opt[opt.index('--first-layer-height')+1]=str(z0)
   opt[opt.index('--layer-height')+1]=str(z)
   opt+=['--xy-size-compensation',str(w)]
   g=folder/f'{i}.gcode'
   if not g.is_file():
    a=subprocess.run([str(exe),*opt,'--output',str(g),str(plates[i])],capture_output=True)
    assert a.returncode==0,a.stderr
   write(folder/f'{i}.json',dict(settings=opt))
  result=main(folder);side=min(v['侧孔最差相位间隙']for k,v in result.items() if v['销序']%2==1)
  top=max(v['止退处估算径向变形范围'][1]for k,v in result.items()if v['销序']%2==1)
  sp=spans(folder,25);row=dict(层高=z,外扩=w,最小余量=side,止退最大挤入=top,跨度=sp)
  debug('TRIAL',row);report.append(row);write(LOG/'细层横销对比.json',report)
if __name__=='__main__':run()
