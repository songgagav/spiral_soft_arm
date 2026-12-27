from cache52 import *
import shutil,zipfile
r=R/'复核_v55';o=r/'制作';v=R/'复核_v54'
log=Path('ring55b.log').read_text('utf-8-sig');assert '冲突' not in log and log.count('挡圈至轴筒')==6
(r/'挡圈检查.txt').write_text(log,encoding='utf8')
for f in [*r.glob('*总装.step')]:
 a=cq.Assembly.load(str(f));P={c.name:c.toCompound() for c in a.children}
 assert sum(k.startswith('DIN471') for k in P)==3 and not any('retainer_half' in k for k in P)
 for i in range(1,4):
  s=P['fixed_spool_drive_pin_%02d'%i]
  assert abs(s.Volume()-88.357)<.01
 print(f,len(P),flush=True)
for folder,files in [('试配总装',r.glob('*总装.step')),('加工候选',[r/'输出轴.step',r/'外轴筒.step']),('外购包络',[r/'挡圈安装空间_不可加工.step']),('打印单件',list(v.glob('*上罩板*.step'))+list(v.glob('*底盖*.step')))]:
 d=o/folder;d.mkdir(exist_ok=True)
 for f in files:shutil.copy2(f,d/f.name)
cq.exporters.export(s if False else P['fixed_spool_drive_pin_01'],str(o/'外购包络/圆柱销_2.5x18.step'))
shutil.copy2(v/'试配变更.md',o/'罩板及电气补充.md')
z=R/'v55_传动与打印试配增量.zip'
with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as h:
 for f in o.rglob('*'):
  if f.is_file():h.write(f,f.relative_to(o))
with zipfile.ZipFile(z) as h:assert not h.testzip();print(len(h.namelist()),z.stat().st_size)
