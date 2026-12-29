from seating import *
def probe(cfg):
 P=final(cfg)
 src=np.array([110.,-29.,0.]);Y=np.array([110.,0.,12.75]);report={}
 for i in range(3):
  j=f'{i+1:02d}';frame=f'frame_sector_{i+1}_upper'
  for code,carrier,base,axis,reach in [
   ('B05',frame,src-35.*ez,ez,18.),
   ('B06',frame,src-29.*ez,ez,12.),
   ('B12P','inner_bearing_cap_'+j,Y-61.*ey,ey,10.)]:
   part=P[carrier]
   def rad(inside,outside,u,L):
    return rotated(annulus(base+u*axis,axis,inside,outside,L),i)
   def inter(x):
    return round(float(x.intersect(part).Volume(1.e-6)),6)
   # Nominal ring throughout the full stroke. Press sleeve contacts only the outside ring.
   ring=inter(rad(5.,11.,0.,6.+reach))
   tool=inter(rad(9.85,10.8,6.,reach+8.))
   seat=inter(rad(9.85,10.8,-.10,.10))
   ratio=seat/(np.pi*(10.8**2-9.85**2)*.10)
   if code=='B06':
    seat=rad(9.85,10.8,-.10,.10).intersect(P['fixed_input_bearing_1_'+j]).Volume()
    ratio=seat/(np.pi*(10.8**2-9.85**2)*.10)
   report[code+'_'+j]=dict(座体=carrier,行程=reach,轴承圆环连续扫掠重叠=ring,外圈压套连续扫掠重叠=tool,末端挡肩环区覆盖率=round(float(ratio),6))
   debug(cfg,code,j,ring,tool,ratio)
 write(D/'P0复查'/(cfg+'轴承进场和外圈压套.json'),report)
if __name__=='__main__':
 for cfg in CONFIGS:probe(cfg)
