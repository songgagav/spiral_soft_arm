from pathlib import Path
import csv,zipfile
root=Path('_sw_motion_studies/v52')
out=Path('试配_v52/复核')
def read(f):return list(csv.DictReader(f.open(encoding='utf-8-sig')))
lines=['# v52 试配与运动复核','首件用 M2006 与 544 mm 臂，另保留 M3508 与 1000 mm 臂。','## 运动算例','打开对应 spatial_integrated 总装，选择 Range test A、V52 AB 或 V52 A_minus_B，重新计算后播放。旧 Range test AB 和 Range test A_minus_B 仅带动参考件，勿使用。每组 1 秒、101 帧。末段对照取新版末段局部参考点与旧件对应点的三维距离。','', '|工况|末段终点 X mm|末段最大跟随误差 mm|反向齿比误差 rad|收线误差 mm|负弹簧力样本数|','|---|---|---|---|---|---|']
files=[]
for f in sorted(root.glob('M*/*_range_*_chain.csv')):
 if 'reopen' in f.name:continue
 def path(k):return f.with_name(f.name.replace('chain',k))
 c,m,a,b=[read(path(k)) for k in ('chain','motion','armread','cable_loads')]
 assert len(c)==303 and len(m)==len(a)==101
 d=max(float(r['delta_mm']) for r in a)
 e=max(abs(float(r['input'])+float(r['output'])) for r in c)
 h=max(abs(float(m[round(float(r['t'])*100)]['slider'+r['axis']+'_dz_mm'])-10.25*float(r['spool'])) for r in c)
 n=sum(float(r['signed_spring_force_N'])<0 for r in b)
 lines.append(f"|{f.stem[:-6]}|{float(a[-1]['arm_mm']):.3f}|{d:.3g}|{e:.3g}|{h:.3g}|{n}|")
 print(lines[-1],m[-1]['tip_x_mm'])
 assert d<.001 and all(r['visible']=='1' for r in a) and max(abs(float(x['arm_mm'])-float(y['tip_x_mm'])) for x,y in zip(a,m))<.01
 files.extend(path(k) for k in ('chain','motion','armread','cable_loads'))
assert len(files)==24
lines+=['','隐藏参考件仍参与求解，惯量和原始驱动扭矩不可用于选型。弹簧允许负力，三腱只受拉计算另见运动与压缩。未验证连续 TPU、全程碰撞、轴封阻力和实机预紧。单次转角仅 1 rad，半径 10.25 mm 每圈约 64.4 mm，5 mm 宽度配 0.5 mm 线理想单层 10 圈，尚未扣除安全圈及排线余量。','## 制作边界','27 组直线腱与臂段布尔检查无穿透。电气载架增加九处一体支承，理想二极管附近避开 PD 线。保留绝缘垫。D 孔方案与轴颈干涉 22.53 mm³，保留 19 mm 销与半环。罩板螺钉保留。','通用切片配置检查 40 盘和 2 盘试片，未实机试打。先试配梢端、滑槽及卡扣，再检查实物线束、工具进场和固定。']
(out/'复核结论.md').write_text('\n'.join(lines),encoding='utf8')
zpath=out.parent/'v52_运动与复核.zip'
with zipfile.ZipFile(zpath,'w',8,compresslevel=1) as z:
 for p in out.iterdir():z.write(p,'复核/'+p.name)
 for p in files+[p for p in root.glob('M*/*') if p.suffix.lower() in ['.sldasm','.sldprt'] and not p.name.startswith('~')]:z.write(p,p.relative_to(root))
with zipfile.ZipFile(zpath) as z:assert not z.testzip()
