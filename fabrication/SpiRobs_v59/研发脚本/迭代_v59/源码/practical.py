from model import *
from order import build
from fastener import sweepbolt
def volumecheck(cfg):
 Q=final(cfg);B={n:box(v)for n,v in Q.items()}
 order={r['code']:r for r in build(cfg)}
 out={}
 def trial(code,label,body,i=None,whitelist=None):
  n=code+'_'+label+('_'+str(i+1)if i is not None else '')
  q=body if i is None else rotated(body,i)
  prev=order[code]['prev'] if whitelist is None else whitelist
  h=sweepcheck(q,{k:Q[k]for k in prev if not k.startswith('continuous_tendon')},B)
  out[n]=h
  if h:debug(cfg,n,h)
 def ring(o,u,ri,ro,L):return cyl(o,u,ro,L).cut(cyl(np.array(o)-u,u,ri,L+2.))
 for i in range(3):
  tag=f'{i+1:02d}'
  trial('B02','轴封从大口压入',ring([110,-12,12.75],ey,5.05,11,22),i)
  trial('C06','轴封从大口压入',ring([110,5,12.75],ey,5.05,11,32),i)
  trial('B11','定位套同轴推入',ring([110,box(Q['output_shaft_inner_sleeve_01'])[4],12.75],-ey,4,6.12,21),i)
  for code,keys in [('B04',['drive_sleeve_m3_set_screws_'+tag]),('B13',['M3x8_stop_0_'+tag,'M3x8_stop_1_'+tag])]:
   for name in keys:
    for j,s in enumerate(Q[name].Solids()):
     v=next(g for g in s.Faces() if g.geomType()=='CYLINDER')
     travel=60.
     c=np.array(v.Center().toTuple());d=np.array(order[code]['axes'][name])
     r=v._geomAdaptor().Cylinder().Radius()
     h=max(np.array(z.toTuple())@d for z in v.Vertices())
     trial(code,name+'_'+str(j),cyl(c+d*(h-c@d),-d,r,travel),None)
  gear=Q['fixed_bevel_input_envelope_'+tag]
  d=vector(i*120.,-.5*ey)
  for z in [0,.5,1.,3.,5.,7.,10.,12.,13.,14.,15.,17.,19.,21.,22.,24.,25.,27.,28.,30.,32.,34.,36.,38.,40.,42.]:
   t=gear.translate(tuple(d+z*ez));trial('B07','偏心下放'+str(z)+'路'+tag,t,None,[k for k in ['frame_sector_'+str(i+1)+'_upper','drive_seal_carrier_'+tag,'fixed_oil_seal_drive_side_'+tag] if overlap(box(t),B[k])])
  for off in [.1,.2,.3,.4]:
   t=gear.translate(tuple(d*off/.5))
   trial('B07','回中'+str(off)+'路'+tag,t,None)
  # Pin pusher and non-driving side back tool both fit through the through-bore.
  trial('C02','输入细推杆',cyl([119,0,12.75],ex,1.16,28),i)
  trial('C02','输入夹持杆',cyl([147,0,12.75],ex,4.5,60),i)
  trial('C02','退出细推杆',cyl([101,0,12.75],-ex,1.16,24),i)
  trial('C02','内侧杆座',cyl([77,0,12.75],-ex,4.5,48),i)
  trial('C02','贯孔线针',cyl([90,-1.2,19.55],ex,.25,44),i)
  trial('C03','张开到内径10.3外径17',ring([110,3.7,12.75],ey,5.15,8.5,52),i)
  # Clearance probes only. Jaw diameters are an assumption pending delivery of pliers.
  for side in (-1,1):
   trial('C03','钳尖'+str(side),cyl([110+side*2.5,3.8,19.4],ey,.58,4.4),i)
   trial('C03','钳臂'+str(side),cyl([110+side*2.5,8.2,19.4],ey,1.85,45),i)
   trial('C03','退钳'+str(side),cyl([110+side*3.,53.2,19.4],ey,5.,82),i)
  trial('C03','握持',cyl([110,135.2,19.4],ey,22.,76),i)
  for tag,r,y,z,x in [('上压轴承',10.84,0.,-29.,-29.),('上压轴承二',10.84,0.,-23.,-29.)]:
   trial('B05' if z==-29 else 'B06',tag,ring([110,x,z],ez,9.5,r,112.),i)
  trial('B12P','从动轴承压外圈',ring([110,-55.,12.75],ey,9.5,10.84,100.),i)
  trial('B12P','从动轴承自大口压入',ring([110,-61.,12.75],ey,5.05,11.,66.),i)
  trial('C08','外轴承压外圈',ring([110,19.5,12.75],ey,9.5,10.84,100.),i)
  trial('B02','驱动侧压套',ring([110,-5.,12.75],ey,9.5,10.84,100.),i)
  trial('C06','外轴封压套',ring([110,12.,12.75],ey,9.5,10.84,100.),i)
  debug(cfg,'drive done',i,len(out))
 for tag in ['60','180','300']:
  k='frame_side_'+tag+'_nuts';v=Q[k]
  for x in [.05,.5,1,2,3,4,6,8,10,12]:trial('A06','内送'+tag+'_'+str(x),v.translate(tuple(-x*np.array(order['A06']['axes'][k]))))
 for dz in [0.,1.,3.,8.,16.,25.,30.,44.,80.,125.,160.,185.]:
  trial('F05','M12锁母轴向'+str(dz),Q['M12_inside_locknut_reference'].translate((0.,0.,float(dz))))
 trial('F05','M12套筒外径26',ring([-7.25,0.,-228.],ez,10.55,13.,183.))
 trial('F05','M12手握直径48',cyl([-7.25,0.,-45.],ez,24.,85.))
 trial('F03','M28套筒外径42',ring([40.,0.,-236.],ez,19.25,21.,180.))
 trial('F03','M28手握直径50',cyl([40.,0.,-56.],ez,25.,80.))
 write(LOG/(cfg+'关键进场实体复核.json'),out)
 debug(cfg,len(out),'hits',sum(bool(v)for v in out.values()))
if __name__=='__main__':
 for cfg in CONFIGS:volumecheck(cfg)
