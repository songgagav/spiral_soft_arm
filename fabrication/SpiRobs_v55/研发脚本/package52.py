from pathlib import Path
import json,re,fitz,zipfile
d=Path('试配_v52');o=d/'制作';r=d/'复核'
p=o/'制作须知.md'
t=p.read_text('utf8').replace('v51','v52').replace('旧版其余位置图可能显示旧支柱，以这两页及总装为准。','')
t=t.split('## 首件顺序')[0]+"""
## 首件顺序
先打首件试片目录的两盘。刚性盘的两条电调槽从左至右为 C610、C620，背板为局部替身。另排有两套下罩卡爪和孔座。TPU 盘从左至右为短臂与长臂末端各 45 mm。清除支撑，先用样线逐孔穿过，轻拉线结，再试弹片能否回弹和拆出。试片不装入正式总成。
M2006 短臂正式选 8 盘通用件、10 盘 M2006、3 盘 544 mm 以及根目录短臂锁销盘，共 22 盘。请在实际材料配置下复切。底盖采用通用刚性 05 新版，九处一体托台与挡边配合原胶垫。理想二极管旁留出走线空间，仍靠胶垫固定。主控先对准托台，再贴合。先检查线束和焊点，避免压住元件。
装配顺序以图册正文为准。局部图仅示意代表件。第 73 页为两种梢端。线盘仍采用贯穿驱动销和两片挡圈，先在台架组好外轴筒，再绕线、放半环、套筒。轮毂止动螺钉与罩板螺钉按用途分开。
"""
p.write_text(t,'utf8')
for f in o.rglob('*.3mf'):
 with zipfile.ZipFile(f) as z:assert z.testzip() is None
a=json.loads((r/'刀路.json').read_text());assert len(a)==42
rows=[]
for i,x in enumerate(json.loads((r/'切片.json').read_text())):
 f=Path(x[0]);g=(d/'slices'/f'{i}.gcode')
 with g.open('rb') as b:b.seek(max(0,g.stat().st_size-40000));txt=b.read().decode('utf8','replace')
 v=re.search(r'filament used \[mm\] = ([0-9.]+)',txt);kind='试片' if '试片' in str(f) else ('选用' if not any(k in str(f) for k in ('1000mm','M3508')) else '备用')
 rows.append((kind,str(f.relative_to(o)),float(v[1])/1000 if v else 0))
print([(k,len([y for y in rows if y[0]==k]),sum(y[2] for y in rows if y[0]==k)) for k in ('选用','试片','备用')])
(r/'首件用料.md').write_text('# 通用切片用料估算\n按线材长度估算，含本次启用的支撑。材料费按各盘米数乘对应材料每米价格，未含废品和机时。\n\n|首件|打印盘|线材 m|\n|---|---|---|\n'+'\n'.join(f'|{k}|{n}|{v:.2f}|' for k,n,v in rows),'utf8')
with zipfile.ZipFile(d/'v52_双机型断电试配.zip','w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
 for f in o.rglob('*'):
  if f.is_file():z.write(f,f.relative_to(o))
with zipfile.ZipFile(d/'v52_双机型断电试配.zip') as z:print(len(z.namelist()),z.testzip())
