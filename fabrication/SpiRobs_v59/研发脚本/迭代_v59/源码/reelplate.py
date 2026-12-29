from print58 import *
from wound58 import OFFSET,spool_compensation
import packplates,zipfile
def trial(i,offset=OFFSET,commit=False):
 folder=TMP/f'卷线孔{i}_{offset}';folder.mkdir(exist_ok=True)
 base=plates[i];a=path_map(base)
 p=packplates.Plate('','试排')
 p.path=folder/base.name
 with zipfile.ZipFile(base)as o:order=[v.decode() for v in re.findall(rb'<object[^>]*name="([^"]+)"',o.read('3D/3dmodel.model'))]
 for n in order:
  m=a[n]
  if '光筒线盘' in n:
   x,y=m.bounds[0,:2]
   p.put(n,packplates.turned(packplates.mesh(spool_compensation(.1,.04,offset),n),x=90),x,y)
  else:p.parts[n]=m
 p.export()
 key='Metadata/Slic3r_PE_model.config'
 with zipfile.ZipFile(base)as o,zipfile.ZipFile(p.path,'a',compression=zipfile.ZIP_DEFLATED)as q:
  q.writestr(key,o.read(key))
 x=path_map(p.path)
 assert set(x)==set(a) and all(np.allclose(v.bounds,a[k].bounds,atol=1e-4) for k,v in x.items())
 settings=read(dest/f'{i}.json')['settings'];g=folder/f'{i}.gcode'
 r=subprocess.run([str(exe),*settings,'--output',str(g),str(p.path)],capture_output=True)
 assert r.returncode==0,r.stderr
 raw=extrusion(np.fromfile(g,np.uint8));res={}
 from windingprint import radial
 for j in range(3 if i==0 else 1):
  for name,y,z,rad,length in [('穿线孔',223.2,3.5+offset,.25,7.8),('传动销',230.,3.50,1.25,10.15)]:
   xx=144.+39*j
   # Test the printed width of the hole at the new axial height.
   v=radial(raw,xx-length,xx+length,y,z,rad)
   res[name+str(j+1)]=v
   debug(i,j,name,offset,[(k,t['矩形料道余量'],t['疑点线段'])for k,t in v.items()])
 write(folder/'试穿.json',res)
 ok=all(t['矩形料道余量']>=0. for r in res.values() for t in r.values())
 if commit:
  assert ok
  shutil.copyfile(p.path,base)
 return ok
if __name__=='__main__':
 for i in (0,29):trial(i,commit='commit'in sys.argv)
