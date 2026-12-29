from pinprint58 import *
from objectrules import configure
from sliceplates import job
from zipfile import ZipFile,ZIP_DEFLATED
import re,shutil
def paint(i,dst,src=None,ref=None,token='8',delta=.0):
 f=plates[i]if src is None else src;ref=ref or read(LOG/'腱线逐层试穿.json')
 meshes=path_map(f)
 with ZipFile(f)as z:
  raw='3D/3dmodel.model'
  model=re.sub(rb' (?:slic3rpe:custom_supports|paint_supports)="[^"]+"',b'',z.read(raw))
  if b'xmlns:slic3rpe' not in model:model=model.replace(b'<model ',b'<model xmlns:slic3rpe="http://schemas.slic3r.org/3mf/2017/06" ',1)
  def patch(hit):
   obj=hit[0];name=re.search(rb'name="([^"]+)"',obj)[1].decode('utf8')
   if not name.startswith('柔性臂段'):return obj
   m=int(name[-2:]);d=ref[str(i)+'_'+name]
   cfg=d['模型'];dx,dy,dz=d['位置'];a=d['方向']+30.
   if m==1:dx,dy=meshes[name].bounds.mean(axis=0)[:2];a=105.
   # Each plate is in the bed reference frame, no raft or extruder lift.
   dz=float(meshes[name].bounds[1,2]-read(MDIR/cfg/'index.json')[label(m)]['bbox'][5])
   vv=np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',obj),float)
   tt=np.array(re.findall(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"',obj),int)
   pts=vv[tt].mean(1);xy=(pts[:,:2]-[dx,dy])@rot(-a)
   sel=np.zeros(len(tt),bool)
   for idx in range(1,5 if cfg==CONFIGS[1]else 4):
    if m not in [idx,idx+1]:continue
    lock=read(MDIR/cfg/'index.json')[f'arm_dovetail_lock_{idx:02d}']['bbox'];hh=(lock[2]+lock[5])*.5+dz
    reach={1:54.,2:45.,3:33.,4:21.}[idx]
    # Include the mouth facets and the retaining band. Keep all CAD triangles unchanged.
    dist=np.hypot(xy[:,1],pts[:,2]-hh)
    sel|=(np.abs(xy[:,0])<reach)&(dist<2.03)
    if cfg==CONFIGS[0] and idx==2 and m==3:
     sel|=(xy[:,0]<-22.8)&(xy[:,0]>-31.)&(dist<3.60)
    if delta>0 and m==idx+1:sel|=(np.abs(xy[:,0])<10.5)&(dist<2.03+delta)
   b=obj.split(b'<triangles>');lines=b[1].split(b'</triangles>')
   parts=lines[0].split(b'/>');assert len(parts)==len(tt)+1
   for n in np.flatnonzero(sel):
    parts[n]=parts[n].rstrip()+b' slic3rpe:custom_supports="'+token.encode()+b'" paint_supports="'+token.encode()+b'" '
   debug(i,name,'paint',int(sel.sum()),len(tt),a)
   return b[0]+b'<triangles>'+b'/>'.join(parts)+b'</triangles>'+lines[1]
  model=re.sub(rb'<object .*?</object>',patch,model,flags=re.S)
  with ZipFile(dst,'w',ZIP_DEFLATED,compresslevel=4)as out:
   for k in z.namelist():out.writestr(k,model if k==raw else z.read(k))
 return dst
def demo(i,token='8',delta=0.):
 from print58 import addprops
 from supportmatrix import exe,subprocess
 t=TMP/f'屏蔽{i}_{token}_{delta}';t.mkdir(exist_ok=True)
 f=plates[i];wp=t/f.name
 if not f.is_file():raise ValueError(f)
 from zipfile import ZipFile
 with ZipFile(f)as z:ok='Metadata/Slic3r_PE_model.config'in z.namelist()
 if not ok:addprops(i)
 paint(i,wp,token=token,delta=delta)
 base=read(dest/f'{i}.json');g=t/f'{i}.gcode'
 cmd=[str(exe),*base['settings'],'--output',str(g),str(wp)]
 x=subprocess.run(cmd,capture_output=True);debug(x.returncode,x.stderr[-200:]);assert x.returncode==0
 write(t/f'{i}.json',base)
 report=assess(i,t);write(t/'pins.json',report)
if __name__=='__main__':demo(int(sys.argv[1]),*(sys.argv[2:3]),delta=float(sys.argv[3])if len(sys.argv)>3 else 0.)
