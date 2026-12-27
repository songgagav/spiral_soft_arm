from pathlib import Path
import math,numpy as np,csv
from scipy.integrate import solve_ivp
out=Path('复核_v54');src=Path('_sw_motion_studies/v54')
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
lines=['# 三腱单向张力与压缩筛查','使用本轮 SW 滑块实算轨迹作输入。每条腱等效刚度 10 N/mm，力臂 17.1875 mm，3 Hz，阻尼比 0.7。弯曲刚度取旧版小位移工况标定值。零张力后允许重新张紧。轴向柔度按本轮各段水平切面每 0.25 mm 插值叠加，积分 1/A。未计摩擦、重力、屈曲、材料非线性和装配顺应性。扭矩按 10.25 mm 半径、85% 效率及 1.2 倍系数估算，仅含腱力。','','|工况|预紧 N|E MPa|松弛帧/101|最高张力 N|总轴力 N|压缩 mm|扭矩需求 N·m|','|---|---|---|---|---|---|---|---|']
s=Path('assembly_arm_base_review/motion43.py').read_text('utf-8-sig')
s=s[s.index('for model,L'):].replace("read(src/(model+'_A_reopen_motion.csv'))","read(Path('_sw_motion_studies/v43')/(model+'_A_reopen_motion.csv'))").replace("data=read(src/","data=read(src/model/")
s=s.replace("['A','AB','A_minus_B']","['A','B','C','AB','A_minus_B','ABCdiff','DA','DB','DC']")
s=s[:s.index('  J=next')]+"""  a=np.loadtxt(next(Path("试配_v52/复核").glob(model+'*截面.csv')),delimiter=',');z=np.arange(.25,a[:,0].max(),.25)
  area=sum(np.interp(z,b[:,0],b[:,1],left=0,right=0) for b in [a[a[:,2]==k] for k in set(a[:,2])]);J=sum(.25/area)
  print(name,J,flush=True)
"""+s[s.index('  for pre'):];exec(s.replace("name+'_reopen_motion.csv'","name+'_motion.csv'"))
