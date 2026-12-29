from illustrate import *
def picture(cfg,keys,cam,out,w,h):
 rot=basis(cam);v=np.vstack([mesh(cfg,k)[0]for k in keys])@rot
 ctr=(v.min(0)+v.max(0))*.5;span=np.ptp(v,axis=0)
 scale=.94*min(w/span[0],h/span[1]);center=ctr@rot.T
 img,_=render(cfg,keys,cam,w,h,center,scale,overall=True)
 img.save(TMP/(cfg+out+'.png'))
def run():
 for c in CONFIGS:
  keys=list(meta(c));picture(c,keys,[.66,-1.,.32],'full',984,1640 if c==CONFIGS[0]else 2440)
  k=[n for n in keys if n.endswith('_01')and n.startswith(('fixed_oil_seal','fixed_shaft','fixed_output','fixed_spool','fixed_bevel','fixed_bearing','fixed_input','fixed_wet','removable_motor','output_shaft_inner','motor_face','motor_wire','fixed_labyrinth'))]
  picture(c,k,[1.,.60,.56],'trans',964,1740)
if __name__=='__main__':run()
