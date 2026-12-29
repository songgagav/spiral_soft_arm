from pinprint58 import *
from model import zrot
from packplates import mesh as tess
from zipfile import ZipFile,ZIP_DEFLATED
from pathlib import Path
import re,xml.etree.ElementTree as ET,trimesh as tm,shutil
BASE58=R/'迭代_v58'
def waist(z,r=.615):
 w=cq.Workplane('XZ').moveTo(0.,z-.52).lineTo(r+.11,z-.52)
 w=w.threePointArc((r,z),(r+.11,z+.52)).lineTo(0.,z+.52).close()
 return w.revolve(360.,(0.,0.),(0.,1.)).val()
def update(i):
 dest=plates[i];src=(BASE58/'临时/横孔一体补强'/(str(i)+'paint.3mf'))if i!=28 else next((BASE58/'制作/首件试片').glob('TPU*.3mf'))
 mm=path_map(src);chunks={}
 for n,model in mm.items():
  if i==28 and n not in CONFIGS:continue
  if i!=28 and n!='柔性臂段 %02d'%(4+(i==24)):continue
  cfg=n if i==28 else CONFIGS[int(i==24)]
  metadata=read(BASE58/'验证/腱线逐层试穿.json')[str(i)+'_'+n]
  x,y,zh=metadata['位置'];step=metadata['方向']
  assert abs(step)<.0001
  if i!=28:zh-=read(BASE58/'验证/全盘挤出路径核对.json')[i]['首层模型高度']-.20
  report=read(D/'P0复查'/(cfg+'末段横孔与梢段过渡.json'));caps=[]
  for obj in report['梢段']:
   r=waist(obj['高度'],report['半径']).translate((x,y,zh))
   caps.append(tess(r,'渐变'))
  new=tm.boolean.union([model,*caps],engine='manifold')
  assert new.is_volume
  expected=sum(t['增量']for t in report['梢段']);delta=new.volume-model.volume
  debug(i,n,len(new.faces),expected,delta,'bounds',new.bounds.round(2))
  assert abs(delta-expected)<.09 and np.allclose(new.bounds,model.bounds,atol=.001),(delta,expected)
  chunks[n]=new
 result=TMP/(str(i)+'过渡.3mf')
 with ZipFile(src)as f,ZipFile(result,'w',ZIP_DEFLATED,compresslevel=4)as g:
  for tag in f.namelist():
   raw=f.read(tag)
   if tag.lower().endswith('.model'):
    def resize(item):
     text=item[0]
     n=re.search(rb'name="([^"]+)"',text)[1].decode()
     if n not in chunks:return text
     new=chunks[n]
     vv=b''.join(b'<vertex x="%.9f" y="%.9f" z="%.9f"/>'%tuple(v)for v in new.vertices)
     tt=b''.join(b'<triangle v1="%d" v2="%d" v3="%d"/>'%tuple(t)for t in new.faces)
     return re.sub(rb'<mesh>.*?</mesh>',b'<mesh><vertices>'+vv+b'</vertices><triangles>'+tt+b'</triangles></mesh>',text,flags=re.S)
    raw=re.sub(rb'<object\s[^>]*>.*?</object>',resize,raw,flags=re.S)
   if tag=='Metadata/Slic3r_PE_model.config':
    rt=ET.fromstring(raw)
    for obj in rt.findall('object'):
     n=obj.find("metadata[@key='name']").get('value')
     if n in chunks:obj.find('volume').set('lastid',str(len(chunks[n].faces)-1))
    raw=ET.tostring(rt,encoding='utf-8',xml_declaration=True)
   g.writestr(tag,raw)
 models=path_map(result)
 for n,q in chunks.items():
  assert models[n].is_volume and np.allclose(models[n].vertices,q.vertices)
 shutil.copyfile(result,dest)
if __name__=='__main__':
 for i in [28,27,24]:update(i)
