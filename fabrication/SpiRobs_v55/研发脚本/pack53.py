from pathlib import Path
import csv,zipfile
root=Path('_sw_motion_studies/v53'); out=Path('复核_v53')
def read(f):return list(csv.DictReader(f.open(encoding='utf-8-sig')))
lines=['# v53 运动复算','解压后打开相应 spatial_integrated 装配体，选择 V53 B、V53 C 或 V53 ABCdiff，点击计算再播放。旧版 Range test AB 和 Range test A_minus_B 不可用。三腱差动输入为 1、−0.6、−0.4 rad/s，每组 1 秒。','|算例|末端 X/Y/Z mm|最大末段误差 mm|收线最大误差 mm|','|---|---|---|---|']
files=[]
for model in ['M2006','M3508']:
 for case,ratio in [('B',[0,1,0]),('C',[0,0,1]),('ABCdiff',[1,-.6,-.4])]:
  def f(k):return root/model/(model+'_range_'+case+'_'+k+'.csv')
  c,m,a=[read(f(k)) for k in ('chain','motion','armread')]
  assert len(c)==303 and len(m)==len(a)==101
  d=max(float(r['delta_mm']) for r in a)
  h=max(abs(float(m[round(float(r['t'])*100)]['slider'+r['axis']+'_dz_mm'])-10.25*float(r['spool'])) for r in c)
  assert max(abs(float(m[-1]['slider%d_dz_mm'%(i+1)])+10.25*x) for i,x in enumerate(ratio))<.001
  xyz='/'.join('%.2f'%float(m[-1]['tip_'+i+'_mm']) for i in 'xyz')
  print(model,case,xyz,d,h,flush=True)
  assert d<.001 and h<.001 and all(r['visible']=='1' for r in a) and max(abs(float(x['arm_mm'])-float(y['tip_x_mm'])) for x,y in zip(a,m))<.01
  lines.append(f'|{model} {case}|{xyz}|{d:.3g}|{h:.3g}|')
  files.extend(f(k) for k in ('chain','motion','armread','cable_loads'))
lines+=['','分段刚体参考件仍参与动力学。SW 弹簧可承受负力，只受拉处理另见运动与压缩。该表同时复用 v52 的 A、AB 和 A_minus_B。未做连续体应力、通道接触反力、屈曲、轴封摩擦和全行程碰撞验证。不能由本组结果确认电机额定裕量和最大臂长。']
(out/'算例说明.md').write_text('\n'.join(lines),encoding='utf8')
for name in ['运动','装配']:
 zpath=Path('v53_'+name+'复核.zip')
 with zipfile.ZipFile(zpath,'w',8,compresslevel=1) as z:
  for p in out.iterdir():
   if (p.name in ['运动与压缩.md','算例说明.md','求解.txt'])==(name=='运动'):z.write(p,p.name)
  if name=='运动':
   for p in files+[p for p in root.glob('M*/*') if p.suffix.lower() in ['.sldasm','.sldprt'] and not p.name.startswith('~')]:z.write(p,p.relative_to(root))
 with zipfile.ZipFile(zpath) as z:assert not z.testzip()
