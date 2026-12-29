from printedfit import *
from sliceplates import s as exe
from span import check as spans
import subprocess,time
def assessnew(i,h,src=None,target=None):
 root=target if target is not None else TMP/'层厚试穿'/str(h);root.mkdir(exist_ok=True,parents=True)
 conf=read(dest/f'{i}.json')
 args=conf['settings'][:];args[args.index('--layer-height')+1]=str(h)
 file=root/f'{i}.gcode'
 if not file.exists():
  proc=subprocess.run([str(exe),*args,'--output',str(file),str(src if src is not None else plates[i])],capture_output=True)
  assert proc.returncode==0,str(proc.stderr[-270:])
 write(root/f'{i}.json',conf)
 arr=extrusion(np.fromfile(file,np.uint8))
 e=arr[(arr[:,7]!=1)&(arr[:,7]!=2)]
 layer=e[:,4].min();lh=np.median(e[e[:,4]==layer,5])
 offset=float(layer-lh)-(read(LOG/'全盘挤出路径核对.json')[i]['首层模型高度']-.2)
 out=dict(层高=h,底筏补偿=round(offset,4),首层高=float(lh),各孔={})
 for n,idx,a,(x,y,z),iv,island in paths(i,plates[i]):
  z+=offset
  q=arr[np.abs(arr[:,4]-z)<3.5].astype(float)
  for j in [0,2]:q[:,j:j+2]=(q[:,j:j+2]-[x,y])@rot(-a)
  b=band(q,*iv,z);support=radial(q,*iv,0.,z,1.50).get('支撑',{}).get('疑点线段',0)
  pin=pinset[22 if i in (23,24) else 25].get(idx,np.full(360,1.5))
  g=against(b,pin)
  out['各孔'][n+'_'+str(idx)+'_'+str(iv[0])]=dict(止退=island,支撑=support,最小=round(float(min(g)),5),装配=round(float(min(np.roll(g,15)[:31])),5),最大=round(float(max(g)),5))
 out['边距']=min(v['装配']for v in out['各孔'].values()if not v['止退'])
 out['任意转位']=min(v['最小']for v in out['各孔'].values()if not v['止退'])
 out['支撑']=sum(v['支撑']for v in out['各孔'].values())
 out['最大变形']=max(-v['最小']for v in out['各孔'].values()if v['止退'])
 a=spans(root,i)
 out['桥']=a['桥接最长空段'][0];out['悬']=a['悬垂最长空段'][0]
 debug(i,h,{k:v for k,v in out.items() if k!='各孔'})
 write(root/(str(i)+'孔.json'),out)
 return out
if __name__=='__main__':
 pinset={i:needles(i)for i in [25,22]}
 for i in [27,23]:
  for h in [.20,.16,.12,.10,.14,.18]:
   assessnew(i,h)
