from model import *
import shutil,itertools
FP=OUT/'零件模型'
C=Path('01_通用');E=Path('02_电机模块');A3=Path('03_机械臂模块')
F='01_打印件';N='02_CNC加工件';B='03_外购件'
def listing(cfg,P,ledger=None):
 big=cfg==CONFIGS[1];c=cfg[:5];arm=cfg.split('_')[-1]
 m=E/c;a=A3/arm
 out={};coverage=set()
 def item(folder,k,name,idx=None,extra=None):
  if k not in P:raise KeyError(k)
  coverage.add(k)
  shape=P[k] if idx is None else P[k].Solids()[idx]
  key=str(folder/(name+'.step'))
  if ledger is not None:ledger[k]=(key,1 if idx is None else len(P[k].Solids()))
  if extra is not None:shape=extra
  if key not in out:out[key]=(k,idx,shape)
  else:
   v=out[key][2]
   if abs(v.Volume()-shape.Volume())>max(.005,v.Volume()*.00005):debug('VAR',cfg,k,name,v.Volume(),shape.Volume())
 for k,n in {'fixed_root_guard_hex':'臂根六边形防护件','fixed_root_receiver_revised':'臂根接收座','root_base_adapter':'臂根下适配环','v25_bottom_lid_with_M28_recess':'底盖与电气载架一体件','root_top_clamp':'臂根上压环','v24_4S_cell_carrier':'4S 电芯支架'}.items():item(C/F,k,n)

 for i in range(1,4):
  tag=f'{i:02d}'
  for key,n in [('fixed_tendon_guide','固定导向块'),('fixed_wet_spool','光筒线盘'),('input_gear_service_cap','主动轮检修盖')]:item(C/F,key+'_'+tag,n+' '+tag)
  for key,n in [('fixed_bevel_input_envelope','主动伞齿轮_试配'),('fixed_bevel_output_envelope','从动伞齿轮_试配'),('fixed_output_shaft','输出轴'),('output_shaft_inner_sleeve','轴内定位套'),('fixed_labyrinth_outboard','外侧阶梯隔环'),('drive_seal_carrier','驱动侧轴封套 '+tag),('output_cartridge_cage','外轴筒')]:item(C/N,key+'_'+tag,n)
  for key,n in [('fixed_oil_seal_drive_side','传动侧轴封'),('fixed_oil_seal_outboard','外侧轴封'),('DIN471_10_clearance_only','挡圈安装空间_不可加工'),('fixed_spool_drive_pin','圆柱销_2.5x18'),('fixed_bearing_inner','内侧支承轴承'),('fixed_bearing_outer','外侧支承轴承'),('fixed_input_bearing_1','输入轴轴承'),('fixed_input_bearing_2','输入轴轴承')]:item(C/B,key+'_'+tag,n)
  item(m/N,'fixed_shaft_'+tag,'输入轴与D形联轴套')
  item(m/B,'removable_motor_'+tag,'电机包络_原厂轴端')
  item(m/B,'motor_wire_root_'+tag,'电机自带线根_方向参考')
  item(m/B,'motor_face_screws_'+tag,'端面螺钉_'+('M4×12' if big else 'M3×6'),0)
  item(m/B,('v30_C620' if big else 'v27_C610')+'_controller_'+tag+'_envelope',('C620电调_原厂壳体与线根' if big else 'C610电调_原厂板体与线根'))
  item(a/B,'continuous_tendon_'+tag,'腱线 '+tag+'_穿线参考')
  for s,n in [('upper','上'),('lower','下')]:item(m/F,f'frame_sector_{i}_{s}',c+f' 扇区{i} '+n)
  item(m/F,'inner_bearing_cap_'+tag,'内侧轴承端盖 '+tag)

 for i in range(1,7):
  item(m/F,f'fixed_cover_lower_panel_{i:02d}',f'下罩板 {i:02d}')
  item(m/F,f'fixed_cover_upper_panel_{i:02d}',f'上罩板 {i:02d}')
 for ang in [60,180,300]:
  for s,n in [('top','上'),('side','侧')]:item(m/F,f'frame_{s}_bridge_{ang}',f'{c} {n}桥片 {ang}')
 for i,side in [(1,'左板'),(2,'右板')]:item(m/F,f'motor_plate_split_{i}',f'{c} 端面电机{side}')
 item(C/F,'v24_central_electronics_canister','一体电气仓')
 item(C/B,'M12_inside_locknut_reference','M12内锁母参考')
 for i in range(1,6 if big else 5):
  from land import modes,label
  free=cq.Shape.importBrep(str(TMP/'armfit'/cfg/(label(i)+'自由.brep'))) if i in modes(cfg) else None
  item(a/F,label(i),f'柔性臂段 {i:02d}',extra=free)
  if i<(5 if big else 4):
   item(a/(F if i%2 else N),f'arm_dovetail_lock_{i:02d}',f'臂段燕尾锁销_接口{i:02d}'+('_带头' if not big and i==2 else ''))
 if not big:item(a/B,'arm_dovetail_lock_02_square_nut','臂段锁销方螺母')
 for k,n in {'v24_ups_envelope':'UPS模块包络','v24_regulator_envelope':'稳压模块包络','v24_pd1002_envelope':'PD1002模块包络','v24_ideal_diode_envelope':'理想二极管模块包络','v24_bms_envelope':'电池管理板包络','v24_M12_USB_C_inside_stem_proxy':'M12 USB-C内端参考','v24_M12_USB_C_outside_flange_proxy':'M12 USB-C外法兰参考','v25_buck_5v_envelope':'5V降压模块包络','v27_STM32F407_controller_envelope':'STM32F407主控包络','v25_M28_panel_socket_assembly':'M28前装面板母座包络','m28_locknut_assumed':'M28锁母参考','m28_terminal_assumed':'M28接线端参考'}.items():item(C/B,k,n)
 for k in P:
  if k.startswith('pad_'):item(C/B,k,'绝缘垫 '+k[-1].zfill(2))
  if k.startswith('v24_21700_cell_'):item(C/B,k,'21700电芯包络')
  if k.startswith('root_crush_sleeve_'):item(C/N,k,'臂根防压套')
  if k.startswith('root_M5_screw'):item(C/B,k,'臂根M5×20螺钉')
  if k.startswith('root_M5_nut'):item(C/B,k,'臂根M5六角螺母')
  if k.startswith('motor_lap_washer'):item(C/B,k,'M3搭接垫片',0)
  if k in ['motor_lap_nuts','core_clamp_M3_nuts'] or k.startswith(('frame_top_','frame_side_')) and k.endswith('_nuts'):item(C/B,k,'M3六角螺母',0,extra=hexprism(np.zeros(3),ez,2.4,through=True))
  if k.startswith(('guard_to_frame_M3x10','cabinet_','cover_mount_m3_screw','inner_cap_m3_screws','service_cap_m3_screws','fixed_output_support_cartridge_screw','core_bridge_M3x10_screws','motor_plate_M3x10_screws','motor_lap_screws','core_clamp_M3x14_screws')) or (k.startswith(('frame_top_','frame_side_')) and k.endswith('_screws')):
   l=12 if k.startswith('frame') else (14 if k.startswith('core_clamp') else 10)
   item(C/B,k,f'M3×{l}内六角圆柱头螺钉',0,extra=screw([0,0,3],ez,l,1.5))
  if k.startswith(('drive_sleeve_m3_set_screws','motor_D_flat_M3x6','M3x8_stop')):
   l=8 if k.startswith('M3x8') else 6
   item(C/B,k,f'M3×{l}平端紧定螺钉',0,extra=cyl([0,0,0],ez,1.5,l))
 assert not (set(P)-coverage),set(P)-coverage
 return out
