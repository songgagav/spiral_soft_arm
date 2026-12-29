"""生成完全离线的 3D 回放，不依赖本地服务器或网络。"""
from coupling59 import *
from flex59 import flex
from entry import mesh
import base64,gzip
def enc(b):return base64.b64encode(gzip.compress(b,compresslevel=4,mtime=0)).decode()
def make(c):
 n=4+CFG.index(c)
 geo=[]
 def add(key,typ,i,col):
  x,f=mesh(c,key)
  a=np.array(x,dtype='<f4').tobytes();b=np.array(f,dtype='<u4').tobytes()
  geo.append([typ,i,col,len(x),enc(a+b)])
 for i in range(n):
  add('arm_module_arm_segment_%02d'%(i+1),'arm',i,['#328a87','#59ad9c'][i%2])
  if i:add('arm_dovetail_lock_%02d'%i,'arm',i,'#d99238')
 for j in range(3):
  for key,typ,col in [('removable_motor','base','#51697b'),('fixed_shaft','in','#f2b54b'),('fixed_bevel_input_envelope','gear','#fec96c'),('fixed_bevel_output_envelope','out','#7cadca'),('fixed_output_shaft','shaft','#7cadca'),('fixed_wet_spool','drum',['#e78046','#628fde','#ad83cf'][j]),('fixed_spool_drive_pin','drum','#dddfde'),('fixed_oil_seal_drive_side','base','#283e53'),('fixed_oil_seal_outboard','base','#283e53'),('fixed_tendon_guide','base','#50847b')]:
   add(key+'_%02d'%(j+1),typ,j,col)
 data={}
 for k in CMD:
  _,b=check(c,k)
  f=flex(c,b['p'],b['s'])
  idx=np.unique(np.r_[np.arange(0,len(f['u']),4),len(f['u'])-1])
  a=np.concatenate([f['center'][:,idx],f['frame'][:,idx].transpose(0,1,3,2).reshape(101,-1,9)],-1)
  data[k]=dict(poses=b['s'][:,:,2:14],chains=b['h'][:,:,2:],torque=b['torque'],xyz=b['p'][:,1:4],wind=b['wind'],joint=b['joint'],grid=f['u'][idx],flex=enc(a.astype('<f4').tobytes()))
 return dict(geo=geo,cases=data)
if __name__=='__main__':
 test='--test'in sys.argv
 obj={c:make(c) for c in CFG[:1 if test else 2]}
 page=Path(__file__).with_suffix('.html').read_text(encoding='utf-8-sig').replace('__DATA__',json.dumps(obj,separators=(',',':'),default=lambda v:v.round(8).tolist()))
 dest=(D.parent/'临时' if test else D)/'双机型三腱回放.html'
 dest.write_text(page,encoding='utf8')
 print(dest,dest.stat().st_size)

