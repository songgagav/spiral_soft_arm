from coupling59 import *
import shutil,hashlib,zipfile
def native():
 for c in CFG:
  m=c[:5];orig=SRC/'release59'/m
  assert len(list(orig.glob('*.passed')))==18
  dest=D/'原生装配'/m
  dest.mkdir(parents=True,exist_ok=True)
  for f in orig.glob('*.SLD*'):
   if not f.name.startswith('~'):shutil.copyfile(f,dest/f.name)
  raw=D/'原始导出'/m
  raw.mkdir(parents=True,exist_ok=True)
  for f in list(orig.glob('study59*.csv'))+[orig/'mapping.tsv',orig/'cases_trace.txt']:shutil.copyfile(f,raw/f.name)
  assert len(list(raw.glob('*.csv')))==72
  print(m,len(list(dest.glob('*.SLD*'))))
def report():
 results=json.loads((D/'运动复算与条件扫描.json').read_text(encoding='utf8'))
 flex=json.loads((D/'连续重建.json').read_text(encoding='utf8'))
 lines=['# 三腱传动与臂体运动 · V59','','先打开《双机型三腱回放.html》，默认短臂 DA 的 1 秒位置。点击播放或五个时间点，再切换“连续重建”和“放大传动”。模型取自此次装配网格，只显示臂段、锁销和部分传动件。线盘转动按实测算例角度，收线读数来自滑块，未画动态缆绳。','',
 '## 在 SolidWorks 中复查','','完整解压。一次只打开原生装配目录中一台机器的 SLDASM，保持同目录零件。打开 Motion 插件并选下方 V59 DA，必须点击计算，再从零秒播放。原有 Range test、旧算例和固定外壳仅保留引用。v52arm 是历史零件名，实际末段已换为 V59，见运动件映射。运动装配不用于制作。','',
 '三轴按 A、B、C 排列。每个算例在同一装配中同步驱动三轴，先保存再关闭重开计算。运动分析共 1 秒，采集 101 帧。每行给出设定角速度、1 秒 SW 坐标、全程最大单轴算例扭矩、平滑重建与 SW 的最大端点距离，以及分段刚体在任一接口的最大交叠体积。','']
 for c in CFG:
  m=c[:5];a=results[c];b=flex[c]
  log=(D/'原生装配'/m/'cases_trace.txt').read_text(encoding='utf-8-sig').splitlines()
  assert any('external=0 cases=9' in r for r in log)
  lines+=['## '+c.replace('_',' · '),'','|算例|三轴 rad/s|梢端 XYZ mm|峰值 N·m|形状差 mm|相交 mm³|','|---|---|---|---:|---:|---:|']
  arr=[];peaks=[]
  for k,row in a.items():
   v=np.loadtxt(D/'接口相交'/c/(k+'.csv'),delimiter=',',skiprows=1)[:,1:]
   assert v.shape==(101,3+CFG.index(c)) and peak(v[0])<.001
   s=peak(row['算例三轴峰值Nm']);peaks.append(s)
   arr.append(row['条件扫描']['切片50_K10_P5'])
   lines.append('|'+k+'|'+', '.join(map(str,CMD[k]))+'|'+', '.join('%.2f'%q for q in row['端点坐标mm'])+('|%.4f|%.3f|%.2f|'%(s,b[k]['最大梢端偏差mm'],peak(v))))
  def err(k):return max(row['偏差'][k] for row in a.values())
  def high(k):return max(row[k] for row in arr)
  gear=json.loads((D/'传动相交'/c/'复查.json').read_text(encoding='utf8'))
  hits=sum(w['大于万分之一立方毫米帧']for q in gear.values()for w in q['齿面'].values())
  rated=[1.,3.][CFG.index(c)]
  da=np.load(D/'时程'/c/'DA.npz')['p'][::25,1]
  logx=[float(r.split('x_mm=')[-1]) for r in log if 'x_mm=' in r and 'calculated' not in r]
  after=[float(r.split('x_mm=')[-1]) for r in log if 'calculated t=' in r]
  assert len(after)==5 and peak(np.array(after)-da)<.1,(m,after,da)
  print(m,log[0],np.round(logx,2),round(max(peaks),5),hits,flush=True)
  lines+=['','DA 的 0、0.25、0.5、0.75、1 秒横坐标依次为 '+ '、'.join('%.2f'%x for x in da)+' mm。'+('异目录只读打开后，无需重算即可在五个位置读取相符的梢端坐标。' if len(logx)==5 and peak(np.array(logx)-da)<.1 else '异目录直接打开后没有复现上述五点，必须在 Motion 中点击计算。只读计算后五点横坐标均已核对，偏差小于 0.1 mm。'),'',
  '复算与首次输出的梢端及滑块最大分量差 %.6g mm，扭矩差 %.6g N·m。六转件的带符号传动偏差 %.6g rad，10.25 mm 卷绕半径对应的收线差 %.6g mm。三组伞齿共 2,727 个位置，重叠超过 0.0001 mm³ 的位置共 %d 个。'%(err('复算梢端与滑块mm'),err('复算扭矩Nm'),err('传动rad'),err('线盘收线mm'),hits),'',
  '名义最少余圈 %.3f。连续重建的截面投影分离系数最小 %.3f，最大几何线长差 %.3f mm。20 mm 平滑半宽的条件算例，单腱峰值 %.2f N，最大轴向压缩 %.2f mm，有任一腱松弛的帧数 %d。'%(min(v['最少余圈'] for v in a.values()),min(v['最小截面投影分离系数'] for v in b.values()),max(v['最大线长偏差mm']for v in b.values()),high('最大张力N'),high('最大轴向缩短mm'),sum(v['松弛帧']for v in arr)),'',
  'SW 峰值乘 1.2 为 %.3f N·m。张力后处理另按输出侧附加阻力矩 0.05 N·m、效率 0.85 和 1.2 系数估得 %.3f N·m。两种计算分别与手册最大连续转矩 %.1f N·m 对照，不能叠加，也不能承诺带载余量。'%(1.2*max(peaks),max(v['含余量扭矩假设Nm'][1]for v in arr),rated),'']
 lines+=['''## 复核边界

1. 刚体接口有穿透。接口相交表以实际相邻臂段截取接口前后各 30 mm，按重开算例变换做三角网格布尔交集。直臂无体积重叠。燕尾和横销实际装配后共同弯曲，不能把这种刚体重叠当成要削除的材料。齿轮转角独立取自输入和输出件。几何采样不能排除帧间接触。
2. 独立重建保留 SW 相邻段相对转角，锁销中心所在接口前后 16 mm 保持整体，在距接口 16 至 55 mm 的两侧用半余弦分配转角。沿局部切向积分得到无伸长中心线。截面半径在网格上小于 91 mm。取两截面中靠根部一侧的切向作投影，轴向差下界系数为 cos(全臂各关节转角模长之和) 减去 91 mm 乘最大角变化率。正值只保证当前连续映射下不同高度的截面分离。接口旋转中心沿用运动代理，末接口较实体接缝低约 0.36 或 0.68 mm。
3. 时程目录用半宽 20 mm 的三次过渡计算路径。按直臂三通道锥度和相隔 120° 的方位积分变形线长。光筒线心半径假设 10.26 mm，排线节距 0.56 mm，正号收线。路径变化加收线量为未补偿线长差。余圈以直臂约 3.36 圈单层排线估计。未模拟打滑和叠绕。
4. 张力取 max(0, 预紧力 + 线刚度 × (线长差 − 相对预紧态增加的轴向压缩))。压缩取总拉力乘各段 1/(EA) 的积分，逐帧联立并排除松腱。参考假设为每腱 5 N、10 N/mm、材料 50 MPa，截面按切片体积分数折减。条件扫描另取不同刚度、截面及预紧力。该模型没有反向驱动 SW。截面欧拉值仅是理想端力敏感性，不能作为腱驱随动力下的屈曲载荷。
5. 早期参考件按极小质量保留配合。转子惯量、打印材料、导向摩擦、轴封唇口与轴套阻力尚未标定。名义轴封孔与轴有约 0.05 mm 径向间隙，几何模型不能给出唇口摩擦。此处为额定值对照，尚未验证负载、温升、完整工作空间、TPU 应力与通道反力。先做短臂试片与断电试装，再测三腱张力、轴系阻力、梢端位移和轴向压缩。
6. 原始导出保留计算和重开两份数据，时程 CSV 在同一行给出各轴角度、收线、扭矩和条件估算。连续重建目录独立记录锁销处不弯曲的替代路径。脚本供复核算法，生成模型仍依赖工程源目录与本机 SW。''']
 (D/'先读我.md').write_text('\n'.join(lines),encoding='utf8')
def package():
 report()
 dest=ROOT/'SpiRobs_v59_双机型运动复查包.zip'
 src=Path(__file__).parent
 files={p.relative_to(D).as_posix():p for p in D.rglob('*') if p.is_file() and not p.name.startswith('~') and not any(k in p.name for k in ('_粗臂','_中臂'))}
 for n in ['coupling59.py','flex59.py','drive59.py','seam59.py','player59.py','player59.html','package59.py']:
  files['算法/'+n]=src/n
 for n in ['Solver59.cs','Portable59.cs']:files['算法/'+n]=SRC/n
 files['额定值资料.md']=D.parent/'P0复查/供电和通信复查.md'
 with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4) as z:
  for name,p in sorted(files.items()):z.write(p,name)
 with zipfile.ZipFile(dest) as z:
  assert len(files)==len(z.namelist()) and z.testzip() is None
  for n,p in files.items():assert z.read(n)==p.read_bytes()
 print(dest,len(files),dest.stat().st_size,hashlib.sha256(dest.read_bytes()).hexdigest())
if __name__=='__main__':native() if 'native' in sys.argv else package()

