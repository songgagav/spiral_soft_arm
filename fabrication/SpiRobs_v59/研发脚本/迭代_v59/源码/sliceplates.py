from geom import *
import concurrent.futures as cf,subprocess,time
SRC=D/'制作';dest=TMP/'slicedG';dest.mkdir(exist_ok=True)
s=next((R/'首件优化_v43/slicer').rglob('prusa-slicer-console.exe')).resolve()
plates=sorted(SRC.rglob('*.3mf'))
def job(pair):
 i,f=pair;g=dest/f'{i}.gcode';log=dest/f'{i}.txt'
 cmd=[str(s),'--export-gcode','--dont-arrange','--bed-shape','0x0,256x0,256x256,0x256','--max-print-height','256','--nozzle-diameter','0.4','--layer-height','0.2','--first-layer-height','0.2','--filament-diameter','1.75','--skirts','0','--threads','3','--support-material','--no-dont-support-bridges','--no-thick-bridges','--brim-width','4','--perimeters','3','--support-material-interface-layers','3','--support-material-spacing','1.6','--support-material-threshold','55','--bridge-angle','90','--support-material-enforce-layers','17','--support-material-contact-distance','0.16','--support-material-style','snug','--support-material-xy-spacing','0.22','--fill-pattern','rectilinear','--fill-density','25%']
 if 'TPU' in f.name:
  cmd[cmd.index('--support-material-xy-spacing')+1]='0.45'
  if 'TPU_01' in f.name and '1000mm' in str(f):cmd.extend(['--support-material-interface-spacing','0.10'])
 if 'TPU_02' in f.name:
  if '1000mm' in str(f):cmd[cmd.index('--bridge-angle')+1]='45'
  cmd+=['--raft-layers','3','--raft-expansion','4','--raft-first-layer-expansion','3']
 if '横放' in f.name:
  cmd[cmd.index('--first-layer-height')+1]='0.1'
  cmd[cmd.index('--layer-height')+1]='0.1'
  cmd+=['--fill-pattern','rectilinear','--fill-density','100%']
 p=str(f.relative_to(SRC))
 sig=hashlib.sha256(f.read_bytes()+str(cmd).encode()).hexdigest()
 cache=dest/f'{i}.json'
 if cache.is_file() and g.is_file() and read(cache)['sha']==sig and g.stat().st_size==read(cache)['size'] and read(cache)['code']==0:return read(cache)
 start=time.time();a=subprocess.run(cmd+['--output',str(g),str(f)],capture_output=True)
 txt=(a.stdout+a.stderr).decode('utf8','replace');log.write_text(txt,'utf8')
 r=dict(idx=i,plate=p,code=a.returncode,size=g.stat().st_size if g.exists() else 0,sha=sig,settings=cmd[1:],version=txt.splitlines()[0] if txt else '',seconds=round(time.time()-start,1));write(cache,r)
 debug(i,p,r['code'],r['size'],r['seconds'],txt[-240:] if a.returncode else 'OK');return r
if __name__=='__main__':
 pairs=list(enumerate(plates));pairs.sort(key=lambda q:(0 if '横放' in q[1].name else 1 if 'TPU_02' in q[1].name else 2,q[0]))
 if len(sys.argv)>1:pairs=[o for o in pairs if o[0] in map(int,sys.argv[1:])]
 with cf.ThreadPoolExecutor(2) as ex:data=list(ex.map(job,pairs))
 if len(data)==len(plates):write(LOG/'切片参数.json',sorted(data,key=lambda v:v['idx']))
 assert all(a['code']==0 and a['size']>0 for a in data)
