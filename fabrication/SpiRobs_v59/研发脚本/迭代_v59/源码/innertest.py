from powerloom import *
def room(cfg):
 a=field(cfg)
 u,v=np.indices(a.shape[:2]);np.minimum(a,(63.-np.hypot(u+origin[0],v+origin[1]))[:,:,None],out=a)
 # Board-only proxies are solid. Do not use the empty side of an unsigned surface distance field.
 for n,d in read(MDIR/cfg/'index.json').items():
  if not n.startswith(('v24_','v25_','v27_STM')) or not n.endswith('_envelope'):continue
  b=np.array(d['bbox'])
  low=np.ceil(b[:3]-origin).astype(int);high=np.floor(b[3:]-origin).astype(int)
  a[tuple(slice(x,y+1)for x,y in zip(low,high))]=0.
 return a
def special(a):
 data={}
 def setwire(k,seed,L,r,R,d0,d1,ps,h=5.,margin=.7,start=4.,end=4.):
  q,z,_=smooth(a,seed,L,r,R,d0,d1,h=h,start=start,end=end,extra=margin,maxiter=620,dx=.76)
  s=arc(q);g=atgrid(a,q);sel=(s>r+1.)&(s<(s[-1]-r-1.))
  debug(k,*[float(z[y]) for y in ['L','minR','field','sG']],round(g[sel].min()-r,3),q[::45].round(1).tolist())
  data[k]=dict(r=r,p=q,ports=ps,group=k)
  reserve(a,q,r)
 for i in range(2):
  x=35.+10*i;y=36.+8*i
  setwire('M28线样'+str(i+1),[[x,0,-200],[x+4,0,-186],[x+7,-15,-178],[x+6,-30,-188],[y,-30,-213]],76.5,3.,12.,ez,-ez,['m28_terminal_assumed','v24_ideal_diode_envelope'],h=6.)
 setwire('M12尾线',[[-7.25,0.,-217.],[-7.25,0,-209],[-7.25,-14,-210],[-7.25,-30,-211],[-7.25,-31,-219.]],42.,1.95,8.5,ez,-ez,[USB2,'v24_pd1002_envelope'],h=4.)
 return data
def quickpath(a,seed,r,m=.8,window=6):
 seq=[]
 for pos in seed:
  x=np.array(pos);o=np.rint(x-origin).astype(int)
  lo=np.maximum(o-window,0);hi=np.minimum(o+window+1,a.shape)
  g=np.argwhere(a[tuple(slice(u,v)for u,v in zip(lo,hi))]>=r+m)+lo
  if len(g)==0:return None
  seq.append(g[np.argmin(normrows(g+origin-x))])
 paths=[]
 for x,y in zip(seq[:-1],seq[1:]):
  t=route(a,x,y,r+m)
  if len(t)<2:return None
  paths.extend((np.array(np.unravel_index(t[::-1],a.shape)).T+origin).tolist())
 return np.array(paths)
def endpoints(cfg):
 source=read(TMP/(cfg+'电源与总线初排.json'))
 return {k:np.array(v['q'][0]) for k,v in source.items()if k.startswith(('母线','CAN主控'))}
def routes(a,cfg):
 ends=endpoints(cfg)
 zones={'母线1':[1,18,-177],'母线2':[-39,45,-178],'母线3':[1,-17,-175],'CAN主控1':[41.,6.,-102.],'CAN主控2':[41.,2.,-102.],'CAN主控3':[41.,-9.,-106.]}
 for k,where in zones.items():
  r=2.7 if k.startswith('母线')else 1.5
  p=quickpath(a,[ends[k],where],r,.88)
  if p is None:debug(k,'blocked');continue
  debug(k,round(length(p)),p[::20].tolist(),p[-1].tolist())
  reserve(a,p,r)
if __name__=='__main__':
 cfg=CONFIGS[0];a=room(cfg);data=special(a)
 routes(a,cfg)
