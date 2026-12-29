from geom import *
from collections import defaultdict
MDIR=TMP/'manualmesh'
PRINT= D/'制作'
def axis(a):return [-np.cos(np.deg2rad(a)),-np.sin(np.deg2rad(a)),0.]
def build(cfg):
 big=cfg==CONFIGS[1]
 meta=read(MDIR/cfg/'index.json')
 old={x['number']:x['names'] for x in plan(CONFIGS[0])[1]}
 rows=[];scenes=defaultdict(list);assigned=set()
 def find(prefix):return sorted(n for n in meta if n.startswith(prefix))
 def step(key,title,group,vec='d',bench='主机',show=None,merge=None,mode='solid',view=None):
  if merge:group=list(scenes[merge])
  if isinstance(group,int):group=old[group]
  if isinstance(group,str):group=[group]
  now=list(group)
  for n in now:assert n in meta,(n,key)
  if not merge:
   assert not (set(now)&assigned),(now,key)
   assigned.update(now)
  def orient(v):
   if isinstance(v,str):v={'d':[0,0,-1.],'u':[0,0,1.],'l':[-1.,0,0],'r':[1.,0,0],'f':[0,1.,0],'b':[0,-1.,0]}[v]
   return [float(i) for i in v]
  if callable(vec):vectors={n:orient(vec(n)) for n in now}
  else:vectors={n:orient(vec) for n in now}
  part=now if show is None else (now[:show] if isinstance(show,int) else list(show))
  rows.append(dict(code=key,chapter=chapter,title=title,bench=bench,now=now,prev=list(scenes[bench]),axes=vectors,show=part,merge=merge,mode=mode,view=view))
  scenes[bench].extend(now)
 def lane(v):
  def f(k):
   i=int(k.split('_')[-2] if k.startswith('fixed_output_support_cartridge_screw') else k[-2:])-1
   a=np.deg2rad(120*i)
   return [np.cos(a)*v[0]-np.sin(a)*v[1],np.sin(a)*v[0]+np.cos(a)*v[1],v[2]]
  return f
 def radial(n):
  a=int(n.split('_')[-1 if 'bridge' in n else -2]);return axis(a)
 def arms(i):return 'arm_module_arm_segment_%02d'%i
 f=lane([0,1,0]);b=lane([0,-1,0]);l=lane([-1,0,0])
 chapter='框架与臂根接收座'
 step('A01','下扇区围合',1,mode='bench')
 step('A02','合上三个上扇区',7)
 for i,(name,idx,verb) in enumerate([('top',8,'上'),('side',9,'侧')]):
  dr='d' if i==0 else radial
  nuts=sorted(k for k in meta if k.startswith('frame_'+name) and k.endswith('_nuts'))
  screws=sorted(k for k in meta if k.startswith('frame_'+name) and k.endswith('_screws'))
  step('A0'+str(3+i*3),verb+'桥片背面预置螺母',nuts,('u' if i==0 else lambda n:-np.array(radial(n))),show=1,mode='pocket')
  step('A0'+str(4+i*3),'装入'+verb+'桥片',idx,dr,show=1)
  step('A0'+str(5+i*3),'锁紧'+verb+'桥片',screws,dr,show=1)
 step('A09','辨认三耳接收座',52,bench='接收座',mode='bench')
 step('A10','将螺母放入背面六角穴',find('root_M5_nut'),'u','接收座',show=1)
 step('A11','托入三耳接收座',[],'u',merge='接收座',show=['fixed_root_receiver_revised'])
 step('A12','从底部锁住三个固定耳',5,'u')
 chapter='伞齿传动与轴封'
 step('B01','辨认驱动侧轴封套',find('drive_seal_carrier'),bench='内轴封',mode='bench',show=1)
 step('B02','压入传动侧轴封',27,b,'内轴封',show=1)
 step('B03','沿输出轴线送入轴封套',[],f,merge='内轴封',show=['drive_seal_carrier_01','fixed_oil_seal_drive_side_01'])
 step('B04','固定轴封套',29,show=1)
 step('B05','装下层输入轴承',find('fixed_input_bearing_1_'),show=1)
 step('B06','装上层输入轴承',find('fixed_input_bearing_2_'),show=1)
 step('B07','偏移后放入主动伞齿轮',31,show=1,mode='offset')
 step('B08','放入从动伞齿轮',32,f,show=1)
 step('B09','从下方穿输入轴',33,'u',show=1)
 step('B10','从线盘侧穿输出轴',34,b,show=1)
 step('B11','装内侧定位套',35,f,show=1)
 step('B12','支稳内侧轴承端盖',37,bench='内端盖',show=1,mode='bench')
 step('B12P','台面压入内侧轴承',find('fixed_bearing_inner'),b,'内端盖',show=1)
 step('B13','固定两个轮毂',find('M3x8_stop'),l,show=['M3x8_stop_0_01','M3x8_stop_1_01'])
 step('B14','合上预装轴承的端盖',[],f,merge='内端盖',show=['inner_bearing_cap_01','fixed_bearing_inner_01'])
 step('B15','紧固内侧端盖',38,f,show=1)
 step('B16','盖上检修口',39,show=1)
 step('B17','紧固检修盖',40,show=1)
 chapter='光筒线盘与绕线'
 step('C00','裸盘穿孔并固定短线头',41,b,'线盘',show=1,mode='bench')
 step('C01','套入已穿线的光筒线盘',[],b,merge='线盘',show=1)
 step('C02','对孔穿入传动销',42,l,show=1)
 step('C03','由轴端撑开装入挡圈',43,b,show=1,mode='elastic')
 step('C04','留安全圈并从盘底引线',[],mode='tendon',show=['continuous_tendon_01'])
 step('C05','辨认外轴筒的大口端',find('output_cartridge_cage'),b,'外轴筒',show=1,mode='bench')
 for j,(name,title) in enumerate([('fixed_oil_seal_outboard','先放深侧轴封'),('fixed_labyrinth_outboard','接着放阶梯隔环'),('fixed_bearing_outer','最后压入外轴承')]):
  step(f'C0{6+j}',title,find(name),b,'外轴筒',show=1)
 step('C09','外轴筒整体入位',[],b,merge='外轴筒',show=['output_cartridge_cage_01','fixed_oil_seal_outboard_01','fixed_labyrinth_outboard_01','fixed_bearing_outer_01'])
 step('C10','锁紧外轴筒双耳',47,b,show=2)
 chapter='电机板与电调'
 for num in [2,1]:
  bench='右板' if num==2 else '左板';lanes=[1] if num==2 else [2,3]
  def by(p):return [k for k in find(p) if any('_%02d'%i in k for i in lanes)]
  n=1 if num==2 else 5
  step(f'D0{n}',bench+'独立上台架','motor_plate_split_'+str(num),bench=bench,mode='bench')
  step(f'D0{n+1}',bench+('自上滑入 C620' if big else '水平扣入 C610'),by(('v30_C620','v27_C610')),'d',bench,mode='elastic',show=1)
  step(f'D0{n+2}',bench+'装入电机并理出线根',by('removable_motor')+by('motor_wire_root'),'u',bench,show=[by('removable_motor')[0],by('motor_wire_root')[0]])
  step(f'D0{n+3}',bench+'锁紧电机端面',by('motor_face_screws'),'d',bench,show=1)
 step('D09','沿搭接面平推右板',[],'l','左板',merge='右板')
 step('D10','放搭接螺母','motor_lap_nuts','d','左板')
 step('D11','垫片与螺钉从下面装入',['motor_lap_washers','motor_lap_screws'],'u','左板')
 step('D12','三台电机一起入座',[],'u',merge='左板')
 step('D13','从底部固定电机板','motor_plate_M3x10_screws','u')
 step('D14','锁住输出轴 D 形面',find('motor_D_flat'),l,show=1)
 chapter='一体电气仓'
 step('E01','支承电芯托架','v24_4S_cell_carrier',bench='托架',mode='bench')
 step('E02','插入四个无电占位件',11,'d','托架')
 step('E03','支承空电气仓',12,'u','电气仓',mode='bench')
 step('E04','将托架送入电气仓',[],'u','电气仓',merge='托架')
 step('E05','从仓顶固定托架','cabinet_tray_M3x10_screws','d','电气仓')
 step('E06','从底部托入电气仓',[],'u',merge='电气仓')
 step('E07','从接收座上方固定电气仓','cabinet_root_M3x10_screws','d')
 chapter='底盖、插座与板卡'
 lid='底盖'
 step('F01','单独支承一体底盖','v25_bottom_lid_with_M28_recess','u',lid,mode='bench')
 step('F02','从外侧送入 M28 前装母座',['v25_M28_panel_socket_assembly','m28_terminal_assumed'],'u',lid)
 step('F03','从内侧装 M28 锁母','m28_locknut_assumed','d',lid)
 step('F04','由盖外穿入 M12 接口',16,'u',lid)
 step('F05','穿过托台缺口锁紧 M12','M12_inside_locknut_reference','d',lid)
 for i,(pads,name,title,u) in enumerate([([8],'v24_pd1002_envelope','PD1002','f'),([1],'v24_bms_envelope','电池管理板','b'),([2],'v24_ideal_diode_envelope','理想二极管','l'),([6],'v24_regulator_envelope','稳压模块','d'),([7],'v24_ups_envelope','UPS 模块','d'),([3],'v25_buck_5v_envelope','5 V 降压板','d'),([4,5],'v27_STM32F407_controller_envelope','主控板','d')]):
  step(f'F{6+i:02d}','定位'+title,['pad_'+str(j) for j in pads]+[name],u,lid,mode='adhesive')
 step('F13','整理线束后合底盖',[],'u',merge=lid)
 step('F14','固定底盖','cabinet_lid_M3x10_screws','u')
 chapter='臂根与导向'
 step('G01','对准定位柱放入下适配环',53)
 step('G02','将三条腱线穿入导向块',54,show=1)
 step('G03','引线穿过第一臂段',55)
 step('G04','放入六个防压套',56,show=1)
 step('G05','合上臂根压环',57)
 step('G06','对角固定臂根',58,show=1)
 step('G07','套入六边形防护件',59)
 step('G08','固定防护件','guard_to_frame_M3x10')
 chapter='臂段与梢端'
 for i in range(1,5 if big else 4):
  step(f'H{2*i-1:02d}',f'穿线接合臂段 {i+1:02d}',arms(i+1))
  locks=['arm_dovetail_lock_%02d'%i]
  if i==2 and not big:step('H03N','从短臂接口背面放方螺母','arm_dovetail_lock_02_square_nut',axis(210))
  step(f'H{2*i:02d}',f'固定接口 {i:02d} 的'+('打印锁销' if i%2 else '金属锁件'),locks,axis(30),mode='pocket' if len(locks)>1 else 'solid')
 step('H09','梢端三孔分别打结',44,mode='tendon')
 chapter='封罩与收尾'
 step('J01','逐片扣合下罩板',67,lambda n:axis(-30+60*int(n[-2:])),show=1,mode='elastic')
 for i in range(6):
  step(f'J{2*i+2:02d}',f'装入上罩板 {i+1:02d}',68+i*2,axis(30+i*60))
  a=axis(30+i*60);up=[.60530*a[0],.60530*a[1],-.795994] if i%2 else 'd'
  step(f'J{2*i+3:02d}',f'固定上罩板 {i+1:02d}',69+i*2,lambda k:up if k==old[69+i*2][1] else a)
 assert assigned==set(meta),set(meta)-assigned
 assert len(set(scenes['主机']))==len(scenes['主机'])==len(meta)
 return rows
if __name__=='__main__':
 for cfg in CONFIGS:
  l=build(cfg);print(cfg,len(l));write(LOG/(cfg+'装配次序.json'),l)
