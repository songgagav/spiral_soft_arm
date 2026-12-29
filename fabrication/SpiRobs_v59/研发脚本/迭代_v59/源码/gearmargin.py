from gear import *
def teeth(shape,k):
 v=np.array([t.toTuple()for t in shape.Vertices()])
 x,y,z=v[:,[0,1,2]if k==0 else [0,2,1]].T
 r=np.hypot(x,y);w=np.where(r>r.max()-.01)[0]
 t=np.sort(np.degrees(np.arctan2(y[w],x[w])))
 diff=np.diff(np.r_[t,t[0]+360]);num=int(sum(diff>4.))
 return dict(齿数=num,顶点=len(t),峰值半径=round(float(r.max()),6),外缘齿距角=round(360./num,6))
def run():
 meta={}
 for cfg in CONFIGS:
  for i in range(3):
   parts=prep(cfg,i);row=[teeth(x,j) for j,x in enumerate(parts)]
   assert [r['齿数']for r in row]==[25,25]
   meta[cfg+'_'+str(i+1)]=row
 a,b=prep(CONFIGS[0],0);u,v=map(convert,[a,b])
 assert not u.is_empty()and not v.is_empty()
 profiles=[('基准',0,0,0,0),('主动靠近20',.020,0,0,0),('从动靠近20',0,.020,0,0),('主动远离20',-.020,0,0,0),('从动远离20',0,-.020,0,0),('主动靠近50',.050,0,0,0),('从动靠近50',0,.050,0,0),('双向靠近20',.020,.020,0,0),('轴间错位20',0,0,.020,0),('轴间错位负20',0,0,-.020,0),('相位正005',0,0,0,.05),('相位负005',0,0,0,-.05),('相位正010',0,0,0,.10),('相位负010',0,0,0,-.10),('预留后靠近',-.020,-.020,.020,.05),('预留后远离',-.020,-.020,-.020,-.05)]
 result={'几何':meta,'代表':CONFIGS[0]+'_1','采样':[]}
 for title,dz,dy,dx,phase in profiles:
  response=[]
  for t in range(36):
   ang=t*.4
   aa=u.rotate((0,0,ang)).translate((0.,0.,dz))
   bb=v.rotate((0,-ang+phase,0)).translate((dx,dy,0.))
   obj=aa^bb
   assert obj.status()==md.Error.NoError
   response.append([round(ang,2),round(obj.volume(),10)])
  peak=max(response,key=lambda r:r[1])
  report=dict(工况=title,主动轴向毫米=dz,从动轴向毫米=dy,从动偏心毫米=dx,从动相位度=phase,干涉角数=sum(r[1]>1e-5 for r in response),峰值=peak,扫描= response)
  if peak[1]>1.e-5 or title=='基准':
   ang=peak[0] if peak[1]>1.e-5 else 3.
   X=rot(a,(0,0,1),ang).translate((0.,0.,dz));Y=rot(b,(0,1,0),-ang+phase).translate((dx,dy,0.))
   vol=X.intersect(Y).Volume(1.e-6)
   report['实体复核']=dict(主动角=ang,交体积=round(float(vol),9),净距=round(X.distance(Y),9)if vol<1.e-7 else 0.)
  result['采样'].append(report)
  write(LOG/'伞齿轮安装误差响应.json',result);debug(title,peak,report.get('实体复核'))
if __name__=='__main__':run()
