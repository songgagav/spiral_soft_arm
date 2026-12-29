from entry import *
import fitz
P0=D/'P0复查'
def gate(v,*args):
 if not v:raise RuntimeError(' '.join(map(str,args)))
def verify(cfg):
 motion=read(P0/(cfg+'装入与抽出连续扫掠.json'))
 allwire=read(P0/(cfg+'总线束实体复核.json'));clips=read(LOG/('C610扣入与止退.json'if cfg==CONFIGS[0]else 'C620退扣与开关.json'))
 stuff=read(P0/(cfg+'外部插拔与手指.json'));on=read(P0/(cfg+'带线工具空间.json'))
 for name,r in motion.items():
  for k,v in r['探针'].items():gate(not v['疑点'],k,name,v)
 for k,x in allwire['线束'].items():gate(not x['穿透'],k,x['穿透'])
 gate(not any(allwire['插接件重叠'].values())and min(r[-1]for r in allwire['相邻线对'])>=0,'插头或相邻线')
 gate(not any(r['触线']for r in on),'带线工具')
 for k,x in stuff.items():
  if k.startswith('错误顺序'):continue
  gate(not x['重叠体积']and all(v>=0 for v in x.get('近线',{}).values()),k,x)
 pads=read(P0/(cfg+'竖直托持.json'))
 for x in pads['外架托点检查']:
  gate(not x['重叠'] and x['覆盖率']>.95 and x['工具最近'][0]>.1,'外架',x)
 for k in ['A11','D12','E04','E06','F13']:
  r=pads[k];gate(r['宽区间最小边距']>0 and min(r['接触比例'])>.95 and r['批杆和手柄余量']>0,k,r)
 gate(min(r['宽区间最小边距']for r in pads['外架'].values())>0,'外架投影')
 cap=read(P0/(cfg+'下罩板拆装手位.json'))
 for k,r in cap.items():
  gate(r['原拟内侧捏舌']['阻挡'] and not any(v['阻挡']for s,v in r.items() if isinstance(v,dict)and not s.startswith('原拟')),k)
 for k,x in read(P0/(cfg+'下罩板卡持与释放.json')).items():
  d=x['敏感性'][1];gate(d['峰值内收']>0 and d['最窄开口']>0 and d['入座残余']<.01,k)
 for k,x in clips.items():
  if k.startswith(('释放卡舌','退扣插入','压板边','卡舌让开后线路板')):gate(not x,k,x)
  if k.startswith('外拨卡舌后挂钩'):gate(x['板边净距']>0 and x['穿透']<1.e-5,k,x)
 for k,r in read(P0/(cfg+'轴承进场和外圈压套.json')).items():
  gate(r['末端挡肩环区覆盖率']>.99 and r['轴承圆环连续扫掠重叠']<1.e-4 and r['外圈压套连续扫掠重叠']<1.e-4,k)
 outside=read(P0/(cfg+'外轴筒逐件压套与进场.json'))
 gate(set(outside)=={f'{label}_{i:02d}'for label in ('C06','C07','C08')for i in range(1,4)},'外轴筒数据不完整')
 for k,r in outside.items():
  gate(r['包络外残余体积']<1e-5 and max(r['压入路径交叠体积'].values())<1e-5 and max(r['压套路径交叠体积'].values())<1e-5,k,'外轴筒进场或压套干涉')
  gate(min(r['压套环区覆盖率'],r['止点环区覆盖率'])>.999 and r['就位深度']=={'C06':19.,'C07':17.5,'C08':11.5}[k[:3]],k,'接触面或深度')
 p=read(LOG/(cfg+'关键进场实体复核.json'));gate(len(p)==217 and not any(p.values()),'关键进场',[(k,v)for k,v in p.items()if v][:2])
 s=read(LOG/(cfg+'逐步进场投影.json'));sibs=read(P0/(cfg+'同工序分件进场.json'))
 gate(not any(v for sets in sibs['投影'].values()for v in sets.values()),'同一工序零件顺序')
 pcount=read(P0/'锁销与横孔双侧切片匹配.json')
 for k,r in pcount.items():
  if r['模型']!=cfg:continue
  gap=min(min(v['各转位余量'][j]for j in range(-15,16))for v in r['各段']if not v['止退段'])
  gate(gap>0 and r['止退处估算径向变形范围'][0]>0,k,gap)
 findings={};special={'B02':'大口轴封环体','B04':'锁套螺钉圆柱','B05':'外圈压套与轴承','B06':'外圈压套与轴承','B11':'定位套同轴实体','B12P':'端盖轴承与压套','B13':'两轮毂止动孔','C03':'张圈入槽与挡圈钳','C06':'外轴筒轴封压套','C07':'阶梯隔环压套','C08':'外轴承外圈压套与轴筒同轴环形扫掠','D02':'右板弹性锁止','D06':'左板弹性锁止','J01':'卡头收缩与外侧退板'}
 for code,rec in s.items():
  hits=[(u,x['obstacle'],x['area'])for u,m in rec.items()for x in m]
  if not hits:continue
  if code[0]=='H'and code[2]in '2468':special[code]='打印自由态止退带及就位态柔顺扩张'
  if code in ('C06','C07','C08'):
   for u,x,_ in hits:
    e=outside[code+'_'+u[-2:]]
    gate(e['零件']==u and x in e['压入路径交叠体积'],code,u,x)
  gate(code in special,'未分类疑点',code,hits)
  findings[code]=dict(粗筛数=len(hits),复查方法=special[code])
 t=read(LOG/(cfg+'逐钉工具空间.json'))
 gate(not any((r['批杆']or r['握持'])and not r['可选杆长'] for r in t),'工具')
 stat=read(LOG/(cfg+'整机几何复查.json'));gate(all(y[2]is not None and y[2]<.0001 for y in stat),'实体')
 pack=read(P0/'电池软线与降盖拔插.json');gate(len(pack)>=18 and min(item['净距']for q in pack.values()for item in q['线样'].values())>0,'降盖')
 rows=build(cfg);top=read(LOG/(cfg+'回读总装.json'));book=read(LOG/'装配书目录与工序.json');inventory=set(top['checks'])
 manual=fitz.open(PRINT/'装配说明书.pdf')
 seen=set();scenes=defaultdict(set);cable={1:0,2:0,3:0};cables=0;terms=4 if cfg==CONFIGS[0]else 5
 off=defaultdict(list)
 for r in t:off[r['步骤']].append(r['件'])
 process=[]
 lift={'A11':'A11','A12':'A11','D12':'D12','D13':'D12','E04':'E04','E05':'E04','E06':'E06','E07':'E06','F13':'F13','F14':'F13'}
 def snapshot(r,retract,title):
  nonlocal cables
  code=r['code'];job=r['bench'];stage=scenes[job];attach=r['merge']
  key=code+('L'if cfg==CONFIGS[1] and code[0]in 'DH'else '')
  page=book['目录'][key]
  gate(code in manual[page-1].get_text(),code,page)
  prev=set(r['prev']);now=set(r['now']);joint=prev|now
  gate(not prev&now,code)
  gate(stage==(joint if retract else prev),'装配前置',title,code)
  if retract:
   if attach:
    gate(not scenes[attach],code,attach);scenes[attach].update(now)
   else:seen.difference_update(now)
   stage.difference_update(now)
  else:
   if attach:
    gate(scenes[attach]==now,'分台',code);scenes[attach].clear()
   else:
    gate(not seen&now,code);seen.update(now)
   stage.update(now)
  gate(len(seen)==sum(len(q)for q in scenes.values()) and seen==set.union(*scenes.values()),'零件丢失或重复',code)
  handling='放回软垫分格' if retract else '手扶入位'
  if code in lift:
   handling='开口台架配下托 '+lift[code]
  elif code in ('A01','A02','A03','A04','A05','A06','A07','A08'):handling='四脚落台并保留外部软带或软夹'
  elif code.startswith('H') or code in ('G03','G04','G05','G06'):handling='外架固定，臂段两侧有独立软托'
  elif code in ('B07','B08','B09','B10','B11','B13','B14','B15'):handling='分路软夹和轴端承托'
  elif code in ('C02','C03','B05','B06','B02','B12P','C06','C08'):handling='压装支承或专用钳具'
  elif r['mode']=='adhesive':handling='分台托盖，拆后更换胶垫' if retract else '分台托盖，试合后再贴'
  elif code=='J01':handling='双侧同步外退'if retract else '压在卡头后方'
  # Treat each cord as one physical item from the bare reel, not as a new cord when a CAD path becomes visible.
  if code=='C00':cables+=-3 if retract else 3
  actions={'C00':1,'C04':2,'G02':3,'G03':4,'H09':4+terms}
  for h in range(1,terms):actions[f'H{h*2-1:02d}']=4+h
  if code in actions:
   for i in cable:
    a=actions[code]
    gate(cable[i]==(a if retract else a-1),code,cable[i])
    cable[i]+=(-1 if retract else 1)
  if code=='F13':handling+='，托住底盖并在 52 mm 处分接，外侧六个接头先拆后装'
  if code in ['D04','D08']:handling='电机先装到板上再接线，抽出电机前先拔反馈与相线'
  if off[code]:gate(all(x in now for x in off[code]),code,'工具未对应零件')
  process.append(dict(阶段=title,工序=code,页=page,分台=job,本次组数=len(now),装配实体组总数=len(seen),本台操作后组数=len(stage),腱线物料根数=cables,穿线状态=cable[1],操作=handling,批杆数=len(off[code]),几何专项=special.get(code,'沿入位轨迹逆向' if retract else '正向入位')))
 for title,reverse in [('初装',False),('反拆',True),('复装',False)]:
  for r in (rows[::-1]if reverse else rows):snapshot(r,reverse,title)
  gate(seen==(set() if reverse else inventory)and scenes['主机']==seen and cables==(0 if reverse else 3),'阶段终态',title)
  debug(cfg,title,len(rows),len(seen),cables)
 result=dict(边界='几何进场、支承、三腱线序及拆装状态复核。反拆复用允许的反向路径，未计算压入后的拔脱力、螺纹损伤或疲劳。',工序=len(rows),顶层组=len(inventory),同工序分组=len(sibs['子组']),扫掠探针=sum(len(y['探针'])for y in motion.values()),拆装线束工况=len(motion),带线批杆=len(on),外架最小投影边距=min(r['宽区间最小边距']for r in pads['外架'].values()),关键进场=len(p),疑点分类=findings,物料状态=process)
 write(P0/(cfg+'正装反拆复装.json'),result)
if __name__=='__main__':
 for c in CONFIGS:verify(c)
