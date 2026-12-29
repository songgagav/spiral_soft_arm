from supportmatrix import *
from windingprint import test
import zipfile,xml.etree.ElementTree as ET
def configure(i,rules,path):
 path.mkdir(exist_ok=True)
 dst=path/plates[i].name
 src=plates[i];initial=path/'meta.3mf'
 a=subprocess.run([str(exe),'--export-3mf','--dont-arrange','--output',str(initial),str(src)],capture_output=True)
 assert a.returncode==0
 key='Metadata/Slic3r_PE_model.config'
 with zipfile.ZipFile(initial)as z:root=ET.fromstring(z.read(key))
 for obj in root.findall('object'):
  name=obj.find("metadata[@key='name']").get('value')
  for pref,options in rules:
   if name.startswith(pref):
    for k,v in options.items():
     for previous in obj.findall("metadata[@key='%s']"%k):obj.remove(previous)
     obj.insert(1,ET.Element('metadata',{'type':'object','key':k,'value':str(v)}))
 with zipfile.ZipFile(src)as z,zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED,compresslevel=5)as w:
  for n in z.namelist():
   if n!=key:w.writestr(n,z.read(n))
  w.writestr(key,ET.tostring(root,encoding='utf-8',xml_declaration=True))
 return dst
def testobj(i,rules,label,basepath=dest):
 path=TMP/label;x=configure(i,rules,path);g=path/f'{i}.gcode'
 b=read(basepath/f'{i}.json');args=b['settings'][:]
 a=subprocess.run([str(exe)]+args+['--output',str(g),str(x)],capture_output=True)
 debug(x.name,a.returncode,a.stderr[-110:]);assert a.returncode==0
 b['settings']=args;b['size']=g.stat().st_size;b['code']=a.returncode
 b['sha']=hashlib.sha256(x.read_bytes()+str([str(exe)]+args).encode()).hexdigest();write(path/f'{i}.json',b)
 if i==0:test(path)
 sg=spans(path,i);pg=audit(g,plates[i])
 debug(label,sg['桥接最长空段'],sg['悬垂最长空段'],pg['左下区'],pg['越界'])
 write(path/'rows.json',dict(跨度=sg,打印路径=pg))
if __name__=='__main__':
 off={'support_material':0,'support_material_enforce_layers':0}
 rules=[('光筒线盘',off),('固定导向块',off)]
 testobj(0,rules,'isolated0')
 testobj(0,[('光筒线盘',{'support_material_buildplate_only':1,'support_material_enforce_layers':0}),('固定导向块',off)],'isolated1')
