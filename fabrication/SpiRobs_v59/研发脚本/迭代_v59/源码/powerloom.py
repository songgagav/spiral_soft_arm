from servicewire import *
def extend(cfg,staged=None):
 big=cfg==CONFIGS[1];src=read(TMP/(cfg+'电源与总线初排.json')) if staged is None else staged
 cu={};wi={}
 for i in range(3):
  j=str(i+1);esc=('v30_C620'if big else 'v27_C610')+f'_controller_0{j}_envelope'
  powplug='电源中接'+j;canplug='CAN中接'+j
  cu[powplug]=boxproxy(i,True);cu[canplug]=boxproxy(i,False)
  def fill(k,q,r,ends,grp=None):
   wi[k]=dict(group=grp or k,ribbon=grp is not None,p=np.array(q),r=r,ports=ends)
  for name,end in [('母线',powplug),('CAN主控',canplug)]:
   k=name+j;d=src[k];fill(k,d['q'],d['r'],[None,end])
  q=np.array(src['电调电源'+j]['q']);s=arc(q)
  if big:
   k='C620电源'+j
   # The raw 4 mm round section ends at 157.2 mm. The distal paired portion is checked at a larger radius.
   fill(k+'A',q[s<=154.0],2.,[esc,None])
   fill(k+'B',q[s>=153.5],3.70,[None,powplug])
   wi[k+'A'].update(group=k,ribbon=True);wi[k+'B'].update(group=k,ribbon=True)
   can='C620通信插头'+j
   cu[can]=rotated(obb(pt620(i,8.025,8.175,-23.475),mat620(i)[1][0],-ez,5.53,3.70,6.25),i)
   fill('C620信号'+j,src['CAN电调'+j]['q'],1.35,[can,canplug])
  else:
   # Sample the actual branch separation at the C610 end. The sheath is enveloped by overlapping probes.
   w=ribbon(q,turn(i,N610),face(i,True))
   h=np.interp(s,[0.,6.,17.,22.,27.,289.],[7.794,6.115,3.03,2.5,2.5,2.5])
   c=np.interp(s,[0.,6.,17.,22.],[0.,-.058,-.21,-.24])
   pw='C610电源'+j
   for n,dx in enumerate([-1,1]):
    x=q+w*(dx*h+c)[:,None];x[0]=turn(i,pt610([-7.64,7.95][n],25,.38))
    fill(pw+'分线'+str(n),x[s<22.5],1.155,[esc,None],pw)
   for n,dx in enumerate(np.arange(-2.50,2.51,1.)):
    x=q+w*(dx+c)[:,None]
    fill(pw+'护套'+str(n),x[s>=21.5],1.40,[None,powplug],pw)
   q=np.array(src['CAN电调'+j]['q']);w=ribbon(q,turn(i,N610),face(i,False))
   for n,f in enumerate([-1.,1.]):
    x=q+.625*f*w;x[0]=turn(i,pt610(7.745+f*.625,25.,-2.42))
    fill('C610通信'+j+str(n),x,.5,[esc,canplug])
 return cu,wi
def full_outer(cfg):
 C,W=loom_motor(cfg);C1,W1=extend(cfg)
 return {**C,**C1},{**W,**W1}
if __name__=='__main__':
 for cfg in CONFIGS:
  p=final(cfg);c,w=full_outer(cfg)
  t=check_all(cfg,p,c,w,'外部线束')
