from order import *
from collections import Counter
import zipfile,fitz,hashlib,itertools
def digest(path):
 h=hashlib.sha256()
 with open(path,'rb')as f:
  for c in iter(lambda:f.read(4<<20),b''):h.update(c)
 return h.hexdigest()
def verify_spools():
 import trimesh as tm,numpy as np
 note={}
 for f,count in [(next((PRINT/'打印盘/01_通用').glob('通用_01*.3mf')),3),(PRINT/'首件试片/刚性_电调与罩板.3mf',1)]:
  entries={}
  for k,v in tm.load(f,force='scene').geometry.items():
   if '线盘' not in k:continue
   x=v.vertices-v.bounds.mean(0)
   assert np.allclose(v.extents,[24,24,7],atol=.01)
   entries[k]=[]
   for d in [-1,1]:
    p=x[(abs(x[:,1]+6.8)<.5)&(abs(x[:,2])<1.8)&(x[:,0]*d>6)]
    assert len(p)>=12,(k,d)
    z=(p[:,2].max()+p[:,2].min())/2
    assert abs(z+1.2)<.01,(k,d,z)
    entries[k].append(round(float(z),5))
  assert len(entries)==count
  note[f.name]=entries
 write(LOG/'打印盘光筒孔口轴向偏移.json',note)
