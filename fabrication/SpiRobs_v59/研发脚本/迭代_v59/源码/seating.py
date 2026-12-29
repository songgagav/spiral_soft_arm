from model import *
def annulus(p,u,bore,outer,width):
 return cyl(p,u,outer,width).cut(cyl(np.asarray(p)-u*.5,u,bore,width+1))
def seat_trial(cfg,P):
 X={};O=np.array([110.,-29.,0.]);T=np.array([110.,0.,12.75]);rec={}
 # Retain the whole 12 mm stack on its outer race. The original through bore let the lower bearing fall.
 for i in range(3):
  j=f'{i+1:02d}';key=lambda name:name+'_'+j
  F=f'frame_sector_{i+1}_upper'
  def loc(t):return rotated(t,i)
  profile=[(9.6,-35.),(11.,-35.),(11.,-22.7),(11.16,-22.38),(11.28,-22.38),(11.28,-35.58),(9.6,-35.58)]
  ring=cq.Workplane('XZ',origin=(110.,-29.,0.)).polyline(profile).close().revolve(360,(0.,0.),(0.,1.)).val()
  X[F]=P[F].fuse(loc(ring))
  assert abs(X[F].Volume(1e-6)-P[F].Volume(1e-6)-134.8665)<.02,(cfg,F,X[F].isValid(),X[F].Volume(1e-6)-P[F].Volume(1e-6))
  k=key('fixed_input_bearing_2')
  X[k]=P[k].translate((0,0,-2.))
  # Integrate the inner-ring limit with the pinion. Reduce the opposite shoulder to the catalogued contact diameter.
  k=key('fixed_bevel_input_envelope')
  hub=annulus(O-22.87*ez,ez,5.11,6.12,10.805)
  X[k]=P[k].fuse(loc(hub)).clean()
  k=key('fixed_shaft')
  X[k]=P[k].cut(loc(annulus(O-36.2*ez,ez,6.12,8.,1.2))).clean()
  k=key('inner_bearing_cap')
  cap=P[k].cut(loc(cyl(T-62.15*ey,ey,9.6,2.)))
  X[k]=cap.fuse(loc(annulus(T-61.15*ey,ey,11.,11.18,6.15))).clean()
  k=key('output_shaft_inner_sleeve')
  X[k]=P[k].fuse(loc(annulus(T-54.90*ey,ey,4.88,6.12,1.025))).clean()
  k=key('fixed_labyrinth_outboard')
  X[k]=P[k].fuse(loc(annulus(T+12.72*ey,ey,9.60,10.45,.78))).clean()
 # Registration only. Six M5 clamping positions and metal compression sleeves remain separate.
 root='fixed_root_receiver_revised';v=P[root];anchors=[]
 for j in [1,2]:
  b=box(P['fixed_root_dowel_%02d'%j]);center=(b[:3]+b[3:])*.5
  center[2]=0.
  a=cyl(center-8.*ez,ez,3.22,8.)
  l=cyl(center-.25*ez,ez,3.,4.15)
  m=cq.Solid.makeCone(3.,2.6,.45,V(*(center+3.90*ez)),V(*ez))
  v=v.fuse(a,l,m).clean();anchors.append(center.round(5).tolist())
 X[root]=v
 Q={**P,**X}
 for j in [1,2]:Q.pop('fixed_root_dowel_%02d'%j)
 bs={n:box(s) for n,s in Q.items()}
 out=TMP/'seats'/cfg;out.mkdir(parents=True,exist_ok=True)
 for name,v in X.items():
  assert v.isValid()and len(v.Solids())==1,(name,v.isValid(),len(v.Solids()))
  dv=round(v.Volume(1e-6)-P[name].Volume(1e-6),4)
  debug(name,dv)
  v.exportBrep(str(out/(name+'.brep')))
  rec[name]=dict(体积变化=dv)
 write(out/'index.json',dict(数据=rec,定位柱=anchors))
 for name,v in X.items():
  other={k:s for k,s in Q.items() if k!=name}
  hits=sweepcheck(v,other,bs)
  if hits:debug('HIT',name,hits)
  rec[name]['重叠']=hits
 write(D/'P0复查'/(cfg+'轴承与一体定位.json'),dict(数据=rec,定位柱=anchors))
if __name__=='__main__':
 for cfg in CONFIGS:seat_trial(cfg,prior_seats(cfg))
