from geom import *
P0=D/'P0复查'
def evaluate(cfg):
 src=read(P0/(cfg+'配合圆柱面.json'))
 def seat(no,k,ri,a,b):
  x=src[no]['圆柱面'][k]
  good=[r for r in x if r[3] and abs(r[0]-ri)<1.e-4 and r[1]<a+.001 and r[2]>b-.001]
  assert good,(no,k,x,ri,a,b)
  return 2.*good[0][0]
 q={}
 for i in [1,2,3]:
  s=str(i);tag='_%02d'%i
  for num,k,seg,fr,to in [('B02','drive_seal_carrier'+tag,'输出',-12.,-5.),('B05','frame_sector_'+s+'_upper','输入',-35.,-29.),('B06','frame_sector_'+s+'_upper','输入',-29.,-23.),('B12P','inner_bearing_cap'+tag,'输出',-61.,-55.),('C06','output_cartridge_cage'+tag,'输出',5.,12.),('C07','output_cartridge_cage'+tag,'输出',12.,13.5),('C08','output_cartridge_cage'+tag,'输出',13.5,19.5)]:
   dia=seat(seg+s,k,11.,fr,to)
   q[num+'_'+s]=dict(零件=k,名义孔径=dia,座长=to-fr,外径差扫描=[dict(孔减件毫米=e,单侧过盈=max(0.,-e/2),单侧间隙=max(0.,e/2))for e in [-.05,-.02,0.,.02,.05]],说明='同名义直径没有定义压装力。轴封按厂家包胶外径和推荐座孔，轴承按载荷和座材选配。')
  a=seat('输入'+s,'fixed_bevel_input_envelope'+tag,4.01,-12.125,1.975)
  b=seat('输出'+s,'fixed_bevel_output_envelope'+tag,4.01,-54.,-44.625)
  q['轮毂_'+s]=dict(导向孔=[a,b],轴颈=8.0,名义单边间隙=round((a-8.)/2,4),输入轴肩下端面间距=.025,输入上轮毂端面间距=.050,从动侧定位套端面间距=.020)
 pins=read(P0/'锁销与横孔双侧切片匹配.json');q2={}
 for k,r in pins.items():
  if cfg!=r['模型']:continue
  free=next(y for y in r['各段']if y['止退段'])
  g0=np.min([y['各转位余量']for y in r['各段']if not y['止退段']],axis=0);g1=np.array(free['各转位余量'])
  p=q2[k]=dict(装入方向正负15度最小余量=round(float(min(g0[i] for i in range(-15,16))),6),中心止退最大径向侵入=round(float(-min(g1[i] for i in range(-15,16))),6),模型单侧压缩=.05)
  # Parameterized elastic-scale estimates, not a material measurement.
  pitch=np.linspace(-2.,2.,161);a=np.interp(np.abs(pitch),[0.,1.2,2.],[1.45,1.45,1.68])
  p['径向偏差扫描']=[]
  for err in [-.06,-.03,0.,.03,.06]:
   ray=a+err;dr=np.maximum(1.50-ray,0.)
   engaged=np.array([np.sum((pitch<=t)&(dr>0))*.025 for t in np.arange(-2.,2.01,.1)])
   p['径向偏差扫描'].append(dict(自由孔半径偏差=err,最大压缩量=round(float(dr.max()),5),最大环向伸长比=round(float(1.+np.max(dr/ray)),5),接触长度近似=round(float(engaged.max()),3)))
  p['对接触压力和摩擦系数的响应']=[]
  for pressure in [.05,.20,.50,1.0]:
   for mu in [.10,.30,.50]:
    force=math.pi*3.*2.4*pressure*mu
    p['对接触压力和摩擦系数的响应'].append(dict(假定平均接触压强兆帕=pressure,假定摩擦系数=mu,只计直带均布摩擦牛=round(force,4)))
 assert len(q)==24 and all(v['装入方向正负15度最小余量']>0 for v in q2.values())
 record=dict(说明='外圈按公称面核对。陆续装入时的摩擦和弹性因材料未定只列灵敏度。横销保留力按圆柱接触面平均压力乘面积及摩擦系数，不含斜面摩擦、粘滞、分层或磨耗。',座孔=q,横销=q2)
 write(P0/(cfg+'压配与横销止退边界.json'),record);debug(cfg,len(q),len(q2))
if __name__=='__main__':
 for cfg in CONFIGS:evaluate(cfg)
