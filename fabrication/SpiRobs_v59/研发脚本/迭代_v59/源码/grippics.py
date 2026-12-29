from wirepics import *
def imagegroup(cfg):
 big=cfg==CONFIGS[1];suffix='长' if big else '短';q=read(P0/(cfg+'竖直托持.json'))
 rows={r['code']:r for r in build(cfg)};a=[]
 def solid(k,c=grey,d=0.,clip=None):
  a.append((ill.mesh(cfg,k)if isinstance(k,str)else raw(k),c,d,clip))
 def show(n,cam,center,field):
  pic(n,a,cam,center,field);a.clear()
 def rods(k,span=28.,d=0.):
  R=q[k]['底托直径']/2 if k else 3.
  pts=q[k]['托点']if k else q['外架托点']
  for p in pts:
   u=np.array(p);solid(cyl(u,-ez,R,span),amber,d)
   solid(cyl(u-span*ez,-ez,R+1.6,1.8),red,d)
 for k in rows['A01']['now']:solid(k)
 rods('',23.);show('脚'+suffix,[.11,-.26,-1.],[0.,0.,-215.],441.)
 m=rows['D12']['now']
 for k in m:solid(k,grey if k.startswith('motor_plate')else charcoal)
 rods('D12',26.)
 show('托板'+suffix,[.08,-.12,-1.],[0.,0.,-118.-18.*big],332.)
 for k in m:solid(k,grey if k.startswith('motor_plate')else charcoal)
 for k in rows['D13']['now']:solid(k,blue,-11*ez)
 rods('D12',37.);show('底孔'+suffix,[.68,-.66,-1.04],[20.,0.,-130.-16.*big],312.)
 for k in m:solid(k,mint if k.startswith('motor_plate')else grey)
 rods('D12',74.)
 for k in rows['D13']['now']:solid(k,blue)
 for x in read(LOG/(cfg+'逐钉工具空间.json')):
  if x['步骤']=='D13':
   p=np.array(x['起点']);solid(cyl(p,-ez,1.65,81.),blue)
 show('底批'+suffix,[1.,-.25,-.46],[5.,0.,-127.-17.*big],325.)
 if big:return
 solid('fixed_root_receiver_revised',grey);rods('A11',25.)
 for k in rows['A12']['now']:solid(k,blue,-11.*ez)
 show('三耳底托',[.25,-.47,-1.],[0.,0.,-18.],242.)
 for code,title,span,center,field,cam in [('E04','托架底',20.,[-18.5,0.,-96.],101.,[.2,-.33,-1.]),('E06','托仓',35.,[0.,0.,-212.],229.,[.2,-.47,-1.]),('F13','托盖',22.,[0.,0.,-245.],209.,[.17,-.23,-1.])]:
  for k in rows[code]['now']:solid(k,grey if k.startswith(('v24_4','v24_central','v25_bottom'))else charcoal)
  if code=='F13':
   for k in rows['F14']['now']:solid(k,blue,-10*ez)
  rods(code,span);show(title,cam,center,field)
 from model import final
 Q=final(cfg)
 # Cut the CAD solids so the section contains coloured end faces rather than overlapping skins.
 def section(k,c):
  sh=Q[k].intersect(block(70.,-92.,-58.,40.,148.,106.))
  assert sh.Volume()>0.
  solid(sh,c)
 # The section plane is drawn through the real bearing axes.
 for k,c in [('fixed_input_bearing_1_01',mint),('fixed_input_bearing_2_01',mint),('fixed_shaft_01',charcoal),('frame_sector_1_upper',grey),('fixed_bevel_input_envelope_01',amber)]:
  section(k,c)
 show('输入座',[1.,0.,0.],[110.,-29.,-27.],43.)
 for k,c in [('fixed_bearing_inner_01',mint),('inner_bearing_cap_01',grey),('output_shaft_inner_sleeve_01',amber),('fixed_output_shaft_01',charcoal),('fixed_bevel_output_envelope_01',blue)]:
  section(k,c)
 show('定位套',[1.,0.,0.],[110.,-54.,12.75],34.)
 for k,c in [('fixed_bearing_outer_01',mint),('fixed_labyrinth_outboard_01',blue),('fixed_oil_seal_outboard_01',amber),('output_cartridge_cage_01',grey),('fixed_output_shaft_01',charcoal)]:
  section(k,c)
 show('外筒',[1.,0.,0.],[110.,15.,12.75],38.)
 # Local axes for the first panel, looking from below.
 def rot(k):return (ill.mesh(cfg,k)[0]@np.array([[.5,.8660254,0.],[-.8660254,.5,0.],[0.,0.,1.]]),ill.mesh(cfg,k)[1])
 for name,d in [('卡肩',-1.),('抠位',0.),('拉出',18.)]:
  for j in range(1,4):a.append((rot(f'frame_sector_{j}_lower'),grey,0.,None))
  a.append((rot('fixed_cover_lower_panel_01'),mint,max(0.,d)*ey,None))
  for s in (-1,1):
   if d<0:
    solid(cyl([s*35.,146.82,-232.],ey,8.,17.),amber)
   else:solid(block(53*s-7.,123.84+d,-267.,14.,14.,36.),amber)
  if d<0:show(name,[.02,1.,-.53],[0.,145.,-225.],176.)
  else:show(name,[.12,-.30,-1.],[0.,144.+d*.5,-235.],182.)
if __name__=='__main__':
 for cfg in CONFIGS:imagegroup(cfg)