def make():
 prev={};report={}
 for cfg in CONFIGS:
  P=final(cfg);files=listing(cfg,P)
  debug(cfg,'names',len(files))
  for rel,(k,i,v) in files.items():
   if rel in prev:
    if abs(prev[rel]-v.Volume())>max(.01,.00001*prev[rel]):debug('SHARED?',k,rel,prev[rel],v.Volume())
    continue
   path=FP/rel;path.parent.mkdir(exist_ok=True,parents=True)
   prev[rel]=v.Volume()
   if k.startswith('v30_C620'):
    a=cq.Assembly(name='C620');a.add(v,name='Controller');a.export(str(path))
   else:cq.exporters.export(v,str(path))
   s=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
   good=s.isValid() and len(s.Solids())==len(v.Solids()) and abs(v.Volume()-s.Volume())<max(.01,.0001*v.Volume())
   if not good:debug('FAIL',rel,s.isValid(),s.Volume(),v.Volume(),len(s.Solids()),len(v.Solids()))
   report[rel]=dict(model=cfg,key=k,id=i,valid=bool(good),volume=round(s.Volume(),6),solids=len(s.Solids()))
 plug=next((BASE/'零件模型').rglob('M28-2芯公插头*.step'));path=FP/plug.relative_to(BASE/'零件模型')
 shutil.copyfile(plug,path)
 s=cq.Compound.makeCompound(cq.importers.importStep(str(path)).vals())
 report[str(path.relative_to(FP))]=dict(key='external_plug',valid=s.isValid(),volume=round(s.Volume(),6),solids=len(s.Solids()))
 write(LOG/'独立零件核对.json',report)
 debug(len(report),'pass',sum(r['valid'] for r in report.values()))
if __name__=='__main__':make()
