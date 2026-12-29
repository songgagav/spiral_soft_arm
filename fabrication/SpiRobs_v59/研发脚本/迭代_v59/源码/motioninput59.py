from model import *
from cordprint import extrusion
import csv
SW=D/'临时/SW59'
MOT=D/'运动复查'
def fills():
 out={}
 for i in [0,23,24,26,27]:
  e=extrusion(np.fromfile(TMP/'slicedG'/f'{i}.gcode',np.uint8))
  # Rectilinear beads with rounded shoulders. Support and skirt/brim are excluded.
  e=e[(e[:,7]!=1)&(e[:,7]!=2)].astype(float)
  mid=(e[:,:2]+e[:,2:4])*.5
  V=np.linalg.norm(e[:,:2]-e[:,2:4],axis=1)*e[:,5]*(e[:,6]-(1.-np.pi/4.)*e[:,5])
  plate=read(LOG/'切片参数.json')[i]['plate']
  hits=np.zeros(len(V),int)
  for name,obj in read(LOG/'打印盘初筛.json')[plate]['objects'].items():
   lo,hi=np.array(obj['box'])[:,:2];sel=np.all((mid>lo-.2)&(mid<hi+.2),axis=1);hits+=sel
   if not name.startswith(('柔性臂段','光筒线盘')):continue
   f=V[sel].sum()/obj['vol']
   key=(CONFIGS[int(i in [23,24])] if i else '通用')+name
   out[key]=dict(切片体积立方厘米=round(float(V[sel].sum()*.001),5),实体体积立方厘米=round(float(obj['vol']*.001),5),体积分数=round(float(f),6),挤出段数=int(sel.sum()))
   debug(key,out[key])
   assert .14<f<1.1
  assert max(hits)<=1
 write(MOT/'切片有效体积.json',out)
 return out
def run(cfg,vol):
 m=cfg[:5];d=SW/m;out=d/'input';out.mkdir(exist_ok=True)
 inv=list(csv.DictReader((d/'inventory58.tsv').open(encoding='utf-8-sig'),delimiter='\t'))
 Q=final(cfg);rows=[];seen=set()
 for r in inv:
  filename=Path(r['file']);n=filename.stem;v=None;rho=None;purpose='';key=''
  if not r['kg']:continue
  if r['fixed']=='True' and 'spatial_link_'not in n:continue
  assert filename.parent==d,filename
  if n in seen:continue
  seen.add(n)
  a=np.array(r['transform'].split(','),float)
  if n.startswith(m+'_fixed_'):
   key=n[6:].replace('bevel_input_','bevel_input_envelope_').replace('bevel_output_','bevel_output_envelope_')
   v=Q[key];rho=7850.;purpose='轴与伞齿钢材假设'
   if 'spool' in n:rho=1200.*vol['通用光筒线盘 '+n[-2:]]['体积分数'];purpose='光筒直孔与切片等效密度'
  elif n.startswith(m+'_v52arm'):
   j=int(n[-1])+1;key='arm_module_arm_segment_%02d'%j
   v=Q[key];rho=1200.*vol[cfg+'柔性臂段 %02d'%j]['体积分数'];purpose='V58臂段与切片等效密度'
  elif n.startswith(m+'_spatial_link_') or (r['hidden']=='True' and n.startswith('fixed_')):
   rho=.001;purpose='配合引用保留极小惯量'
  elif n.startswith(('tendon_slider_axisZ_proxy','guide_bead')):
   rho=.001;purpose='滑块或导向代理'
  elif n.startswith(('fixed_spool_drive_pin_','fixed_spool_retainer_','removable_motor_cross_pin_')):
   purpose='旧附件占位';rho=.001
   if n.startswith('fixed_spool_drive_pin_'):
    key=n[:-2];v=Q[key];rho=7850.;purpose='实际传动销钢材假设'
  if rho is None:continue
  path='';solid=0.
  if v is not None:
   assert np.allclose(a[:9].reshape((3,3)),np.eye(3),atol=1.e-7)
   v=v.translate(tuple(-a[9:12]*1000.))
   assert len(v.Solids())==1 and v.isValid(),key
   path='new_'+n+'.step'
   cq.exporters.export(v.Solids()[0],str(out/path))
   solid=v.Volume(1e-6)*1.e-9
  rows.append([filename.name,path,round(float(rho),8),float(solid),key,purpose])
 with (d/'mapping.tsv').open('w',encoding='utf8',newline='') as f:
  w=csv.writer(f,delimiter='\t');w.writerows(rows)
 write(MOT/(cfg+'运动件映射.json'),rows)
 debug(cfg,len(rows),sum(bool(t[1]) for t in rows))
if __name__=='__main__':
 fills()