def records():
 verify_spools()
 info={};p=PRINT
 asm=read(LOG/'装配书目录与工序.json');contents=asm['目录'];bom=read(LOG/'逐件物料映射.json')
 assert not asm['缺字'] and not asm['排版告警']
 for title,count in [('装配说明书',len(contents)+5+(len(contents)+31)//32),('硬件与制造清单',10)]:
  q=fitz.open(p/(title+'.pdf'));sizes=[];links=0;warn=[]
  assert q.page_count==count
  if title=='硬件与制造清单':
   details=read(LOG/'清单复查.json')
   assert not details['缺字'] and not details['告警'] and details['覆盖文件']==155 and details['页数']==count
  for j,v in enumerate(q):
   s=v.get_text()
   if chr(65533)in s or len(s)<18:warn.append([j,'文本'])
   if title=='装配说明书' and j+1 in contents.values():
    code=next(k.rstrip('L') for k,w in contents.items()if w==j+1)
    assert code in s,(code,j,s[:75])
    if len(v.get_images())<3:warn.append([j,'图片'])
   for t in v.get_links():
    links+=1
    dest=re.search(r'/Dest\s*\[\s*(\d+)\s+0\s+R\s+/Fit',q.xref_object(t['xref']))
    if not dest or not 1<=int(t['page'])<=count or q.page_xref(int(t['page'])-1)!=int(dest[1]):warn.append([j,'链接错误'])
   pix=v.get_pixmap(matrix=fitz.Matrix(.46,.46),alpha=False)
   a=np.frombuffer(pix.samples,np.uint8).reshape(-1,3)
   assert np.mean(a[:,0]<212)>.005,j
   sizes.append(round(float(np.mean(a[:,0]<212)),3))
  assert not warn,warn[:6]
  info[title]=dict(页数=count,内部链接=links,书签数=len(q.get_toc()),最少着色占比=min(sizes))
  debug(title,info[title])
 ref=read(LOG/'独立零件核对.json')
 files={str(a.relative_to(p/'零件模型'))for a in (p/'零件模型').rglob('*.step')}
 assert len(files)==155 and files==set(ref) and all(v['valid'] for v in ref.values())
 plots=read(LOG/'打印盘初筛.json');paths=read(LOG/'全盘挤出路径核对.json');d=read(LOG/'逐层承托复核.json')
 assert len(paths)==len(plots)==len(d)==30
 assert {x['盘'] for x in paths}==set(plots)=={x['盘']for x in d}
 if (LOG/'最终支撑方案.json').exists():
  updated=read(LOG/'最终支撑方案.json')
  for i in [0,23,24,26,27,28]:
   x=updated[d[i]['盘']] if i else updated['通用01']['复切']
   d[i]=x['跨度']
   if i==0:paths[i]=x['打印路径']
   else:
    assert not x['左下区'] and not x['越界']
    for t in paths[i]['首层'].values():t['含辅助首层余量']=x['最小床面余量']
 pairs=[];ratio={};matched=set();mass=[]
 for name,row in plots.items():
  with zipfile.ZipFile(p/name)as z:assert z.testzip()is None
  pairs.extend(a[2] for a in row['pairs'])
  for n,v in row['objects'].items():
   assert v['valid'] and not v['keepout'] and abs(v['box'][0][-1])<.01,(n,v)
   if '首件试片' in name:continue
   folder=Path(name).parent.relative_to('打印盘')
   stem=n if not n.startswith('燕尾锁销')else '臂段燕尾锁销_接口'+n[4:6]
   k=str(folder/'01_打印件'/(stem+'.step'))
   assert k in ref and k not in matched,(k,n)
   matched.add(k);err=abs(v['vol']/ref[k]['volume']-1);ratio[k]=round(err,7)
   assert err<=.007,('打印体积偏差',k,err)
 assert matched=={n for n in ref if '01_打印件'in n}
 assert not any(t['左下区'] or t['越界'] for t in paths)
 mi=min(t['含辅助首层余量']for a in paths for t in a['首层'].values() if t['含辅助首层余量'] is not None)
 assert len(matched)==87 and mi>0
 info['打印复查']=dict(盘数=len(paths),正式件=len(matched),总物体=sum(len(a['objects'])for a in plots.values()),含辅助首层最小余量=mi,最短盘内间距=min(pairs),最大体积相对差=max(ratio.values()),最大桥接空段=max(t['桥接最长空段'][0] for t in d),最大悬垂空段=max(t['悬垂最长空段'][0] for t in d))
 debug(info['打印复查'])
 write(LOG/'逐件打印来源与体积差.json',ratio)
 for cfg in CONFIGS:
  meta=read(LOG/(cfg+'回读总装.json'));stat=read(LOG/(cfg+'整机几何复查.json'));tools=read(LOG/(cfg+'逐钉工具空间.json'))
  assert all(v['ok']for v in meta['checks'].values())and all(v[2]!=None and v[2]<=.0001 for v in stat)
  rows=build(cfg);fitted=[name for r in rows if not r['merge']for name in r['now']]
  assert len(fitted)==len(set(fitted))==meta['top'] and set(fitted)==set(meta['checks'])
  assert all(k in bom[cfg] for k in fitted)
  for r in rows:
   code=r['code']+('L' if cfg==CONFIGS[1] and r['code'][0] in 'DH' else '')
   assert code in contents
  assert not any((t['批杆'] or t['握持'])and not t['可选杆长']for t in tools)
  info[cfg]=dict(组数=meta['top'],实体=meta['solids'],静态候选=len(stat),工序数=len(rows),拧紧位置=len(tools))
  debug(cfg,info[cfg])
 assert all(v['文件'] in files for c in bom.values()for v in c.values())
 actual={str(f.relative_to(p)):digest(f)for f in p.rglob('*') if f.is_file()}
 info['总文件']=len(actual)
 write(LOG/'制作版本核对.json',info);write(LOG/'制作文件校验值.json',actual)
 return actual
def archive():
 from replay58 import verify
 for cfg in CONFIGS:verify(cfg)
 table=records();path=R/'SpiRobs_v59_双机型首件制作包.zip';tmp=TMP/'release.tmp'
 with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED,compresslevel=5)as z:
  for n in sorted(table.keys(),key=lambda n:(n.count('\\'),n)):
   assert Path(n).suffix.lower()in ('.step','.3mf','.md','.pdf')
   z.write(PRINT/n,'SpiRobs_v59_首件制作/'+n.replace('\\','/'))
 with zipfile.ZipFile(tmp)as z:
  assert len(z.namelist())==len(table) and not z.testzip()
  for n,h in table.items():
   with z.open('SpiRobs_v59_首件制作/'+n.replace('\\','/'))as stream:
    digest2=hashlib.file_digest(stream,'sha256').hexdigest()
    assert digest2==h
 tmp.replace(path)
 v=dict(包=path.name,字节=path.stat().st_size,文件=len(table),sha256=digest(path));write(LOG/'制作压缩包.json',v);debug(v)
if __name__=='__main__':
 if 'pack'in sys.argv:archive()
 else:records()
